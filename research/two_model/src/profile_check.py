"""Phase 8 follow-up F1: accuracy of the 1m-bar volume-profile approximation vs exact tick-built profiles.

Preregistered question: are prior-day POC/VAH/VAL from the uniform-in-range 1m approximation within the 5-pt
proximity tolerance used by B-B/B-E of the exact (trade-print) values? Sample: 20 sessions drawn with a fixed
seed from DEV+VAL tradeable sessions.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from engine import TICK, _value_area, volume_profile
from lse3_fetch import export
from run import OUT, load

TICKDIR = Path("/home/user/aurum_data/tick")
TICKDIR.mkdir(exist_ok=True)


def exact_profile(df: pd.DataFrame):
    px = np.rint(df.price.values / TICK).astype(np.int64)
    lo = px.min()
    counts = np.bincount(px - lo, weights=df["size"].values.astype(float))
    return _value_area(counts, lo * TICK)


def main(n=20, seed=2026):
    m, _ = load()
    pool = np.flatnonzero(m.tradeable & np.isin(m.split, ["DEV", "VAL"]))
    pick = np.sort(np.random.default_rng(seed).choice(pool, n, replace=False))
    rows = []
    for si in pick:
        day = m.days[si]
        a = (day + pd.Timedelta(minutes=570)).tz_localize("America/New_York").tz_convert("UTC")
        b = a + pd.Timedelta(minutes=390)
        f = TICKDIR / f"NQ_tick_{day.date()}.parquet"
        if not f.exists():
            export("futures", "NASDAQ100", "tick", a.strftime("%Y-%m-%d %H:%M:%S"), b.strftime("%Y-%m-%d %H:%M:%S"), f)
        t = pd.read_parquet(f)
        ex = exact_profile(t)
        ap = volume_profile(m.H[si], m.L[si], m.V[si])
        rows.append(dict(day=str(day.date()), trades=len(t), vol_ticks=float(t["size"].sum()),
                         vol_1m=float(m.V[si].sum()),
                         **{f"exact_{k}": x for k, x in zip(("poc", "vah", "val"), ex)},
                         **{f"approx_{k}": x for k, x in zip(("poc", "vah", "val"), ap)}))
        print(rows[-1], flush=True)
    d = pd.DataFrame(rows)
    summ = {}
    for k in ("poc", "vah", "val"):
        err = (d[f"approx_{k}"] - d[f"exact_{k}"]).abs()
        summ[k] = dict(median_abs_err=float(err.median()), p90_abs_err=float(err.quantile(0.9)),
                       max_abs_err=float(err.max()), share_within_5pts=float((err <= 5).mean()))
    summ["volume_ratio_1m_over_ticks_median"] = float((d.vol_1m / d.vol_ticks).median())
    json.dump(dict(rows=rows, summary=summ), open(OUT / "profile_check.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
