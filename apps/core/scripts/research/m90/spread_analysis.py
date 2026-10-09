"""M90 — measured cost of trading. A measurement study, not an alpha study.

Replaces Aurum's configured friction constant with measured distributions.
DOC-11 section 5/11 gives `CostModel` no defaults and defers both spread and
slippage to B-03; every economic verdict from M82 to M86 nonetheless rests on a
round-trip 0.25. This measures what is actually quoted.

Sessions come from `intelligence.sessions.classify_session` -- the production
classifier -- so every figure here is directly comparable with M83's session
partitions rather than approximately so.

Nothing here looks forward. Spread at tick t uses only bid/ask at tick t;
percentiles and z-scores use strictly trailing windows.
"""

from __future__ import annotations

import glob
import json
import math
import os
from collections import Counter, defaultdict

import pyarrow.parquet as pq

from aurum_core.intelligence.sessions import classify_session, is_weekend_closure

WORK = os.environ["WORK"]
TRAIL = 200_000  # trailing ticks for percentile/z-score state


def load(path_glob: str):
    """Return (ts, bid, ask) with the two tick schemas normalised.

    fx        : ts, symbol, bid, ask                (explicit bid)
    commodity : ts, symbol, price, volume, ask      (`price` IS the bid)
    """
    rows = []
    for f in sorted(glob.glob(path_glob)):
        t = pq.read_table(f)
        cols = t.column_names
        bid_col = "bid" if "bid" in cols else "price"
        if "ask" not in cols:
            continue
        rows.append((os.path.basename(f), t, bid_col))
    ts, bid, ask = [], [], []
    per_file = {}
    for name, t, bid_col in rows:
        a = t.column("ask").to_pylist()
        b = t.column(bid_col).to_pylist()
        s = t.column("ts").to_pylist()
        per_file[name] = {
            "rows": len(s),
            "missing_bid": sum(1 for x in b if x is None),
            "missing_ask": sum(1 for x in a if x is None),
            "first": str(min(s)) if s else None,
            "last": str(max(s)) if s else None,
        }
        ts += s
        bid += b
        ask += a
    order = sorted(range(len(ts)), key=lambda i: ts[i])
    seen = set()
    o_ts, o_bid, o_ask = [], [], []
    for i in order:
        if bid[i] is None or ask[i] is None:
            continue
        k = (ts[i], bid[i], ask[i])
        if k in seen:
            continue
        seen.add(k)
        o_ts.append(ts[i])
        o_bid.append(bid[i])
        o_ask.append(ask[i])
    return o_ts, o_bid, o_ask, per_file


def quantiles(v):
    if not v:
        return {}
    s = sorted(v)

    def q(p):
        return s[min(len(s) - 1, int(p * len(s)))]

    return {
        "n": len(s),
        "min": s[0],
        "median": q(0.50),
        "mean": sum(s) / len(s),
        "p75": q(0.75),
        "p90": q(0.90),
        "p95": q(0.95),
        "p99": q(0.99),
        "max": s[-1],
    }


def trailing_state(spreads, block=250_000, min_obs=50_000):
    """Strictly trailing percentile and z-score for every tick.

    An exact percentile against a long rolling window is O(n x window) and is
    not affordable over tens of millions of ticks. Instead each tick is ranked
    against the SORTED PREVIOUS BLOCK -- strictly backward-looking, never
    against itself or anything later -- which is O(n log n) overall.

    The z-score uses running sums over the same trailing blocks, so both state
    variables share one reference window and cannot disagree about what "recent"
    means.
    """
    import bisect

    n = len(spreads)
    pct: list[float | None] = [None] * n
    z: list[float | None] = [None] * n
    ref_sorted: list[float] = []
    ref_mean = ref_sd = 0.0
    cur: list[float] = []

    for i, v in enumerate(spreads):
        if ref_sorted and len(ref_sorted) >= min_obs:
            pct[i] = bisect.bisect_left(ref_sorted, v) / len(ref_sorted)
            if ref_sd > 0:
                z[i] = (v - ref_mean) / ref_sd
        cur.append(v)
        if len(cur) >= block:
            ref_sorted = sorted(cur)
            ref_mean = sum(cur) / len(cur)
            var = sum((x - ref_mean) ** 2 for x in cur) / len(cur)
            ref_sd = math.sqrt(max(var, 1e-18))
            cur = []
    return pct, z


