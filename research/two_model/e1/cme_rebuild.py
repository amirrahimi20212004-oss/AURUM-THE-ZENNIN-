"""E1 CME development rebuild (OUTCOME-BLIND). Verifies the purchased CME NQ 1m bars, rebuilds DEV BV2-VA
failed-auction signals and prior-day value areas on CME data only, compares them with the LSE-based ones, and
computes the frozen E1 experiment's expected sample size and power. No exit, return or post-decision price is computed.
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "src"))
from data import add_sessions  # noqa: E402
from engine import Market  # noqa: E402
from signals import model_b2_candidates  # noqa: E402

BARS = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst")
OUT = {}


def third_friday(y, m):
    d = pd.Timestamp(year=y, month=m, day=1)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)


def main():
    st = db.DBNStore.from_file(str(BARS))
    a = st.to_ndarray()
    c = pd.DataFrame({"time": pd.to_datetime(a["ts_event"].astype("int64"), utc=True),
                      "iid": a["instrument_id"].astype("int64"),
                      "open": a["open"].astype("int64") / 1e9, "high": a["high"].astype("int64") / 1e9,
                      "low": a["low"].astype("int64") / 1e9, "close": a["close"].astype("int64") / 1e9,
                      "volume": a["volume"].astype("int64")})
    # ---------------- 1. integrity
    px = c[["open", "high", "low", "close"]]
    OUT["1_integrity"] = dict(
        bars=len(c), first=str(c.time.min()), last=str(c.time.max()),
        duplicate_minutes=int(c.time.duplicated().sum()),
        bad_ohlc=int(((c.high < px.max(axis=1)) | (c.low > px.min(axis=1))).sum()),
        off_tick=int(((px * 4) % 1 != 0).any(axis=1).sum()), nonpositive_volume=int((c.volume <= 0).sum()),
        minute_aligned=bool((c.time.dt.second == 0).all() and (c.time.dt.microsecond == 0).all()),
        metadata=dict(dataset=st.metadata.dataset, schema=str(st.metadata.schema), stype_in=str(st.metadata.stype_in),
                      symbols=st.metadata.symbols, n_mapping_intervals=len(st.metadata.mappings.get("NQ.c.0", []))))
    # ---------------- 1b. timestamp convention: CME bar ts_event vs bars rebuilt from pilot trades (ts_event floor)
    pil = []
    for f in sorted(Path("/home/user/aurum_data/databento/trades_cache").glob("*_T.parquet")):
        t = pd.read_parquet(f)
        t["m"] = pd.to_datetime(t.ts_event, utc=True).dt.floor("1min")
        g = t.groupby("m").agg(o=("price", "first"), h=("price", "max"), l=("price", "min"), cl=("price", "last"), v=("size", "sum"))
        pil.append(g)
    P = pd.concat(pil)
    J = P.join(c.set_index("time"), how="inner")
    OUT["1_timestamp_check_vs_pilot_trades"] = dict(
        minutes=len(J), exact_ohlc_match=float(((J.o == J.open) & (J.h == J.high) & (J.l == J.low) & (J.cl == J.close)).mean()),
        exact_volume_match=float((J.v == J.volume).mean()),
        note="pilot trades are cached per-window trade records; minutes at window edges are partial and may differ")
    edge_full = J[(J.v == J.volume)]
    OUT["1_timestamp_check_vs_pilot_trades"]["ohlc_match_where_volume_matches"] = float(
        ((edge_full.o == edge_full.open) & (edge_full.h == edge_full.high) & (edge_full.l == edge_full.low) & (edge_full.cl == edge_full.close)).mean())
    # ---------------- 1c. contract mapping / roll handling
    c["date_et"] = c.time.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    daily = c.groupby("date_et").iid.agg(lambda x: x.mode().iloc[0])
    multi = c.groupby("date_et").iid.nunique()
    changes = daily[daily != daily.shift()].index[1:]
    exp = [third_friday(y, m) for y in range(2017, 2022) for m in (3, 6, 9, 12)]
    roll_rows = []
    for d0 in changes:
        e = min(exp, key=lambda x: abs((d0 - x).days))
        prev = c[(c.date_et < d0)].iloc[-1]
        nxt = c[(c.date_et >= d0)].iloc[0]
        roll_rows.append(dict(first_day_new=str(d0.date()), nearest_expiry=str(e.date()), days_after_expiry=(d0 - e).days,
                              gap_pts=float(nxt.open - prev.close)))
    OUT["1_roll"] = dict(instrument_changes=len(changes), days_with_two_instruments=int((multi > 1).sum()), rolls=roll_rows)
    # ---------------- 1d. sessions (same rules as Aurum's LSE pipeline) + degraded-day exclusion
    d = c[["time", "open", "high", "low", "close", "volume"]].copy()
    d["trades"] = 0
    d["time_et"] = d.time.dt.tz_convert("America/New_York")
    d = add_sessions(d)
    mc = Market(d)
    # preregistered roll rule (MODEL_A_SPECIFICATION section 1): a session whose prior session is on a different
    # contract uses no prior-day level -> prev_ok requires the same CME instrument id as the prior session
    rth = c[(c.time.dt.tz_convert("America/New_York").dt.hour * 60 + c.time.dt.tz_convert("America/New_York").dt.minute).between(570, 959)]
    sess_iid = rth.groupby("date_et").iid.agg(lambda x: x.mode().iloc[0]).reindex(mc.days)
    same = np.r_[False, sess_iid.values[1:] == sess_iid.values[:-1]]
    cross = mc.prev_ok & ~same
    mc.prev_ok &= same
    mc.tradeable &= mc.prev_ok
    OUT["1_roll"]["sessions_with_cross_contract_prior_day_removed"] = int(cross.sum())
    bad = {x["date"] for x in json.load(open(HERE / "dev_degraded_days.json"))}
    degraded = np.array([str(x.date()) in bad for x in mc.days])
    mc.tradeable &= ~degraded
    ml = pickle.load(open("/home/user/aurum_data/market.pkl", "rb"))
    dev_l = ml.tradeable & (ml.split == "DEV")
    dev_c = mc.tradeable & (mc.split == "DEV")
    dl, dc = set(ml.days[dev_l]), set(mc.days[dev_c])
    OUT["1_sessions"] = dict(cme_sessions_ge380_rth_bars=int(mc.S), cme_dev_tradeable=int(dev_c.sum()), lse_dev_tradeable=int(dev_l.sum()),
                             both=len(dl & dc), only_cme=len(dc - dl), only_lse=len(dl - dc), degraded_sessions_excluded=int(degraded.sum()))
    # ---------------- 2. prior-day value areas (sessions tradeable on both)
    lv = {}
    for name, m in (("lse", ml), ("cme", mc)):
        idx = pd.Index(m.days)
        lv[name] = pd.DataFrame({k: m.prior(m.vp[k]) for k in ("poc", "vah", "val")}, index=idx)
        lv[name]["pdh"], lv[name]["pdl"] = m.prior(m.rth_high), m.prior(m.rth_low)
    common = sorted(dl & dc)
    L, C = lv["lse"].loc[common], lv["cme"].loc[common]
    diff = (C - L).abs()
    OUT["2_levels"] = {k: dict(median=float(diff[k].median()), p90=float(diff[k].quantile(0.9)), p99=float(diff[k].quantile(0.99)),
                               max=float(diff[k].max()), share_gt_1pt=float((diff[k] > 1).mean()), share_gt_5pt=float((diff[k] > 5).mean()))
                       for k in ("val", "vah", "poc", "pdh", "pdl")}
    # ---------------- 3. BV2-VA signals: CME vs LSE (DEV)
    sl = model_b2_candidates(ml, "VA"); sl = sl[ml.split[sl.s.values] == "DEV"].copy()
    sc = model_b2_candidates(mc, "VA"); sc = sc[mc.split[sc.s.values] == "DEV"].copy()
    sl["date"] = ml.days[sl.s.values]; sc["date"] = mc.days[sc.s.values]
    sl = sl[sl.date.isin(common)]; sc = sc[sc.date.isin(common)]
    kl = set(zip(sl.date, sl.k, sl.dir)); kc = set(zip(sc.date, sc.k, sc.dir))
    same_time = set(zip(sl.date, sl.k)) & set(zip(sc.date, sc.k))
    dir_flip = sum(1 for (dt, k) in same_time
                   if set(sl[(sl.date == dt) & (sl.k == k)].dir) != set(sc[(sc.date == dt) & (sc.k == k)].dir))
    # timing: LSE-only signals that have a CME signal, same date+dir, within +-5 / +-15 minutes
    sc_idx = sc.groupby(["date", "dir"]).k.apply(np.array).to_dict()

    def near(row, w):
        arr = sc_idx.get((row.date, row.dir))
        return arr is not None and np.any(np.abs(arr - row.k) <= w)
    lonly = sl[[(a_, b_, c_) not in kc for a_, b_, c_ in zip(sl.date, sl.k, sl.dir)]]
    OUT["3_signals"] = dict(common_sessions=len(common), lse_signals=len(kl), cme_signals=len(kc), identical=len(kl & kc),
                            jaccard=len(kl & kc) / len(kl | kc), lse_only=len(kl - kc), cme_only=len(kc - kl),
                            same_time_direction_disagree=int(dir_flip),
                            lse_only_with_cme_signal_within_5min=float(np.mean([near(r, 5) for r in lonly.itertuples()])) if len(lonly) else None,
                            lse_only_with_cme_signal_within_15min=float(np.mean([near(r, 15) for r in lonly.itertuples()])) if len(lonly) else None,
                            sessions_with_any_signal_cme=int(sc.date.nunique()))
    # ---------------- 4. sample size and power for the frozen E1 (signal-level filter-vs-base, DEV)
    N = len(sc)
    m_per_session = N / max(1, sc.date.nunique())
    sd_r = 0.0885 / 1.96 * math.sqrt(1234)   # dispersion of BV2-VA-4R net R implied by the preregistered V2 DEV CI (already published)
    za = {"A1 primary (Holm alpha 0.025, one-sided)": 1.95996, "A2 secondary (alpha 0.05, one-sided)": 1.64485}
    zb = 0.84162
    rows = []
    for prev_name, p, lo, hi in (("A1 RR>=5 & LASTMIN>=0", 0.069, 0.039, 0.120), ("A2 RR>=2 & LASTMIN>=0", 0.126, 0.083, 0.186)):
        for pp, tag in ((p, "point"), (lo, "pilot CI low"), (hi, "pilot CI high")):
            n1 = pp * N; n0 = N - n1
            se = sd_r * math.sqrt(1 / n1 + 1 / n0)
            z = za["A1 primary (Holm alpha 0.025, one-sided)"] if prev_name.startswith("A1") else za["A2 secondary (alpha 0.05, one-sided)"]
            deff = 1 + (m_per_session - 1) * 0.1      # assumed intra-session correlation 0.1 (sensitivity)
            rows.append(dict(condition=prev_name, prevalence=tag, p=pp, n_absorbed=round(n1), n_other=round(n0),
                             MDE_R_naive=round((z + zb) * se, 3), MDE_R_clustered_rho0_1=round((z + zb) * se * math.sqrt(deff), 3)))
    OUT["4_power"] = dict(dev_base_signals_cme=N, signals_per_signal_session=round(m_per_session, 2), sd_R_assumed=round(sd_r, 3),
                          sd_source="half-width 0.0885 of BV2-VA-4R DEV 95% CI, n=1234 (V2 results, already reported)",
                          base_mean_R_DEV_lse_v2=-0.085, table=rows)
    sc.to_csv(HERE / "cme_dev_bv2va_signals.csv", index=False)
    pickle.dump(mc, open("/home/user/aurum_data/market_cme_dev.pkl", "wb"))
    json.dump(OUT, open(HERE / "cme_rebuild.json", "w"), indent=1, default=str)
    print(json.dumps(OUT, indent=1, default=str))


if __name__ == "__main__":
    main()
