"""M98: how many EFFECTIVELY INDEPENDENT instruments can Aurum reach?

Nominal instrument count is not the answer -- a cross-section of correlated names
carries far less information than its size suggests.  This script enumerates the
vendor catalogue, pulls daily closes for a sample, and measures the effective
count two ways:

  participation ratio   N_eff = (sum L)^2 / sum L^2     -- effective sample size
  Marchenko-Pastur      count of L > (1+sqrt(n/T))^2    -- statistically real factors

They answer different questions and give different numbers; both are reported.

Credentials: reads AURUM_MARKETDATA_LSE_API_KEY from the environment, falling back
to apps/core/.env.  The key is never written to disk or logged by this script.

Stdlib only.  Run from the repository root:  python3 docs/evidence/m98/universe_census.py
"""

from __future__ import annotations

import copy
import json
import math
import os
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-m98-census/1.0 (+internal, historical-only)"
ENV = Path("apps/core/.env")

# The vendor accepts `timeframe`, and SILENTLY IGNORES unknown parameters.
# Asking for `interval=1d` returns 1-minute bars with no error.  See
# data_quality/known_failures.yaml KF-008.
TIMEFRAME = "1d"


def _api_key() -> str:
    key = os.environ.get("AURUM_MARKETDATA_LSE_API_KEY")
    if key:
        return key
    for line in ENV.read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set and not found in apps/core/.env")


def _get(key: str, path: str, **params: str | int):
    url = f"{BASE}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(
        url, headers={"x-api-key": key, "User-Agent": UA, "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=90) as response:
        return json.loads(response.read().decode())


def _eigenvalues(matrix: list[list[float]]) -> list[float]:
    """Symmetric eigenvalues by cyclic Jacobi rotation."""
    a = copy.deepcopy(matrix)
    n = len(a)
    for _ in range(120):
        largest = max(
            ((abs(a[i][j]), i, j) for i in range(n) for j in range(i + 1, n)), default=(0.0, 0, 0)
        )
        if largest[0] < 1e-9:
            break
        _, p, q = largest
        theta = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
        c, s = math.cos(theta), math.sin(theta)
        for k in range(n):
            akp, akq = a[k][p], a[k][q]
            a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
        for k in range(n):
            apk, aqk = a[p][k], a[q][k]
            a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
    return sorted((a[i][i] for i in range(n)), reverse=True)


def _correlation(x: list[float], y: list[float]) -> float:
    mx, my = sum(x) / len(x), sum(y) / len(y)
    vx = sum((v - mx) ** 2 for v in x)
    vy = sum((v - my) ** 2 for v in y)
    if vx <= 0 or vy <= 0:
        return 0.0
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(vx * vy)


def main() -> None:
    key = _api_key()
    catalog = _get(key, "/catalog")
    print(f"catalogue: {len(catalog):,} symbols")

    def pick(dataset: str, count: int, min_years: float = 8.0) -> list[str]:
        rows = [
            r for r in catalog
            if r["dataset"] == dataset and r.get("live") == 1 and (r.get("years") or 0) >= min_years
        ]
        rows.sort(key=lambda r: -(r.get("ticks") or 0))
        return [r["symbol"] for r in rows[:count]]

    wanted = pick("stocks", 60) + pick("fx", 15) + pick("crypto", 10, 5.0) + pick("futures", 4)
    series: dict[str, dict[str, float]] = {}
    for symbol in wanted:
        try:
            bars = _get(
                key, "/candles", symbol=symbol, timeframe=TIMEFRAME,
                start="2018-01-01T00:00:00", end="2026-09-01T00:00:00", order="asc", limit=5000,
            )
        except Exception:
            continue
        closes = {b["ts"][:10]: float(b["close"]) for b in bars if b.get("close")}
        if len(closes) >= 800:
            series[symbol] = closes

    dates = sorted(set.intersection(*(set(v) for v in series.values())))
    symbols = sorted(series)
    returns = [
        [
            math.log(series[s][b] / series[s][a]) if series[s][a] > 0 else 0.0
            for a, b in zip(dates, dates[1:])
        ]
        for s in symbols
    ]
    n, t = len(returns), len(returns[0])
    print(f"return matrix: {n} instruments x {t} days")

    corr = [[1.0 if i == j else _correlation(returns[i], returns[j]) for j in range(n)] for i in range(n)]
    eigenvalues = _eigenvalues(corr)
    total = sum(eigenvalues)
    n_eff = total**2 / sum(v * v for v in eigenvalues)
    bound = (1 + math.sqrt(n / t)) ** 2
    real_factors = sum(1 for v in eigenvalues if v > bound)

    print(f"\nparticipation ratio  N_eff = {n_eff:.1f} of {n}  (ratio {n_eff / n:.3f})")
    print(f"Marchenko-Pastur bound = {bound:.2f}; eigenvalues above it = {real_factors}")
    print(f"largest eigenvalue = {eigenvalues[0]:.1f} ({100 * eigenvalues[0] / n:.1f}% of trace)")

    tradeable = sum(
        1 for r in catalog
        if r["dataset"] in ("stocks", "fx", "crypto", "futures")
        and r.get("live") == 1 and (r.get("years") or 0) >= 5
    )
    print(f"\nlive tradeable universe (>=5y): {tradeable:,}")
    print(f"PROJECTED EFFECTIVE INDEPENDENT: {tradeable * n_eff / n:,.0f}")
    print("  (extrapolation -- adding names from the same factors lowers the ratio,")
    print("   so this is an optimistic ceiling)")


if __name__ == "__main__":
    main()
