"""Post-EX1 mechanism discovery — Phase 4 audit of data already held (no outcome-based test, no download).

Outputs descriptive market-structure quantities needed for power calculations: return scale by horizon, spread,
top-of-book depth, event rates, and the time-of-day selection of the held mbp-1 windows. Files dated >= 2022
(validation/holdout era, from the E1 pilot) are counted by filename only and never opened.
Run: PYTHONPATH=../src python data_audit.py
"""
from __future__ import annotations

import json
import pickle
import re
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MBP = Path("/home/user/aurum_data/databento/mbp-1")
ET = "America/New_York"


def bar_scales(m):
    """Std and mean |Δ| of RTH close-to-close changes (pts) by horizon; DEV tradeable sessions only."""
    ok = m.tradeable & (m.split == "DEV")
    C = m.C[ok]
    yrs = np.array([d.year for d in m.days[ok]])
    out = {}
    for h in (1, 5, 15, 30):
        d = C[:, h::h] - C[:, :-h:h][:, : C[:, h::h].shape[1]]
        row = {}
        for y in np.unique(yrs):
            x = d[yrs == y].ravel()
            x = x[~np.isnan(x)]
            row[str(y)] = dict(sd=round(float(x.std()), 3), mad=round(float(np.abs(x).mean()), 3),
                               kurt=round(float(pd.Series(x).kurt()), 2))
        out[f"{h}m"] = row
    pr = {str(y): round(float(np.nanmedian(m.C[ok][yrs == y, -1])), 1) for y in np.unique(yrs)}
    return out, pr


def mbp_file_stats(f):
    a = db.DBNStore.from_file(str(f)).to_ndarray()
    if len(a) == 0:
        return None
    ts = a["ts_recv"].astype("int64")
    act = a["action"].astype("U1")
    bp, ap = a["bid_px_00"].astype("int64") / 1e9, a["ask_px_00"].astype("int64") / 1e9
    bs, as_ = a["bid_sz_00"].astype("int64"), a["ask_sz_00"].astype("int64")
    good = (bp > 0) & (ap > bp) & (ap < 1e6)
    spr = np.round((ap - bp)[good] / 0.25).astype(int)
    tr = act == "T"
    dur_min = (ts[-1] - ts[0]) / 6e10
    mid = (bp + ap) / 2
    s = pd.Series(mid[good], index=pd.to_datetime(ts[good]))
    m10 = s.resample("10s").last().dropna()
    r10 = m10.diff().dropna().values
    t0 = pd.Timestamp(ts[0], tz="UTC").tz_convert(ET)
    return dict(file=f.name, start_et=str(t0), minutes=dur_min, records=len(a), trades=int(tr.sum()),
                trade_volume=int(a["size"][tr].astype("int64").sum()),
                bbo_updates=int((np.diff(bp) != 0).sum() + (np.diff(ap) != 0).sum() + (np.diff(bs) != 0).sum() + (np.diff(as_) != 0).sum()),
                spread_1tick_share=float((spr == 1).mean()) if len(spr) else np.nan,
                spread_mean_ticks=float(spr.mean()) if len(spr) else np.nan,
                bid_sz_median=float(np.median(bs[good])), ask_sz_median=float(np.median(as_[good])),
                r10_sd=float(r10.std()) if len(r10) > 5 else np.nan, n10=len(r10))


def main():
    m = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    out = {}
    out["bar_return_scale_pts"], out["median_close_by_year"] = bar_scales(m)
    files = sorted(MBP.glob("*.dbn.zst"))
    yr = lambda p: int(re.search(r"_(\d{4})\d{4}T", p.name).group(1))
    dev = [p for p in files if yr(p) <= 2021]
    out["held_mbp1_files"] = dict(total=len(files), dev=len(dev), dated_2022_plus_not_opened=len(files) - len(dev),
                                  dev_gb=round(sum(p.stat().st_size for p in dev) / 1e9, 3))
    rows = [r for r in (mbp_file_stats(p) for p in dev) if r]
    S = pd.DataFrame(rows)
    S["year"] = S.start_et.str[:4]
    S["hour_et"] = pd.to_datetime(S.start_et.str[:19]).dt.hour
    tot_min = S.minutes.sum()
    out["held_mbp1_dev"] = dict(
        files=len(S), minutes=round(float(tot_min), 1), records=int(S.records.sum()), trades=int(S.trades.sum()),
        trades_per_min=round(float(S.trades.sum() / tot_min), 1), volume_per_min=round(float(S.trade_volume.sum() / tot_min), 1),
        bbo_updates_per_min=round(float(S.bbo_updates.sum() / tot_min), 1),
        spread_1tick_share_median=round(float(S.spread_1tick_share.median()), 4),
        spread_1tick_share_p10=round(float(S.spread_1tick_share.quantile(0.1)), 4),
        top_size_median_by_year=S.groupby("year")[["bid_sz_median", "ask_sz_median"]].median().round(1).to_dict("index"),
        r10s_sd_pts_by_year=S.groupby("year").r10_sd.median().round(3).to_dict(),
        window_start_hour_et_share=(S.hour_et.value_counts(normalize=True).sort_index().round(3)).to_dict(),
        median_window_minutes=round(float(S.minutes.median()), 1))
    rth_hours = {h: (60 if h > 9 else 30) / 390 for h in range(9, 16)}
    out["uniform_rth_hour_share"] = {h: round(v, 3) for h, v in rth_hours.items()}
    S.to_csv(HERE / "held_mbp1_dev_file_stats.csv", index=False)
    json.dump(out, open(HERE / "data_audit.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()


def time_weighted_spread(n=150, seed=5):
    """Time-weighted spread distribution (ticks) and top-of-book depth on a random subset of held DEV files."""
    files = sorted(p for p in MBP.glob("*.dbn.zst") if int(re.search(r"_(\d{4})\d{4}T", p.name).group(1)) <= 2021)
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(files), size=min(n, len(files)), replace=False)
    res = {}
    for i in pick:
        f = files[i]
        a = db.DBNStore.from_file(str(f)).to_ndarray()
        ts = a["ts_recv"].astype("int64")
        bp, ap = a["bid_px_00"].astype("int64") / 1e9, a["ask_px_00"].astype("int64") / 1e9
        dt = np.diff(ts).astype(float)
        g = (bp[:-1] > 0) & (ap[:-1] > bp[:-1]) & (ap[:-1] < 1e6)
        spr = np.round((ap - bp)[:-1][g] / 0.25).astype(int)
        w = dt[g]
        y = re.search(r"_(\d{4})\d{4}T", f.name).group(1)
        r = res.setdefault(y, {"w": 0.0, "w1": 0.0, "w2": 0.0, "wsum": 0.0})
        r["w"] += w.sum(); r["w1"] += w[spr == 1].sum(); r["w2"] += w[spr == 2].sum(); r["wsum"] += (w * spr).sum()
    return {y: dict(share_1tick=round(r["w1"] / r["w"], 3), share_2tick=round(r["w2"] / r["w"], 3),
                    mean_ticks=round(r["wsum"] / r["w"], 3)) for y, r in sorted(res.items())}