def main() -> None:
    inst = os.environ.get("INSTRUMENT", "XAU/USD")
    pattern = os.environ["TICKS"]
    ts, bid, ask, per_file = load(pattern)
    n = len(ts)
    print(f"=== {inst} — {n:,} usable ticks ===")
    if not n:
        raise SystemExit("no ticks")
    print(f"  span {ts[0]} .. {ts[-1]}")

    spread = [a - b for a, b in zip(ask, bid, strict=True)]
    neg = sum(1 for s in spread if s < 0)
    print(f"  negative spreads: {neg:,} ({100*neg/n:.4f}%)")

    sess = [classify_session(t) for t in ts]
    wknd = sum(1 for t in ts if is_weekend_closure(t))
    print(f"  ticks inside declared weekend closure: {wknd:,} ({100*wknd/n:.3f}%)")

    out = {
        "instrument": inst,
        "n": n,
        "per_file": per_file,
        "first": str(ts[0]),
        "last": str(ts[-1]),
        "negative_spreads": neg,
        "weekend_ticks": wknd,
    }

    out["overall"] = quantiles(spread)
    print("\n=== SECTION 2 — SPREAD DISTRIBUTION ===")
    o = out["overall"]
    print(
        f"  overall  n={o['n']:,}  median={o['median']:.5f}  mean={o['mean']:.5f}  "
        f"p75={o['p75']:.5f} p90={o['p90']:.5f} p95={o['p95']:.5f} "
        f"p99={o['p99']:.5f} max={o['max']:.5f}"
    )

    for label, keyfn in (
        ("year", lambda i: ts[i].year),
        ("month", lambda i: f"{ts[i].year}-{ts[i].month:02d}"),
        ("session", lambda i: sess[i]),
    ):
        groups = defaultdict(list)
        for i in range(n):
            groups[keyfn(i)].append(spread[i])
        out[label] = {str(k): quantiles(v) for k, v in groups.items()}
        print(f"\n  -- by {label} --")
        for k in sorted(groups):
            q = out[label][str(k)]
            print(
                f"    {k!s:18} n={q['n']:>10,} median={q['median']:.5f} "
                f"p90={q['p90']:.5f} p95={q['p95']:.5f} p99={q['p99']:.5f}"
            )

    print("\n=== SECTION 3 — SPREAD STATE (thresholds from realised distribution) ===")
    pct, zsc = trailing_state(spread)
    have = [i for i in range(n) if pct[i] is not None]
    print(f"  states with trailing history: {len(have):,} ({100*len(have)/n:.1f}%)")
    if have:
        pv = [pct[i] for i in have]
        counts = Counter()
        for i in have:
            p = pct[i]
            if p >= 0.90:
                counts["expansion"] += 1
            elif p <= 0.10:
                counts["compression"] += 1
            else:
                counts["normal"] += 1
        out["state_occupancy"] = {k: v / len(have) for k, v in counts.items()}
        for k, v in counts.items():
            print(f"    {k:12} {v:>10,}  ({100*v/len(have):.2f}%)")
        out["pct_check"] = quantiles(pv)
        zv = [zsc[i] for i in have if zsc[i] is not None]
        if zv:
            zq = quantiles(zv)
            out["zscore"] = zq
            print(
                f"    spread_zscore  median={zq['median']:+.3f}  "
                f"p90={zq['p90']:+.3f}  p99={zq['p99']:+.3f}  max={zq['max']:+.2f}"
            )
            out["state_expansion_z"] = sum(1 for x in zv if x >= 2.0) / len(zv)
            print(
                f"    share with z >= +2 (expansion): "
                f"{100*out['state_expansion_z']:.2f}%"
            )

    print("\n=== SECTION 4 — EXECUTION REALITY (round-trip, price units) ===")
    med = out["overall"]["median"]
    surface = {}
    for label, val in (
        ("assumed 0.25", 0.25),
        ("assumed 0.50", 0.50),
        ("assumed 1.00", 1.00),
        ("MEASURED median", med),
    ):
        surface[label] = {"entry": val / 2, "exit": val / 2, "round_trip": val}
        print(
            f"    {label:18} entry={val/2:.5f}  exit={val/2:.5f}  round_trip={val:.5f}"
        )
    surface["MEASURED p95"] = {"round_trip": out["overall"]["p95"]}
    print(f"    {'MEASURED p95':18} round_trip={out['overall']['p95']:.5f}")
    out["execution_surface"] = surface

    with open(f"{WORK}/m90_{inst.replace('/','')}_spread.json", "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    print("\nSPREAD ANALYSIS COMPLETE")


if __name__ == "__main__":
    main()
