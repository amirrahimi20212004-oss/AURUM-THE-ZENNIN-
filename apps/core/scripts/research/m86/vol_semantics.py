"""M86 Tier 0 — constrain what `volume` counts, empirically.

The vendor declares `volume_semantics = 'unknown'` against an unverified
metadata version. A vendor confirmation is not available here, so the
hypothesis space is narrowed from the data's own statistical signature instead.

Three candidate semantics, each with a distinct, falsifiable fingerprint:

  TICK COUNT   - a count of quote/trade updates. Should NOT drift with the
                 price level, should track realised range tightly, and should
                 show the known intraday liquidity profile.
  CONTRACTS    - a traded quantity. Should not drift with price level either,
                 but should be far less tightly coupled to range.
  NOTIONAL     - quantity x price. MUST drift upward with the price level;
                 gold ran ~1800 -> ~2400 over the corpus, so notional volume
                 would inherit roughly a 33% level drift that tick count
                 would not.

The level-drift test is the discriminating one and it is cheap.
"""

import json
import os
import statistics
from collections import defaultdict

import psycopg

SC = os.environ.get("AURUM_M86_WORKDIR", "/tmp/m86")
DSN = os.environ.get("AURUM_DSN", "postgresql://postgres:postgres@localhost:5432/aurum")

# Prices are integer mantissa+scale per ADR-0003/0010 — never float in storage.
# Reconstructed here only for ratio/rank statistics, never for a money figure.
QUERY = """
SELECT close_time,
       high_mantissa::float8  / (10 ^ high_scale)  AS high,
       low_mantissa::float8   / (10 ^ low_scale)   AS low,
       close_mantissa::float8 / (10 ^ close_scale) AS close,
       volume
FROM marketdata.candles
WHERE instrument = %s AND timeframe = '5m'
  AND open_time >= '2021-01-01' AND open_time < '2024-07-01'
ORDER BY close_time
"""


def main() -> None:
    out = {}
    with psycopg.connect(DSN) as conn:
        for inst in ("XAU/USD", "NAS100"):
            rows = conn.execute(QUERY, (inst,)).fetchall()
            rows = [r for r in rows if r[4] is not None]
            if not rows:
                print(f"{inst}: no volume")
                continue
            print(f"\n### {inst}  n={len(rows):,}")

            # --- 1. level drift: the discriminating test ----------------------
            by_year = defaultdict(list)
            price_by_year = defaultdict(list)
            for ct, _h, _lo, c, v in rows:
                by_year[ct.year].append(v)
                price_by_year[ct.year].append(c)
            print("  year   median_vol   median_price   vol/price")
            yr = {}
            for y in sorted(by_year):
                mv = statistics.median(by_year[y])
                mp = statistics.median(price_by_year[y])
                yr[y] = {"median_volume": mv, "median_price": mp, "ratio": mv / mp}
                print(f"  {y}   {mv:>10,.0f}   {mp:>12,.2f}   {mv/mp:>9.4f}")
            ys = sorted(yr)
            vol_drift = yr[ys[-1]]["median_volume"] / yr[ys[0]]["median_volume"]
            price_drift = yr[ys[-1]]["median_price"] / yr[ys[0]]["median_price"]
            print(f"  volume drift {vol_drift:.3f}x vs price drift {price_drift:.3f}x")

            # --- 2. integer-ness / granularity -------------------------------
            vals = [r[4] for r in rows]
            distinct = len(set(vals))
            small = sum(1 for v in vals if v < 10)
            print(
                f"  distinct values {distinct:,}  min {min(vals)}  max {max(vals):,}"
                f"  values<10: {small:,} ({100*small/len(vals):.2f}%)"
            )

            # --- 3. coupling to realised range -------------------------------
            tr = [h - lo for _, h, lo, c, v in rows]
            len(vals)

            def rank(x):
                idx = sorted(range(len(x)), key=lambda i: x[i])
                out_ = [0.0] * len(x)
                i = 0
                while i < len(idx):
                    j = i
                    while j + 1 < len(idx) and x[idx[j + 1]] == x[idx[i]]:
                        j += 1
                    a = (i + j) / 2.0 + 1.0
                    for k in range(i, j + 1):
                        out_[idx[k]] = a
                    i = j + 1
                return out_

            def pearson(a, b):
                ma, mb = sum(a) / len(a), sum(b) / len(b)
                sa = sum((x - ma) ** 2 for x in a) ** 0.5
                sb = sum((y - mb) ** 2 for y in b) ** 0.5
                return sum((x - ma) * (y - mb) for x, y in zip(a, b, strict=True)) / (
                    sa * sb
                )

            rho_range = pearson(rank([float(v) for v in vals]), rank(tr))
            print(f"  spearman(volume, high-low) = {rho_range:+.4f}")

            # --- 4. intraday profile -----------------------------------------
            by_hour = defaultdict(list)
            for ct, _h, _lo, _c, v in rows:
                by_hour[ct.hour].append(v)
            prof = {h: statistics.median(by_hour[h]) for h in sorted(by_hour)}
            peak = max(prof, key=prof.get)
            trough = min(prof, key=prof.get)
            print(
                f"  intraday median peaks at {peak:02d}:00 UTC ({prof[peak]:,.0f}), "
                f"troughs at {trough:02d}:00 UTC ({prof[trough]:,.0f}), "
                f"ratio {prof[peak]/max(1,prof[trough]):.1f}x"
            )

            out[inst] = {
                "n": len(rows),
                "by_year": yr,
                "volume_drift": vol_drift,
                "price_drift": price_drift,
                "distinct": distinct,
                "min": min(vals),
                "max": max(vals),
                "spearman_volume_range": rho_range,
                "intraday_median": prof,
                "peak_hour": peak,
                "trough_hour": trough,
            }
    os.makedirs(SC, exist_ok=True)
    with open(f"{SC}/vol_semantics.json", "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    print("\nVOLUME SEMANTICS PROBE COMPLETE")


if __name__ == "__main__":
    main()
