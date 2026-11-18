"""Stage I.5 value-area definition reconciliation (STAGE_I5_SPEC.md section 4). Definitional only: no outcome, no
forward price. Rebuilds BV2-VA signals with Aurum's own engine on CME NQ.c.0 DEV bars, validates them against
e1/cme_dev_bv2va_signals.csv, then walks the factor path C0 -> C5. Writes va_reconcile.json (write-once)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "framework"))
sys.path.insert(0, str(ROOT / "research/two_model/src"))
import build_catalogue as B  # noqa: E402
import s15lib as S  # noqa: E402
import tpi_catalogue as T  # noqa: E402

OUT = HERE / "va_reconcile.json"
E1 = ROOT / "research/two_model/e1"


def bv2_market(b):
    from data import add_sessions
    from engine import Market
    d = b.rename(columns={"ts": "time"})[["time", "open", "high", "low", "close", "volume"]].copy()
    d["trades"] = 0
    d["time_et"] = d.time.dt.tz_convert("America/New_York")
    d = add_sessions(d)
    mc = Market(d)
    c = b.rename(columns={"ts": "time"})
    c["date_et"] = c.time.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    et = c.time.dt.tz_convert("America/New_York")
    rth = c[(et.dt.hour * 60 + et.dt.minute).between(570, 959)]
    sess_iid = rth.groupby("date_et").contract.agg(lambda x: x.mode().iloc[0]).reindex(mc.days)
    same = np.r_[False, sess_iid.values[1:] == sess_iid.values[:-1]]
    mc.prev_ok &= same
    mc.tradeable &= mc.prev_ok
    bad = {x["date"] for x in json.load(open(E1 / "dev_degraded_days.json"))}
    mc.tradeable &= ~np.array([str(x.date()) in bad for x in mc.days])
    return mc


def as_set(df):
    return df[["date", "dir", "minute"]].drop_duplicates()


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: exists (write-once)")
    from signals import model_b2_candidates
    _, b = B.load_nq()
    mc = bv2_market(b)
    sc = model_b2_candidates(mc, "VA")
    sc = sc[mc.split[sc.s.values] == "DEV"].copy()
    sc["date"] = [str(x.date()) for x in mc.days[sc.s.values]]
    sc["minute"] = sc.k
    ref = pd.read_csv(E1 / "cme_dev_bv2va_signals.csv")
    ref["date"] = pd.to_datetime(ref.date).dt.strftime("%Y-%m-%d")
    rk = set(zip(ref.date, ref.k, ref.dir))
    mine = set(zip(sc.date, sc.k, sc.dir))
    on_ref_dates = {x for x in mine if x[0] in set(ref.date)}
    res = dict(bv2_rebuild=dict(signals_dev=int(len(sc)), reference_rows=int(len(ref)),
                                reference_reproduced=int(len(rk & on_ref_dates)), reference_missing=int(len(rk - on_ref_dates)),
                                extra_on_reference_dates=int(len(on_ref_dates - rk))))
    # BV2 VA levels per date; tradeable DEV dates
    vah = pd.Series(mc.prior(mc.vp["vah"]), index=[str(x.date()) for x in mc.days])
    val = pd.Series(mc.prior(mc.vp["val"]), index=[str(x.date()) for x in mc.days])
    trad = {str(x.date()) for x, t, sp in zip(mc.days, mc.tradeable, mc.split) if t and sp == "DEV"}
    # catalogue sessions and levels
    E = pd.read_parquet(HERE.parent / "framework/tpi_catalogue.parquet")
    A = pd.read_csv(HERE.parent / "framework/session_audit.csv").fillna({"excluded": ""})
    catok = set(A[(A.segment == "2017-2021") & (A.excluded == "") & A.pd_va_enabled].session)
    common = sorted(catok & trad & set(vah.dropna().index))
    res["sessions"] = dict(catalogue_pd_va_enabled=len(catok), bv2_tradeable_dev=len(trad), common=len(common),
                           catalogue_only=len(catok - trad), bv2_only=len(trad - catok))
    cs = set(common)
    c0 = E[(E.level_type == "VA") & (E.event_type == "FAILED_BREAKOUT") & E.session.isin(cs)]
    C = {"C0": pd.DataFrame(dict(date=c0.session, dir=-c0.side, minute=c0.event_idx + 1))}
    bv = sc[sc.date.isin(cs)]
    BV = pd.DataFrame(dict(date=bv.date, dir=bv.dir, minute=bv.minute))
    # session-set factor (outside the common set)
    allc0 = E[(E.level_type == "VA") & (E.event_type == "FAILED_BREAKOUT") & (E.segment == "2017-2021")]
    res["session_set_factor"] = dict(catalogue_va_fb_2017_2021=int(len(allc0)), in_common=int(len(c0)),
                                     bv2_dev_signals=int(len(sc)), bv2_in_common=int(len(bv)))
    # rebuild catalogue-side machine variants on the common sessions
    Ss = B.build_sessions(b)
    days = sorted(Ss)
    included = {d: (Ss[d]["n_bars"] >= 380) and not Ss[d]["multi_contract"] for d in days}
    U = B.vol_units(Ss, days, included)
    rows = {k: [] for k in ("C0_check", "C1", "C2", "C3", "C4", "C5", "OAT_arming", "OAT_rule1m", "OAT_rule5m")}
    lvl_diff = []
    for i, d in enumerate(days):
        ds = str(d.date())
        if ds not in cs:
            continue
        s = Ss[d]
        u30, u1 = U[d]
        fx, _ = B.fixed_levels(Ss, days, i, included)
        cat = (fx["VAH"], fx["VAL"])
        bvl = (float(vah[ds]), float(val[ds]))
        lvl_diff.append((abs(cat[0] - bvl[0]), abs(cat[1] - bvl[1]), u30))

        def machine(levels, arm):
            old = T.ARM_U30
            T.ARM_U30 = arm
            try:
                out = []
                for name, L, side in (("VAH", levels[0], 1), ("VAL", levels[1], -1)):
                    for r in T.scan_level(s["o"], s["h"], s["l"], s["c"], s["v"], s["imp"], ("VA", L, side, 0, 0, name), u30, u1):
                        if r["event_type"] == "FAILED_BREAKOUT":
                            out.append((ds, -side, r["event_idx"] + 1))
                return out
            finally:
                T.ARM_U30 = old

        def rule(levels, tf, window):
            o, h, l, c = s["o"], s["h"], s["l"], s["c"]
            if tf == 5:
                o, h, l, c = S.five_min(o, h, l, c)
            out = []
            for j, dr in S.bv2_rule(h, l, c, levels[1], levels[0]):
                mnt = tf * (j + 1)
                if window and not (2 <= j <= 65 and 5 <= mnt <= 330):
                    continue
                out.append((ds, dr, mnt))
            return out

        rows["C0_check"] += machine(cat, T.ARM_U30)
        rows["C1"] += machine(bvl, T.ARM_U30)
        rows["C2"] += machine(bvl, 0.0)
        rows["C3"] += rule(bvl, 1, False)
        rows["C4"] += rule(bvl, 5, False)
        rows["C5"] += rule(bvl, 5, True)
        rows["OAT_arming"] += machine(cat, 0.0)
        rows["OAT_rule1m"] += rule(cat, 1, False)
        rows["OAT_rule5m"] += rule(cat, 5, True)
    for k, v in rows.items():
        C[k] = pd.DataFrame(v, columns=["date", "dir", "minute"])
    C["OAT_window"] = C["C0"][(C["C0"].minute >= 15) & (C["C0"].minute <= 330)]
    path = {}
    for k in ("C0", "C0_check", "C1", "C2", "C3", "C4", "C5", "OAT_arming", "OAT_rule1m", "OAT_rule5m", "OAT_window"):
        a, bb = S.match_sets(as_set(C[k]), as_set(BV))
        a0, b0 = S.match_sets(as_set(C[k]), as_set(C["C0"]))
        path[k] = dict(n=int(len(as_set(C[k]))), share_matched_in_bv2=a, share_of_bv2_matched=bb,
                       share_matched_in_c0=a0, share_of_c0_matched=b0)
    res["bv2_common_n"] = int(len(as_set(BV)))
    res["path"] = path
    c0set = set(map(tuple, as_set(C["C0"]).values)); chk = set(map(tuple, as_set(C["C0_check"]).values))
    res["c0_recompute_identical"] = bool(c0set == chk)
    c5set = set(map(tuple, as_set(C["C5"]).values)); bvset = set(map(tuple, as_set(BV).values))
    res["c5_vs_bv2_exact"] = dict(identical=bool(c5set == bvset), only_c5=len(c5set - bvset), only_bv2=len(bvset - c5set))
    LD = np.array(lvl_diff)
    res["level_difference"] = dict(vah_pts_median=float(np.median(LD[:, 0])), val_pts_median=float(np.median(LD[:, 1])),
                                   vah_u30_median=float(np.median(LD[:, 0] / LD[:, 2])), val_u30_median=float(np.median(LD[:, 1] / LD[:, 2])),
                                   share_gt_1tick=float(((LD[:, 0] > 0.25) | (LD[:, 1] > 0.25)).mean()),
                                   share_gt_0_5u30=float(((LD[:, 0] > 0.5 * LD[:, 2]) | (LD[:, 1] > 0.5 * LD[:, 2])).mean()))
    res["signals_per_session"] = {k: float(path[k]["n"] / len(common)) for k in path}
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
