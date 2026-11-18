"""Stage I.5 volatility-scaled placebo levels (STAGE_I5_SPEC.md section 3). Outcome-blind: uses only bars up to each
event bar (detection) and bars BEFORE each breach (pre-breach range). Writes placebo_events.parquet and
placebo_report.json (write-once)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "framework"))
import build_catalogue as B  # noqa: E402
import s15lib as S  # noqa: E402
import tpi_catalogue as T  # noqa: E402

OUT_E, OUT_R = HERE / "placebo_events.parquet", HERE / "placebo_report.json"


def pre_range(h, l, b, u30):
    if b <= 0:
        return np.nan
    a = max(0, b - 30)
    return float((np.nanmax(h[a:b]) - np.nanmin(l[a:b])) / u30)


def new_extreme(h, l, b, side):
    if b <= 0:
        return True
    return bool(h[b] > np.nanmax(h[:b])) if side == 1 else bool(l[b] < np.nanmin(l[:b]))


def main():
    for p in (OUT_E, OUT_R):
        if p.exists():
            raise SystemExit(f"REFUSED: {p.name} exists (write-once)")
    E = pd.read_parquet(HERE.parent / "framework/tpi_catalogue.parquet")
    C = pd.read_parquet(HERE / "s15_classes.parquet")
    E = E.merge(C[["event_id", "research_class"]], on="event_id")
    realpop = E[E.research_class.isin(["PRIMARY", "SECONDARY"])]
    realprim = E[(E.research_class == "PRIMARY") & E.is_primary].copy()
    excl = E[(E.research_class == "EXCLUDED_CLASS") & (E.trap_role == "TRAP")]
    rp_by = {s: g[["breach_idx", "event_idx"]].values for s, g in realpop.groupby("session")}
    ex_by = {s: g[["breach_idx", "event_idx"]].values for s, g in excl.groupby("session")}
    nq_a, nq_b = B.load_nq()
    rows, nlev, nreal_lev, extra = [], 0, 0, {}
    real_cov = {}
    for seg, df in (("2010-2016", nq_a), ("2017-2021", nq_b)):
        Ss = B.build_sessions(df)
        days = sorted(Ss)
        included = {d: (Ss[d]["n_bars"] >= 380) and not Ss[d]["multi_contract"] for d in days}
        U = B.vol_units(Ss, days, included)
        for i, d in enumerate(days):
            if not included[d] or d not in U:
                continue
            s = Ss[d]
            u30, u1 = U[d]
            fx, _ = B.fixed_levels(Ss, days, i, included)
            fx = {k: fx.get(k, np.nan) for k in ("PD_H", "PD_L", "ON_H", "ON_L", "VAH", "VAL")}
            fx["OR30_H"], fx["OR30_L"] = float(np.nanmax(s["h"][:30])), float(np.nanmin(s["l"][:30]))
            avail = {k: ((30, 0) if k.startswith("OR30") else (0, 0)) for k in S.SOURCES}
            nreal_lev += sum(np.isfinite(v) for v in fx.values())
            levs = S.placebo_levels(fx, u30, avail)
            nlev += len(levs)
            sess = str(d.date())
            real_p = [v for v in fx.values() if np.isfinite(v)]
            for lev in levs:
                assert min(abs(lev[1] - q) for q in real_p) >= S.PLACEBO_EXCL_U30 * u30 - 1e-9
                for r in T.scan_level(s["o"], s["h"], s["l"], s["c"], s["v"], s["imp"], lev, u30, u1):
                    b, e = r["breach_idx"], r["event_idx"]
                    r.update(session=sess, segment=seg, u30=u30, u1=u1,
                             pre_range30_u30=pre_range(s["h"], s["l"], b, u30),
                             at_new_session_extreme=new_extreme(s["h"], s["l"], b, r["side"]))
                    rp = rp_by.get(sess)
                    r["contam_interval"] = bool(rp is not None and ((rp[:, 0] <= e) & (rp[:, 1] >= b)).any())
                    r["contam_pm30"] = bool(rp is not None and ((rp[:, 0] <= e + 30) & (rp[:, 1] >= b - 30)).any())
                    xp = ex_by.get(sess)
                    r["contam_excluded_class"] = bool(xp is not None and ((xp[:, 0] <= e) & (xp[:, 1] >= b)).any())
                    r["min_dist_real_fixed_u30"] = float(min(abs(r["level"] - q) for q in real_p) / u30)
                    rows.append(r)
            # covariates for real primary rows of this session
            for r in realprim[realprim.session == sess].itertuples():
                real_cov[r.event_id] = (pre_range(s["h"], s["l"], r.breach_idx, u30), new_extreme(s["h"], s["l"], r.breach_idx, r.side))
    P = pd.DataFrame(rows)
    import hashlib
    P["event_id"] = ["P" + hashlib.sha1(f"{a}|{b}|{c}|{d}|{e}|{f}".encode()).hexdigest()[:15]
                     for a, b, c, d, e, f in zip(P.session, P.level_name, P.side, P.episode, P.event_type, P.event_idx)]
    assert P.event_id.is_unique
    P.to_parquet(OUT_E, index=False)
    PP = P[P.event_type.isin(["FAILED_BREAKOUT", "FAILED_ACCEPTANCE"])].copy()
    realprim["pre_range30_u30"] = realprim.event_id.map(lambda x: real_cov.get(x, (np.nan, None))[0])
    realprim["at_new_session_extreme"] = realprim.event_id.map(lambda x: real_cov.get(x, (None, None))[1])
    covs = {"u30": "u30", "pre_range30_u30": "pre_range30_u30", "penetration_u30": "penetration_u30",
            "bars_breach_to_event": "bars_breach_to_event", "log1p_tv_beyond": None, "breach_minute": "breach_idx",
            "prior_touch_count": "prior_touch_count", "failed_acceptance_share": None, "at_new_session_extreme": "at_new_session_extreme"}
    comp = {}
    for seg in ("all", "2010-2016", "2017-2021"):
        a = realprim if seg == "all" else realprim[realprim.segment == seg]
        b = PP if seg == "all" else PP[PP.segment == seg]
        cseg = {}
        for k, col in covs.items():
            if k == "log1p_tv_beyond":
                x, y = np.log1p(a.tv_beyond.astype(float)), np.log1p(b.tv_beyond.astype(float))
            elif k == "failed_acceptance_share":
                x, y = (a.event_type == "FAILED_ACCEPTANCE").astype(float), (b.event_type == "FAILED_ACCEPTANCE").astype(float)
            else:
                x, y = a[col].astype(float), b[col].astype(float)
            x, y = x[np.isfinite(x)], y[np.isfinite(y)]
            cseg[k] = dict(real_mean=float(x.mean()), placebo_mean=float(y.mean()), real_median=float(x.median()), placebo_median=float(y.median()),
                           smd=S.smd(x, y), ks=float(ks_2samp(x, y).statistic) if len(x) and len(y) else None)
        comp[seg] = cseg
    PPe = S.cluster_events(PP.assign(level_type="PLACEBO"))
    pe = PPe.groupby("episode_id").agg(session=("session", "first"), segment=("segment", "first"), contam=("contam_interval", "max"))
    m = pe.groupby("session").size().mean()
    res = dict(
        placebo_levels=int(nlev), real_fixed_levels=int(nreal_lev),
        placebo_rows=int(len(P)), placebo_by_type={k: int(v) for k, v in P.event_type.value_counts().items()},
        placebo_primary_rows=int(len(PP)), placebo_primary_by_segment={k: int(v) for k, v in PP.segment.value_counts().items()},
        real_primary_rows=int(len(realprim)), real_primary_by_segment={k: int(v) for k, v in realprim.segment.value_counts().items()},
        rate_per_level=dict(real=float(len(realprim) / nreal_lev), placebo=float(len(PP) / nlev)),
        static_min_dist_u30_min=float(PP.min_dist_real_fixed_u30.min()),
        contamination=dict(interval=float(PP.contam_interval.mean()), pm30=float(PP.contam_pm30.mean()),
                           excluded_class_interval=float(PP.contam_excluded_class.mean()),
                           at_new_session_extreme_placebo=float(PP.at_new_session_extreme.mean()),
                           at_new_session_extreme_real=float(pd.Series(realprim.at_new_session_extreme).astype(float).mean()),
                           interval_by_segment={k: float(v) for k, v in PP.groupby("segment").contam_interval.mean().items()},
                           interval_by_year={k: float(v) for k, v in PP.groupby(PP.session.str[:4]).contam_interval.mean().items()}),
        clean_placebo_primary=dict(rows=int((~PP.contam_interval).sum()), by_segment={k: int(v) for k, v in PP[~PP.contam_interval].segment.value_counts().items()}),
        placebo_episodes=dict(total=int(len(pe)), clean=int((~pe.contam).sum()), by_segment={k: int(v) for k, v in pe.segment.value_counts().items()},
                              mean_per_session=float(m)),
        comparability=comp,
        gate=dict(interval_contamination_lt_10pct=bool(PP.contam_interval.mean() < 0.10),
                  covariates_abs_smd_ge_0_1=[k for k, v in comp["all"].items() if abs(v["smd"]) >= 0.1]))
    OUT_R.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
