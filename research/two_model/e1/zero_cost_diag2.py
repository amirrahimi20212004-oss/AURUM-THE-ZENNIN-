"""Diagnostic 2: tolerance-based trade matching (LSE prints vs CME trades) on pilot windows with held LSE ticks.
Zero cost; no outcomes. For each LSE print: is there a CME trade at the same price (and same size) within +-dt?
For unmatched LSE prints: where is the price relative to the CME pre-trade BBO at that moment?"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from zero_cost_diag import load

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/databento/mbp-1")
TICK = Path("/home/user/aurum_data/tick")
pw = pd.read_csv(HERE / "e1_pilot_exact_windows.csv", parse_dates=["start", "end"])
held = {p.stem[8:]: p for p in TICK.glob("NQ_tick_*.parquet")}
rows, rel = [], []
lag_samples = []
for r in pw.itertuples():
    date = str(pd.Timestamp(r.start).tz_convert("America/New_York").date())
    if date not in held:
        continue
    d = load(RAW / f"NQ_mbp-1_{r.s}_{pd.Timestamp(r.start).strftime('%Y%m%dT%H%M')}.dbn.zst")
    T = d[d.act == "T"].sort_values("ts").reset_index(drop=True)
    book = d[d.act != "T"].sort_values("ts")
    tk = pd.read_parquet(held[date])
    tk["t"] = pd.to_datetime(tk["time"], utc=True).astype("int64")
    tk = tk[(tk.t >= pd.Timestamp(r.start).value) & (tk.t < pd.Timestamp(r.end).value)].sort_values("t").reset_index(drop=True)
    if tk.empty or T.empty:
        continue
    res = dict(s=int(r.s), lse_prints=len(tk), cme_trades=len(T), lse_vol=int(tk["size"].sum()), cme_vol=int(T.sz.sum()))
    # nearest CME trade at the same price (merge_asof by price) - signed lag LSE minus CME
    a = tk[["t", "price", "size"]].rename(columns={"price": "px"}).sort_values("t")
    b = T[["ts", "px", "sz", "side"]].sort_values("ts")
    for tol_ms in (5, 50, 1000):
        m = pd.merge_asof(a, b, left_on="t", right_on="ts", by="px", direction="nearest", tolerance=tol_ms * 1_000_000)
        res[f"lse_with_same_px_cme_within_{tol_ms}ms"] = float(m.ts.notna().mean())
        res[f"lse_with_same_px_size_within_{tol_ms}ms"] = float((m.ts.notna() & (m.sz == m["size"])).mean())
        if tol_ms == 50:
            lag_samples.append(((m.t - m.ts) / 1e6).dropna())
    m2 = pd.merge_asof(b, a, left_on="ts", right_on="t", by="px", direction="nearest", tolerance=50_000_000)
    res["cme_with_same_px_lse_within_50ms"] = float(m2.t.notna().mean())
    res["cme_vol_with_lse_within_50ms"] = float(m2.sz[m2.t.notna()].sum() / m2.sz.sum())
    # unmatched LSE prints: price vs CME pre-event BBO (latest book record at or before the print time, lag-corrected later)
    m = pd.merge_asof(a, b, left_on="t", right_on="ts", by="px", direction="nearest", tolerance=1_000_000_000)
    un = m[m.ts.isna()][["t", "px", "size"]]
    if len(un):
        bb = pd.merge_asof(un.sort_values("t"), book[["ts", "bpx", "apx"]].sort_values("ts"), left_on="t", right_on="ts", direction="backward")
        pos = np.select([bb.px == bb.bpx, bb.px == bb.apx, (bb.px > bb.bpx) & (bb.px < bb.apx), bb.px < bb.bpx, bb.px > bb.apx],
                        ["at_bid", "at_ask", "inside", "below_bid", "above_ask"], "unknown")
        rel.extend(pos.tolist())
    # LSE size distribution vs CME size distribution
    res["lse_size1_share"] = float((tk["size"] == 1).mean()); res["cme_size1_share"] = float((T.sz == 1).mean())
    res["lse_max_size"] = int(tk["size"].max()); res["cme_max_size"] = int(T.sz.max())
    rows.append(res)
R = pd.DataFrame(rows)
lag = pd.concat(lag_samples)
out = dict(windows=len(R), lse_over_cme_vol=float(R.lse_vol.sum() / R.cme_vol.sum()),
           lse_over_cme_count=float(R.lse_prints.sum() / R.cme_trades.sum()),
           **{c: float(np.average(R[c], weights=R.lse_prints)) for c in R.columns if c.startswith("lse_with")},
           cme_with_same_px_lse_within_50ms=float(np.average(R.cme_with_same_px_lse_within_50ms, weights=R.cme_trades)),
           cme_vol_with_lse_within_50ms=float(np.average(R.cme_vol_with_lse_within_50ms, weights=R.cme_vol)),
           lag_ms_LSE_minus_CME_quantiles=lag.quantile([0.05, 0.25, 0.5, 0.75, 0.95]).round(3).to_dict(),
           unmatched_lse_price_position=pd.Series(rel).value_counts(normalize=True).round(3).to_dict() if rel else {},
           unmatched_lse_count=len(rel),
           size1_share_lse_median=float(R.lse_size1_share.median()), size1_share_cme_median=float(R.cme_size1_share.median()),
           max_size_lse_median=float(R.lse_max_size.median()), max_size_cme_median=float(R.cme_max_size.median()))
json.dump(dict(summary=out, per_window=rows), open(HERE / "zero_cost_diag2.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
