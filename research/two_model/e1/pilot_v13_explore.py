"""Zero-cost, outcome-blind measurement study on already-purchased pilot data:
(a) recompute v1.2 features with the uint32 fix; (b) candidate v1.3 per-price-level absorption ratio;
(c) cache trade records per window (local only, never committed: vendor data)."""
import json
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

from absorption import features

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/databento/mbp-1")
CACHE = Path("/home/user/aurum_data/databento/trades_cache"); CACHE.mkdir(exist_ok=True)
pw = pd.read_csv(HERE / "e1_pilot_exact_windows.csv", parse_dates=["start", "end"])
sig = pd.read_csv(HERE / "e1_signal_windows.csv", parse_dates=["start", "end"])


def per_level(t, level, direction):
    """Max over defended price levels P (P <= level for longs) of executed aggressor volume at P while P was the
    best bid, divided by the displayed best-bid size at the first such trade."""
    if direction > 0:
        k = t[(t.side == "A") & (t.price <= level) & (t.price == t.bid_px_00)]
        disp_col = "bid_sz_00"
    else:
        k = t[(t.side == "B") & (t.price >= level) & (t.price == t.ask_px_00)]
        disp_col = "ask_sz_00"
    if k.empty:
        return 0.0, 0, 0
    g = k.groupby("price").agg(exe=("size", "sum"), first_disp=(disp_col, "first"))
    g["ratio"] = g.exe / g.first_disp.clip(lower=1)
    best = g.loc[g.exe.idxmax()]
    return float(best.ratio), int(best.exe), int(best.first_disp)


rows = []
for r in pw.itertuples():
    f = RAW / f"NQ_mbp-1_{r.s}_{pd.Timestamp(r.start).strftime('%Y%m%dT%H%M')}.dbn.zst"
    df = db.DBNStore.from_file(str(f)).to_df().reset_index()
    df["ts_event"] = pd.to_datetime(df["ts_event"], utc=True)
    for c in ("size", "bid_sz_00", "ask_sz_00"):
        df[c] = df[c].astype("int64")
    df[df.action == "T"][["ts_event", "side", "price", "size", "bid_px_00", "bid_sz_00", "ask_px_00", "ask_sz_00"]] \
        .to_parquet(CACHE / (f.name.replace(".dbn.zst", "_T.parquet")))
    ss = sig[(sig.s == r.s) & (sig.start >= r.start) & (sig.end <= r.end)]
    for q in ss.itertuples():
        a, b = int(pd.Timestamp(q.start).value), int(pd.Timestamp(q.end).value)
        fv = features(df, q.level, q.dir, a, b)
        ts = df.ts_event.astype("int64")
        t = df[(df.action == "T") & (ts >= a) & (ts < b)]
        lr, le, ld = per_level(t, q.level, q.dir)
        rows.append(dict(s=int(q.s), k=int(q.k), dir=int(q.dir), **fv, level_ratio=lr, level_exec=le, level_disp=ld))
F = pd.DataFrame(rows)
F.to_csv(HERE / "pilot_features_v12fixed_v13candidate.csv", index=False)
out = dict(signals=len(F),
           v12_fixed=dict(prevalence=float(F.absorbed.mean()), AR_ge5=float((F.AR >= 5).mean()),
                          PEN_le2=float((F.PEN <= 2).mean()), LASTMIN_ge0=float((F.LASTMIN >= 0).mean())),
           v13_level_ratio_quantiles=F.level_ratio.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(2).to_dict(),
           v13_level_ratio_ge5=float((F.level_ratio >= 5).mean()),
           v13_level_ratio_ge5_and_PEN_le2_and_LASTMIN_ge0=float(((F.level_ratio >= 5) & (F.PEN <= 2) & (F.LASTMIN >= 0)).mean()),
           v13_no_defended_level_share=float((F.level_exec == 0).mean()),
           level_disp_median=float(F.level_disp[F.level_exec > 0].median()))
json.dump(out, open(HERE / "pilot_v13_explore.json", "w"), indent=1)
print(json.dumps(out, indent=1))
