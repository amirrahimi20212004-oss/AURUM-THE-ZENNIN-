"""M91 Section 0 -- (a) test T6 cross-instrument concurrency, and (b) recompute
the XAU/USD spread distribution with the contaminated window excluded.

Handles both LSE tick schemas: metals/index files carry (price, ask) where
price is the bid; fx files carry (bid, ask).
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq

OUT = Path(sys.argv[1])
XAU_DIR = Path(sys.argv[2])
XM_DIR = Path(sys.argv[3])

BAD_START, BAD_END = "2026-06-22", "2026-06-26"  # end exclusive


def read_spreads(path: Path):
    """Yield (ts, spread) for either tick schema."""
    pf = pq.ParquetFile(path)
    names = set(pf.schema_arrow.names)
    bid_col = "bid" if "bid" in names else "price"
    for rg in range(pf.num_row_groups):
        tb = pf.read_row_group(rg, columns=["ts", bid_col, "ask"]).to_pydict()
        for ts, b, a in zip(tb["ts"], tb[bid_col], tb["ask"], strict=True):
            if a is None or b is None:
                continue
            yield ts, a - b


def pcts(v: list[float]) -> dict[str, float]:
    if not v:
        return {}
    s = sorted(v)
    n = len(s)

    def q(p: float) -> float:
        return s[min(n - 1, max(0, int(p * n)))]

    return {
        "n": n,
        "min": s[0],
        "median": q(0.50),
        "mean": sum(s) / n,
        "p75": q(0.75),
        "p90": q(0.90),
        "p95": q(0.95),
        "p99": q(0.99),
        "max": s[-1],
    }


def main() -> None:
    res: dict[str, object] = {}

    # ---- (b) XAU with the contaminated window removed ---------------------
    clean: list[float] = []
    by_day: dict[str, list[float]] = defaultdict(list)
    excluded = 0
    for f in sorted(XAU_DIR.glob("ticks_*.parquet")):
        for ts, sp in read_spreads(f):
            d = ts.strftime("%Y-%m-%d")
            if BAD_START <= d < BAD_END:
                excluded += 1
                continue
            clean.append(sp)
            by_day[d].append(sp)
    res["XAUUSD_clean"] = pcts(clean)
    res["XAUUSD_excluded_ticks"] = excluded
    res["XAUUSD_daily_clean"] = {
        d: {
            "n": len(v),
            "median": pcts(v)["median"],
            "p95": pcts(v)["p95"],
            "max": pcts(v)["max"],
        }
        for d, v in sorted(by_day.items())
    }

    # ---- (a) T6: cross-instrument behaviour over the same days ------------
    xm: dict[str, object] = {}
    for f in sorted(XM_DIR.glob("*.parquet")):
        daily: dict[str, list[float]] = defaultdict(list)
        allv: list[float] = []
        for ts, sp in read_spreads(f):
            daily[ts.strftime("%Y-%m-%d")].append(sp)
            allv.append(sp)
        inside = [v for d, vs in daily.items() if BAD_START <= d < BAD_END for v in vs]
        outside = [
            v for d, vs in daily.items() if not (BAD_START <= d < BAD_END) for v in vs
        ]
        xm[f.stem] = {
            "overall": pcts(allv),
            "inside_bad_window": pcts(inside),
            "outside_bad_window": pcts(outside),
            "ratio_median_inside_over_outside": (
                pcts(inside)["median"] / pcts(outside)["median"]
                if inside and outside and pcts(outside)["median"]
                else None
            ),
            "daily": {
                d: {"n": len(v), "median": pcts(v)["median"], "max": pcts(v)["max"]}
                for d, v in sorted(daily.items())
            },
        }
    res["cross_market"] = xm

    # XAU's own inside/outside ratio, for the same comparison.
    res["XAUUSD_ratio_median_inside_over_outside"] = None
    OUT.write_text(json.dumps(res, indent=1, default=float))
    c = res["XAUUSD_clean"]
    print(
        f"XAU clean n={c['n']:,} median={c['median']:.4f} p90={c['p90']:.4f} "
        f"p95={c['p95']:.4f} p99={c['p99']:.4f} max={c['max']:.4f} "
        f"(excluded {excluded:,})"
    )
    for k, v in xm.items():
        o = v["overall"]
        print(
            f"  {k}: n={o['n']:,} median={o['median']:.6f} max={o['max']:.6f} "
            f"ratio_in/out={v['ratio_median_inside_over_outside']}"
        )


if __name__ == "__main__":
    main()
