"""E1 Stage-0 pilot checks (E1_SPEC v1.2). OUTCOME-BLIND: no exit, return or post-decision data is used.

1. side-N share among trades                              (stop if > 20%)
2. pre-trade BBO semantics: sell-aggressor prints at bid_px_00, buy-aggressor at ask_px_00
3. Databento NQ.c.0 vs LSE NASDAQ100 1m close alignment   (stop if > 1 tick on > 5% of minutes)
4. F0: tick-rule sign accuracy vs exchange aggressor side; LSE print count vs CME trade count (P-A sessions)
5. absorption feature distributions and prevalence        (stop if < 5% or > 95%)
"""
from __future__ import annotations

import json
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

from absorption import features

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/databento/mbp-1")
LSE_RAW = Path("/home/user/aurum_data/raw")
TICKDIR = Path("/home/user/aurum_data/tick")


def load_window(s, start):
    f = RAW / f"NQ_mbp-1_{s}_{pd.Timestamp(start).strftime('%Y%m%dT%H%M')}.dbn.zst"
    df = db.DBNStore.from_file(str(f)).to_df().reset_index()
    df["ts_event"] = pd.to_datetime(df["ts_event"], utc=True)
    return df


def tick_rule(px: np.ndarray) -> np.ndarray:
    """+1 uptick / -1 downtick, zero ticks inherit the last non-zero sign (0 until the first change)."""
    d = np.sign(np.diff(px, prepend=px[0]))
    out = np.zeros_like(d)
    last = 0
    for i, x in enumerate(d):
        last = x if x != 0 else last
        out[i] = last
    return out


def main():
    pw = pd.read_csv(HERE / "e1_pilot_exact_windows.csv", parse_dates=["start", "end"])
    sig = pd.read_csv(HERE / "e1_signal_windows.csv", parse_dates=["start", "end"])
    pa_dates = {p.stem[8:] for p in TICKDIR.glob("NQ_tick_*.parquet")}
    lse = pd.concat([pd.read_parquet(LSE_RAW / f) for f in ("NQ_1m_2017_2021.parquet", "NQ_1m_2022_2026.parquet")])
    lse = lse.set_index("time").sort_index()
    trades_all, feats, align, f0, counts = [], [], [], [], []
    for r in pw.itertuples():
        df = load_window(r.s, r.start)
        t = df[df.action == "T"].copy()
        trades_all.append(t[["ts_event", "side", "price", "size", "bid_px_00", "ask_px_00", "instrument_id"]])
        # 3. alignment: last trade price per minute vs LSE 1m close
        m1 = t.set_index("ts_event").price.resample("1min").last().dropna()
        j = m1.to_frame("db").join(lse.close.rename("lse"), how="inner")
        align.append(j.assign(s=r.s))
        # 4. F0 tick rule vs true side (exclude side N)
        k = t[t.side.isin(["A", "B"])]
        if len(k) > 2:
            true = np.where(k.side.values == "B", 1, -1)
            tr = tick_rule(k.price.values.astype(float))
            ok = tr != 0
            f0.append(dict(s=int(r.s), n=int(ok.sum()), acc=float((tr[ok] == true[ok]).mean()),
                           vol_acc=float((k["size"].values[ok] * (tr[ok] == true[ok])).sum() / k["size"].values[ok].sum())))
        day = str(pd.Timestamp(r.start).tz_convert("America/New_York").date())
        if day in pa_dates:
            tk = pd.read_parquet(TICKDIR / f"NQ_tick_{day}.parquet")
            tk["time"] = pd.to_datetime(tk["time"], utc=True)
            n_lse = int(((tk.time >= r.start) & (tk.time < r.end)).sum())
            counts.append(dict(s=int(r.s), cme_trades=int(len(t)), lse_prints=n_lse,
                               cme_volume=int(t["size"].sum()),
                               lse_volume=int(tk["size"][(tk.time >= r.start) & (tk.time < r.end)].sum())))
        # 5. features for every base signal whose window lies inside this request window
        ss = sig[(sig.s == r.s) & (sig.start >= r.start) & (sig.end <= r.end)]
        for q in ss.itertuples():
            f = features(df, q.level, q.dir, int(pd.Timestamp(q.start).value), int(pd.Timestamp(q.end).value))
            feats.append(dict(s=int(q.s), k=int(q.k), dir=int(q.dir), **f))
    T = pd.concat(trades_all)
    A = pd.concat(align)
    F = pd.DataFrame(feats)
    sellers = T[T.side == "A"]
    buyers = T[T.side == "B"]
    res = {
        "windows_loaded": int(len(pw)), "trades": int(len(T)), "instrument_ids": sorted(map(int, T.instrument_id.unique())),
        "1_side_none_share": float((T.side == "N").mean()),
        "2_sell_aggr_at_prebid_share": float((sellers.price == sellers.bid_px_00).mean()),
        "2_buy_aggr_at_preask_share": float((buyers.price == buyers.ask_px_00).mean()),
        "3_minutes_compared": int(len(A)),
        "3_share_abs_diff_gt_1tick": float(((A.db - A.lse).abs() > 0.25).mean()),
        "3_median_abs_diff": float((A.db - A.lse).abs().median()),
        "4_F0_tickrule_accuracy_median": float(pd.DataFrame(f0).acc.median()) if f0 else None,
        "4_F0_tickrule_volume_accuracy_pooled": float(np.average(pd.DataFrame(f0).vol_acc, weights=pd.DataFrame(f0).n)) if f0 else None,
        "4_lse_vs_cme_counts": counts,
        "5_signals": int(len(F)),
        "5_absorption_prevalence": float(F.absorbed.mean()) if len(F) else None,
        "5_AR_quantiles": F.AR.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(2).to_dict() if len(F) else None,
        "5_PEN_quantiles": F.PEN.quantile([0.1, 0.5, 0.9]).round(2).to_dict() if len(F) else None,
        "5_LASTMIN_nonneg_share": float((F.LASTMIN >= 0).mean()) if len(F) else None,
        "5_AR_ge5_share": float((F.AR >= 5).mean()) if len(F) else None,
        "5_PEN_le2_share": float((F.PEN <= 2).mean()) if len(F) else None,
        "5_signal_side_none_share_median": float(F.side_none_share.median()) if len(F) else None,
    }
    stops = {
        "side_N_gt_20pct": res["1_side_none_share"] > 0.20,
        "alignment_gt_5pct": res["3_share_abs_diff_gt_1tick"] > 0.05,
        "prevalence_outside_5_95": not (0.05 <= (res["5_absorption_prevalence"] or 0) <= 0.95),
    }
    res["STOP_RULES_TRIGGERED"] = stops
    res["PROCEED_TO_STAGE_1"] = not any(stops.values())
    F.to_csv(HERE / "pilot_features.csv", index=False)
    json.dump(res, open(HERE / "pilot_results.json", "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
