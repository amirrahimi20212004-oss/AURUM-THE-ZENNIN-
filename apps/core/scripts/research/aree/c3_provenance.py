"""C3 provenance for XAU/USD and GC.F 5m, 2016-2022: data properties only.

    python3 c3_provenance.py   # writes docs/evidence/aree/c3_provenance.json

No failed-breakout signal or outcome is computed. Disclosed exposure:
the clock check correlates 5m changes of XAU/USD with GC.F, and that
period was already SEEN (exposure ledger X06). 2009-2015 is never
fetched (proposed reserve R02; aree_data family_floor=2016).

Checks: rows and span; duplicates; OHLC consistency; bars by UTC
hour-of-week (session shape, daily and weekend breaks); the clock lag
(5m-change cross-correlation XAU vs GC, lags -6..+6 bars, 30 sampled
weeks a year, both DST regimes); the gap distribution between
consecutive bars; the fraction of bars masked by the FX-fix window; the
price level ratio XAU/GC (a sanity check on the basis, not a model).
"""

from __future__ import annotations

import json
import math
import random
import statistics as st
from datetime import UTC, datetime, timedelta
from pathlib import Path

import aree_data
import c3_guard

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
YEARS = range(2016, 2023)


def parse(
    rows: list[dict[str, object]]
) -> dict[datetime, tuple[float, float, float, float]]:
    out = {}
    for r in rows:
        t = datetime.strptime(
            str(r["ts"])[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S"
        ).replace(tzinfo=UTC)
        out[t] = tuple(float(r[k]) for k in ("open", "high", "low", "close"))  # type: ignore[arg-type]
    return out  # type: ignore[return-value]


def main() -> None:
    rng = random.Random(3)
    out: dict[str, object] = {"window": "2016-2022", "timeframe": "5m"}
    data = {}
    for s in ("XAU/USD", "GC.F"):
        rows = aree_data.fetch(s, "5m", YEARS, family_floor=2016)
        b = parse(rows)
        data[s] = b
        ts = sorted(b)
        gaps = [(ts[i] - ts[i - 1]).total_seconds() / 60 for i in range(1, len(ts))]
        how: dict[int, int] = {}
        for t in ts:
            how[t.weekday() * 24 + t.hour] = how.get(t.weekday() * 24 + t.hour, 0) + 1
        out[s] = {
            "rows": len(rows),
            "first": ts[0].isoformat(),
            "last": ts[-1].isoformat(),
            "duplicates": len(rows) - len(b),
            "bad_ohlc": sum(
                1
                for o, h, lo, c in b.values()
                if not (lo <= min(o, c) and h >= max(o, c))
            ),
            "off_grid_timestamps": sum(1 for t in ts if t.minute % 5 or t.second),
            "gap_minutes_counts": {
                k: sum(1 for g in gaps if (g == k if k != 999 else g > 60))
                for k in (5, 10, 15, 30, 60, 999)
            },
            "bars_by_utc_hour_of_week_min_max": [min(how.values()), max(how.values())],
            "empty_utc_hours_of_week": sorted(h for h in range(168) if h not in how),
            "fraction_masked_fx_fix": sum(1 for t in ts if c3_guard.masked(t))
            / len(ts),
        }
    # clock check XAU vs GC
    lags: dict[int, int] = {}
    x, g = data["XAU/USD"], data["GC.F"]
    for y in YEARS:
        weeks = [datetime(y, 1, 5, tzinfo=UTC) + timedelta(weeks=k) for k in range(50)]
        for w0 in rng.sample(weeks, 30):
            grid = [w0 + timedelta(minutes=5 * k) for k in range(5 * 288)]
            rx = {
                i: math.log(x[t][3] / x[grid[i - 1]][3])
                for i, t in enumerate(grid)
                if i and t in x and grid[i - 1] in x
            }
            rg = {
                i: math.log(g[t][3] / g[grid[i - 1]][3])
                for i, t in enumerate(grid)
                if i and t in g and grid[i - 1] in g
            }
            best, bc = 0, -2.0
            for lag in range(-6, 7):
                pr = [(rx[i], rg[i + lag]) for i in rx if i + lag in rg]
                if len(pr) < 300:
                    continue
                a, b = zip(*pr, strict=True)
                ma, mb = st.fmean(a), st.fmean(b)
                num = sum((p - ma) * (q - mb) for p, q in pr)
                den = math.sqrt(
                    sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)
                )
                cc = num / den if den else 0.0
                if cc > bc:
                    best, bc = lag, cc
            lags[best] = lags.get(best, 0) + 1
    out["clock_best_lag_bars_xau_vs_gc"] = dict(sorted(lags.items()))
    common = sorted(set(x) & set(g))
    ratio = [x[t][3] / g[t][3] for t in common[:: max(1, len(common) // 2000)]]
    out["xau_over_gc_close_ratio_median_p01_p99"] = [
        st.median(ratio),
        sorted(ratio)[len(ratio) // 100],
        sorted(ratio)[-len(ratio) // 100],
    ]
    (EV / "c3_provenance.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
