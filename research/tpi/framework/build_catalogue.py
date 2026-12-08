"""TPI Stage I: build the outcome-blind trap-event catalogue (STAGE_I_DEFINITIONS.md).

Reads: CME 1m bars (2010-2016 calendar front; 2017-2021 NQ.c.0), LSE ES 1m (2017-2021, divergence flag only), and
order-flow COVERAGE METADATA only (E1 piece manifests, Stage-A manifest). Opens no mbp-1 or tick file. Computes no
forward return, footprint or P&L. Outputs are write-once.

Usage: python3 build_catalogue.py            -> writes outputs in this folder (refuses if they exist)
       python3 build_catalogue.py --verify D -> rebuilds into folder D and compares the content hash
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "research/joint"))
import jdata as J  # noqa: E402
import tpi_catalogue as T  # noqa: E402

ET = "America/New_York"
END = pd.Timestamp("2022-01-01", tz="UTC")
DATA = Path("/home/user/aurum_data")
F1016 = DATA / "databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst"
F1721 = DATA / "databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst"
FES = DATA / "raw/ES_SP500_1m_2017_2021.parquet"
E1 = ROOT / "research/two_model/e1"
MECH = ROOT / "research/two_model/mech"
PROTECTED = {
    "NQ_mbp-1_1302_20220728T1330.dbn.zst", "NQ_mbp-1_1366_20221028T1342.dbn.zst", "NQ_mbp-1_1419_20230118T1515.dbn.zst",
    "NQ_mbp-1_1419_20230118T1554.dbn.zst", "NQ_mbp-1_1490_20230501T1338.dbn.zst", "NQ_mbp-1_1490_20230501T1423.dbn.zst",
    "NQ_mbp-1_1490_20230501T1432.dbn.zst", "NQ_mbp-1_1490_20230501T1450.dbn.zst", "NQ_mbp-1_1490_20230501T1805.dbn.zst",
    "NQ_mbp-1_1644_20231212T1430.dbn.zst", "NQ_tick_2022-01-06.parquet", "NQ_tick_2022-02-11.parquet",
    "NQ_tick_2022-07-28.parquet", "NQ_tick_2022-10-28.parquet", "NQ_tick_2022-12-01.parquet", "NQ_tick_2023-01-18.parquet",
    "NQ_tick_2023-05-01.parquet", "NQ_tick_2023-12-12.parquet", "NQ_1m_2022_2026.parquet"}
OUTPUT_NAMES = ["tpi_catalogue.parquet", "e1_exposed_signals.csv", "stage1_summary.json", "session_audit.csv"]


def guard(p: Path):
    import re
    name = p.name.replace("_20220101.", ".")          # exclusive END marker of the DEV file (contents asserted < 2022)
    if p.name in PROTECTED or re.search(r"20(2[2-9])[-_]?\d{2}[-_]?\d{2}", name) or "2022_2026" in name:
        raise PermissionError(f"protected file refused: {p.name}")
    return p


# ---------------------------------------------------------------- loading
def load_nq():
    import databento as db
    a = db.DBNStore.from_file(str(guard(F1016))).to_df(map_symbols=True).reset_index().rename(columns={"ts_event": "ts"})
    a = a[["ts", "symbol", "open", "high", "low", "close", "volume"]]
    fr = J.calendar_front(a)
    fm = J.front_minutes(a, fr).rename(columns={"time": "ts"})
    fm["tday"] = J.trading_day(fm.ts)
    fm = fm.merge(fr[["day", "front"]].rename(columns={"day": "tday", "front": "contract"}), on="tday", how="left")
    b = db.DBNStore.from_file(str(guard(F1721))).to_df().reset_index().rename(columns={"ts_event": "ts"})
    b = b[["ts", "open", "high", "low", "close", "volume", "instrument_id"]].rename(columns={"instrument_id": "contract"})
    b["contract"] = b.contract.astype(str)
    b["tday"] = J.trading_day(b.ts)
    for x in (fm, b):
        assert x.ts.max() < END, "protected data present"
    return fm[fm.tday < pd.Timestamp("2017-01-01")], b


def load_es():
    d = pd.read_parquet(guard(FES))[["time", "open", "high", "low", "close", "volume"]].rename(columns={"time": "ts"})
    d["ts"] = pd.to_datetime(d.ts, utc=True)
    assert d.ts.max() < END
    d["tday"] = J.trading_day(d.ts)
    d["contract"] = "LSE_ES"
    return d.sort_values("ts").reset_index(drop=True)


def build_sessions(df):
    """tday -> dict(o,h,l,c,v,imp, on_h, on_l, contract, n_bars, multi_contract)."""
    et = df.ts.dt.tz_convert(ET)
    df = df.assign(m=et.dt.hour * 60 + et.dt.minute, d=et.dt.tz_localize(None).dt.normalize())
    out = {}
    for tday, g in df.groupby("tday", sort=True):
        multi = g.contract.nunique() > 1
        rth = g[(g.m >= 570) & (g.m < 960) & (g.d == tday)]
        on = g[g.ts < (pd.Timestamp(tday.date(), tz=ET) + pd.Timedelta(minutes=570)).tz_convert("UTC")]
        arr = {k: np.full(T.N_RTH, np.nan) for k in ("open", "high", "low", "close", "volume")}
        k = (rth.m - 570).values
        for col in arr:
            arr[col][k] = rth[col].values.astype(float)
        present = np.isfinite(arr["close"])
        first = int(np.argmax(present)) if present.any() else T.N_RTH
        imp = np.zeros(T.N_RTH, bool)
        c = pd.Series(arr["close"]).ffill().values
        gap = ~present & (np.arange(T.N_RTH) > first)
        imp[gap] = True
        for col in ("open", "high", "low"):
            arr[col][gap] = c[gap]
        arr["close"][gap] = c[gap]
        arr["volume"][gap] = 0.0
        out[tday] = dict(o=arr["open"], h=arr["high"], l=arr["low"], c=arr["close"], v=arr["volume"], imp=imp,
                         on_h=float(on.high.max()) if len(on) else np.nan, on_l=float(on.low.min()) if len(on) else np.nan,
                         contract=str(g.contract.iloc[-1]), n_bars=int(present.sum()), multi_contract=bool(multi))
    return out


def vol_units(S, days, included):
    """u30, u1 per day from the 20 prior INCLUDED sessions (point in time)."""
    inc = [d for d in days if included[d]]
    r30 = {d: T.session_ranges30(S[d]["h"], S[d]["l"]) for d in inc}
    tr1 = {d: T.session_tr1(S[d]["h"], S[d]["l"], S[d]["c"]) for d in inc}
    u = {}
    for i, d in enumerate(inc):
        if i >= T.U_LOOKBACK:
            prev = inc[i - T.U_LOOKBACK:i]
            u[d] = (float(np.median(np.concatenate([r30[x] for x in prev]))), float(np.median(np.concatenate([tr1[x] for x in prev]))))
    return u


def fixed_levels(S, days, i, included):
    d = days[i]
    s = S[d]
    fx = dict(ON_H=s["on_h"], ON_L=s["on_l"])
    pd_ok = i > 0 and included[days[i - 1]] and S[days[i - 1]]["contract"] == s["contract"]
    if pd_ok:
        p = S[days[i - 1]]
        fx.update(PD_H=float(np.nanmax(p["h"])), PD_L=float(np.nanmin(p["l"])))
        _, vah, val = T.value_area_close(p["c"], p["v"])
        fx.update(VAH=vah, VAL=val)
    return fx, pd_ok


def expiry_days():
    ex = set()
    for y in range(2016, 2023):
        for mth in (3, 6, 9, 12):
            d = pd.Timestamp(year=y, month=mth, day=1)
            tf = d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)
            for k in range(-7, 1):
                ex.add(tf + pd.Timedelta(days=k))
    return ex


# ---------------------------------------------------------------- coverage metadata
def coverage_windows():
    st1 = pd.read_csv(E1 / "e1_stage1_pieces.csv")
    pil = pd.read_csv(E1 / "e1_pilot_exact_windows.csv")
    pil = pil[pil.split == "DEV"]
    st1 = st1[st1.split == "DEV"]
    w = pd.concat([st1.assign(src="E1_STAGE1"), pil.assign(src="E1_PILOT")])[["start", "end", "src"]]
    w["start"], w["end"] = pd.to_datetime(w.start, utc=True), pd.to_datetime(w.end, utc=True)
    assert w.end.max() < END
    sa = pd.read_csv(MECH / "STAGE_A_MANIFEST.csv")
    sa = pd.DataFrame(dict(start=pd.to_datetime(sa.start_utc, utc=True), end=pd.to_datetime(sa.end_utc, utc=True), src="STAGE_A"))
    assert sa.end.max() < END
    merged = []
    for src, g in pd.concat([w, sa]).groupby("src"):
        g = g.sort_values("start")
        cs, ce = None, None
        for s_, e_ in zip(g.start, g.end):
            if cs is None:
                cs, ce = s_, e_
            elif s_ <= ce + pd.Timedelta(seconds=1):
                ce = max(ce, e_)
            else:
                merged.append((src, cs, ce))
                cs, ce = s_, e_
        merged.append((src, cs, ce))
    return pd.DataFrame(merged, columns=["src", "start", "end"]), w


def e1_signals():
    f = pd.read_csv(E1 / "stage1_features.csv", usecols=["s", "k", "dir"])          # keys only; no outcome column read
    m = pd.read_csv(E1 / "ie_session_order.csv")[["s", "date"]]                  # Amendment A1: complete s -> date map
    f = f.merge(m, on="s", how="left")
    assert f.date.notna().all() and len(f) == 681
    return f


# ---------------------------------------------------------------- build
def build(outdir: Path):
    for n in OUTPUT_NAMES:
        if (outdir / n).exists():
            raise SystemExit(f"REFUSED: {n} exists in {outdir} (write-once)")
    nq_a, nq_b = load_nq()
    es = load_es()
    ESS = build_sessions(es)
    es_ex = expiry_days()
    cov, _ = coverage_windows()
    sig = e1_signals()
    rows, audit = [], []
    for seg, df, src in (("2010-2016", nq_a, "CME_NQFUT_CALENDAR_FRONT_1M"), ("2017-2021", nq_b, "CME_NQ_c0_1M")):
        S = build_sessions(df)
        days = sorted(S)
        included = {d: (S[d]["n_bars"] >= 380) and not S[d]["multi_contract"] for d in days}
        U = vol_units(S, days, included)
        for i, d in enumerate(days):
            s = S[d]
            reason = ("short_session" if S[d]["n_bars"] < 380 else "intra_session_contract_change" if S[d]["multi_contract"]
                      else "no_vol_unit" if d not in U else "")
            fx, pd_ok = fixed_levels(S, days, i, included) if not reason else ({}, False)
            audit.append(dict(segment=seg, session=str(d.date()), n_rth_bars=S[d]["n_bars"], imputed_bars=int(s["imp"].sum()),
                              leading_missing=int(np.argmax(np.isfinite(s["c"]))) if np.isfinite(s["c"]).any() else T.N_RTH,
                              excluded=reason, pd_va_enabled=bool(pd_ok), on_available=bool(np.isfinite(s["on_h"])),
                              contract=s["contract"]))
            if reason:
                continue
            u30, u1 = U[d]
            ev = T.detect_session(s["o"], s["h"], s["l"], s["c"], s["v"], s["imp"], fx, u30, u1)
            es_s = ESS.get(d) if seg == "2017-2021" else None
            es_ok = es_s is not None and es_s["n_bars"] >= 380 and d not in es_ex
            es_fx = None
            if es_ok:
                es_days = sorted(ESS)
                j = es_days.index(d)
                es_fx = dict(ON_H=es_s["on_h"], ON_L=es_s["on_l"], OR30_H=np.nanmax(es_s["h"][:30]), OR30_L=np.nanmin(es_s["l"][:30]))
                if j > 0 and ESS[es_days[j - 1]]["n_bars"] >= 380:
                    p = ESS[es_days[j - 1]]
                    _, vah, val = T.value_area_close(p["c"], p["v"])
                    es_fx.update(PD_H=np.nanmax(p["h"]), PD_L=np.nanmin(p["l"]), VAH=vah, VAL=val)
            for r in ev:
                r.update(segment=seg, session=str(d.date()), data_source=src, contract=s["contract"], u30=u30, u1=u1)
                div = None
                if seg == "2017-2021" and r["level_type"] in ("PD", "ON", "VA", "OR30") and r["event_type"] != "REPEATED_TEST" and es_ok:
                    L = es_fx.get(r["level_name"], np.nan)
                    if L is not None and np.isfinite(L):
                        a0 = 30 if r["level_type"] == "OR30" else 0
                        hh, ll = es_s["h"][a0:r["breach_idx"] + 1], es_s["l"][a0:r["breach_idx"] + 1]
                        brk = np.nanmax(hh) >= L + T.TICK if r["side"] == 1 else np.nanmin(ll) <= L - T.TICK
                        div = bool(not brk)
                r["es_divergence"] = div
                rows.append(r)
    E = pd.DataFrame(rows)
    E["t_event"] = (pd.to_datetime(E.session).dt.tz_localize(ET) + pd.to_timedelta(570 + E.event_idx + 1, unit="m")).dt.tz_convert("UTC")
    E["t_start"] = (pd.to_datetime(E.session).dt.tz_localize(ET) + pd.to_timedelta(570 + E.breach_idx, unit="m")).dt.tz_convert("UTC")
    assert E.t_event.max() < END
    # coverage (metadata arithmetic only)
    E["cov_source"], E["cov_pre_s"], E["cov_post_s"] = "NONE", np.nan, np.nan
    for src in ("E1_PILOT", "STAGE_A", "E1_STAGE1"):                      # later sources take precedence in cov_source
        cw = cov[cov.src == src]
        st, en = cw.start.values, cw.end.values
        te = E.t_event.values
        idx = np.searchsorted(st, te, side="right") - 1
        ok = (idx >= 0) & (te <= en[np.clip(idx, 0, None)])
        ok &= te >= st[np.clip(idx, 0, None)]
        E[f"in_{src.lower()}"] = ok
        sel = ok
        E.loc[sel, "cov_source"] = src
        E.loc[sel, "cov_pre_s"] = (te[sel] - st[idx[sel]]) / np.timedelta64(1, "s")
        E.loc[sel, "cov_post_s"] = (en[idx[sel]] - te[sel]) / np.timedelta64(1, "s")
    # E1 exposure
    E["e1_signal_match"] = False
    va = E[(E.level_type == "VA") & (E.event_type == "FAILED_BREAKOUT")]
    sig["matched_event_id"] = None
    E["event_id"] = [hashlib.sha1(f"{a}|{b}|{c}|{d}|{e}|{f}".encode()).hexdigest()[:16]
                     for a, b, c, d, e, f in zip(E.session, E.level_name, E.side, E.episode.fillna(0), E.event_type, E.event_idx)]
    vk = va.assign(fade=-va.side, minute=va.event_idx + 1)
    for n_, sr in sig.iterrows():
        cand = vk[(vk.session == sr.date) & (vk.fade == sr["dir"]) & ((vk.minute - sr.k).abs() <= 5)]
        if len(cand):
            best = cand.iloc[(cand.minute - sr.k).abs().argsort()].iloc[0]
            sig.loc[n_, "matched_event_id"] = E.loc[best.name, "event_id"]
            E.loc[cand.index, "e1_signal_match"] = True
    sig["status"] = "PREVIOUSLY_SELECTED_AND_OUTCOME_EXPOSED (E1 Stage 1); NOT an independent sample"
    E["exposure"] = np.select([E.e1_signal_match, E.in_e1_stage1, E.in_stage_a, E.in_e1_pilot],
                              ["E1_SIGNAL_OUTCOME_EXPOSED", "E1_OUTCOME_EXPOSED_WINDOW", "STAGE_A_OFI_UNBLINDED", "E1_PILOT_FEATURES_EXPOSED"], "")
    # overlap / duplicate audit
    E = E.sort_values(["session", "event_idx", "level_type", "level_name", "event_type"]).reset_index(drop=True)
    E["precedence"] = E.level_type.map({k: i for i, k in enumerate(T.PRECEDENCE)}).fillna(len(T.PRECEDENCE))
    E["cluster_id"] = ""
    E["is_primary"] = True
    keyed = E[E.level_type != "DISP"].groupby(["session", "side", "event_type", "event_idx"])
    for key, g in keyed:
        if len(g) < 2:
            continue
        g = g.sort_values("level")
        grp, cur = [], [g.index[0]]
        for a, b in zip(g.index[:-1], g.index[1:]):
            if abs(E.at[b, "level"] - E.at[a, "level"]) <= T.TICK + 1e-9:
                cur.append(b)
            else:
                grp.append(cur)
                cur = [b]
        grp.append(cur)
        for cg in grp:
            if len(cg) > 1:
                cid = hashlib.sha1(("|".join(E.loc[cg, "event_id"])).encode()).hexdigest()[:12]
                E.loc[cg, "cluster_id"] = cid
                prim = E.loc[cg].sort_values(["precedence", "level_name"]).index[0]
                E.loc[cg, "is_primary"] = False
                E.at[prim, "is_primary"] = True
    E["overlap_count"] = 0
    tr = E[E.trap_role == "TRAP"]
    for sess, g in tr.groupby("session"):
        a, b = g.breach_idx.values, g.event_idx.values
        ov = ((a[:, None] <= b[None, :]) & (a[None, :] <= b[:, None])).sum(1) - 1
        E.loc[g.index, "overlap_count"] = ov
    E["repeat_visit"] = E.episode
    E["reactions_last3"] = E.get("reactions_last3", pd.Series([None] * len(E))).apply(lambda x: json.dumps(x) if isinstance(x, list) else None)
    E = E.drop(columns=["precedence"])
    E["t_event"] = E.t_event.astype(str)
    E["t_start"] = E.t_start.astype(str)
    E.to_parquet(outdir / "tpi_catalogue.parquet", index=False)
    sig.to_csv(outdir / "e1_exposed_signals.csv", index=False)
    pd.DataFrame(audit).to_csv(outdir / "session_audit.csv", index=False)
    canon = E.sort_values("event_id").to_csv(index=False, float_format="%.10g").encode()
    summ = summarise(E, pd.DataFrame(audit), sig)
    summ["catalogue_content_sha256"] = hashlib.sha256(canon).hexdigest()
    (outdir / "stage1_summary.json").write_text(json.dumps(summ, indent=1, default=str))
    return summ


def summarise(E, A, sig):
    E = E.copy()
    E["year"] = E.session.str[:4].astype(int)
    tr = E[E.trap_role == "TRAP"]
    out = dict(
        rows=int(len(E)), unique_event_ids=int(E.event_id.nunique()),
        exact_duplicate_rows=int(E.drop(columns=["event_id"]).astype(str).duplicated().sum()),
        sessions={seg: dict(total=int((A.segment == seg).sum()), included=int(((A.segment == seg) & (A.excluded == "")).sum()),
                            excluded={k: int(v) for k, v in A[(A.segment == seg) & (A.excluded != "")].excluded.value_counts().items()},
                            pd_va_disabled=int(((A.segment == seg) & (A.excluded == "") & ~A.pd_va_enabled).sum()),
                            imputed_bars_total=int(A[(A.segment == seg) & (A.excluded == "")].imputed_bars.sum()),
                            sessions_with_imputed=int(((A.segment == seg) & (A.excluded == "") & (A.imputed_bars > 0)).sum()),
                            leading_missing_sessions=int(((A.segment == seg) & (A.excluded == "") & (A.leading_missing > 0)).sum()))
                  for seg in ("2010-2016", "2017-2021")},
        by_event_type={k: int(v) for k, v in E.event_type.value_counts().items()},
        by_role={k: int(v) for k, v in E.trap_role.value_counts().items()},
        trap_by_type_level={f"{a}|{b}": int(v) for (a, b), v in tr.groupby(["event_type", "level_type"]).size().items()},
        trap_subtypes={k: int(v) for k, v in tr.subtype.value_counts().items() if k},
        trap_by_year={int(k): int(v) for k, v in tr.groupby("year").size().items()},
        trap_by_segment_type={f"{a}|{b}": int(v) for (a, b), v in tr.groupby(["segment", "event_type"]).size().items()},
        trap_per_included_session={seg: float((tr.segment == seg).sum() / max(1, ((A.segment == seg) & (A.excluded == "")).sum())) for seg in ("2010-2016", "2017-2021")},
        trap_sessions_with_any={seg: int(tr[tr.segment == seg].session.nunique()) for seg in ("2010-2016", "2017-2021")},
        trap_per_session_distribution={int(k): int(v) for k, v in tr.groupby("session").size().value_counts().sort_index().items()},
        trap_by_completion_hour_et={int(k): int(v) for k, v in tr.groupby(((570 + tr.event_idx) // 60)).size().items()},
        by_data_source={k: int(v) for k, v in E.data_source.value_counts().items()},
        coverage=dict(
            trap_by_cov_source={k: int(v) for k, v in tr.cov_source.value_counts().items()},
            trap_with_ge300s_post={k: int(v) for k, v in tr[tr.cov_post_s >= 300].groupby("cov_source").size().items()},
            trap_with_ge300s_post_and_ge300s_pre={k: int(v) for k, v in tr[(tr.cov_post_s >= 300) & (tr.cov_pre_s >= 300)].groupby("cov_source").size().items()},
            trap_covered_by_type_level={f"{a}|{b}": int(v) for (a, b), v in tr[tr.cov_source != "NONE"].groupby(["event_type", "level_type"]).size().items()},
            trap_by_exposure={k: int(v) for k, v in tr.exposure.value_counts().items() if k}),
        e1=dict(signals=int(len(sig)), matched_to_catalogue=int(sig.matched_event_id.notna().sum()),
                catalogue_rows_flagged_e1_signal=int(E.e1_signal_match.sum())),
        overlap=dict(coincident_level_rows=int((E.cluster_id != "").sum()), clusters=int(E[E.cluster_id != ""].cluster_id.nunique()),
                     non_primary_rows=int((~E.is_primary).sum()),
                     trap_overlap_count_distribution={int(k): int(v) for k, v in tr.overlap_count.clip(upper=10).value_counts().sort_index().items()},
                     trap_share_with_overlap=float((tr.overlap_count > 0).mean()),
                     trap_primary_non_overlapping=int(((tr.overlap_count == 0) & tr.is_primary).sum()),
                     repeat_visit_distribution={int(k): int(v) for k, v in tr[tr.level_type != "DISP"].repeat_visit.value_counts().sort_index().items()},
                     same_level_same_session_trap_repeats=int(tr[tr.level_type != "DISP"].duplicated(["session", "level_name", "side", "event_type"]).sum())),
        missing=dict(trap_rows_with_imputed_bars=int((tr.imputed_bars_in_event > 0).sum())),
        es_divergence={str(k): int(v) for k, v in tr[tr.segment == "2017-2021"].es_divergence.astype(str).value_counts().items()},
        tv_beyond_quantiles={et: {str(q): float(tr[tr.event_type == et].tv_beyond.quantile(q)) for q in (0.1, 0.5, 0.9)}
                             for et in ("FAILED_BREAKOUT", "FAILED_ACCEPTANCE")},
        prior_touch_distribution={int(k): int(v) for k, v in tr[tr.event_type == "FAILED_BREAKOUT"].prior_touch_count.clip(upper=6).value_counts().sort_index().items()},
    )
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--verify":
        d = Path(sys.argv[2])
        d.mkdir(parents=True, exist_ok=True)
        s2 = build(d)
        s1 = json.loads((HERE / "stage1_summary.json").read_text())
        print(json.dumps(dict(first=s1["catalogue_content_sha256"], second=s2["catalogue_content_sha256"],
                              identical=s1["catalogue_content_sha256"] == s2["catalogue_content_sha256"]), indent=1))
    else:
        s = build(HERE)
        print(json.dumps(s, indent=1, default=str)[:6000])
