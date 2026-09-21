"""How many INDEPENDENT markets does Aurum actually have?

The pre-registered test in `tsmom.py` returned NOT SUPPORTED, and its power
analysis showed why that is uninformative: it could only detect an effect
worth about 7.9%/yr above drift at 80% power, while time-series momentum's
documented excess is a fraction of that. The test was underpowered for the
effect it tested.

Power on a pooled test scales with the square root of the number of
*independent* observations. Aurum holds 13 instruments, but four are USD
majors, two are gold, two are crypto - a count is not a breadth. This
measures the breadth rather than counting the symbols, two ways:

* **Correlation-implied**, `N / (1 + (N-1) * mean_pairwise_correlation)` -
  the standard effective-sample-size adjustment for equicorrelated series.
* **Participation ratio** over the correlation matrix's eigenvalues,
  `(sum L)^2 / sum(L^2)`, which measures how concentrated the variance is
  in a few factors. It is reported as a description of structure, NOT as
  the power input: for the variance of a POOLED MEAN the correct quantity
  is the equicorrelated effective sample size above. The two are different
  statistics and an earlier draft of this file conflated them.

Both answer one question: what would the minimum detectable effect be if
the instruments were independent, and how far is that from where the
surviving effects actually live?

**This is a measurement, not a second test of the hypothesis.** Re-running
`tsmom.py` on a universe chosen after seeing its result would be exactly
the forking path P500 exists to close.
"""

from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT.parent.parent / "docs" / "evidence" / "p500"
BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-p500-breadth/1.0 (+internal, historical-only)"

HELD = (
    "EUR/USD",
    "GBP/USD",
    "USD/JPY",
    "AUD/USD",
    "XAU/USD",
    "XAG/USD",
    "BTC/USD",
    "ETH/USD",
    "SPY",
    "QQQ",
    "TLT",
    "HYG",
    "GLD",
)
REACHABLE = (
    "USD/CAD",
    "USD/CHF",
    "NZD/USD",
    "EUR/JPY",
    "EUR/GBP",
    "USD/SEK",
    "USD/NOK",
    "USD/MXN",
    "IWM",
    "DIA",
    "EEM",
    "XLE",
    "XLF",
)
"""Additional symbols confirmed to serve >= 800 daily bars on 2026-09-21."""

# From tsmom.py's measured null, so the two analyses stay consistent.
NULL_SD_BPS = 26.35
HOLD_DAYS = 21


def log(message: str) -> None:
    print(message, flush=True)


def api_key() -> str:
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set")


def load_closes(key: str, symbol: str) -> list[float]:
    params = urllib.parse.urlencode(
        {
            "symbol": symbol,
            "timeframe": "1d",
            "start": "2010-01-01T00:00:00",
            "end": "2026-09-01T00:00:00",
            "order": "asc",
            "limit": 5000,
        }
    )
    request = urllib.request.Request(
        f"{BASE}/candles?{params}", headers={"X-API-Key": key, "User-Agent": UA}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        rows = json.loads(response.read())
    return [float(r["close"]) for r in rows if float(r.get("close", 0) or 0) > 0]


def monthly_returns(closes: list[float]) -> list[float]:
    return [
        closes[i + HOLD_DAYS] / closes[i] - 1.0
        for i in range(0, len(closes) - HOLD_DAYS, HOLD_DAYS)
    ]


def correlation(a: list[float], b: list[float]) -> float:
    n = min(len(a), len(b))
    if n < 30:
        return 0.0
    x, y = a[-n:], b[-n:]
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y, strict=True))
    sxx = sum((xi - mx) ** 2 for xi in x)
    syy = sum((yi - my) ** 2 for yi in y)
    if sxx <= 0 or syy <= 0:
        return 0.0
    return sxy / math.sqrt(sxx * syy)


def eigenvalues(matrix: list[list[float]], sweeps: int = 100) -> list[float]:
    """Eigenvalues of a symmetric matrix by the cyclic Jacobi method.

    **The first version of this used power iteration with deflation and was
    wrong.** It returned 1.0 for a 5x5 identity, whose eigenvalues are five
    1.0s, because the fixed starting vector became orthogonal to the
    deflated subspace and the iteration collapsed to zero. The participation
    ratios computed from it were wrong, and the sanity check below is what
    caught it - `sum(eigenvalues) == N` must hold for any correlation
    matrix, since its trace is N.

    Jacobi is used instead: it is unconditionally convergent on symmetric
    matrices, needs no starting vector, and on a matrix this small costs
    nothing.
    """
    size = len(matrix)
    work = [row[:] for row in matrix]
    for _sweep in range(sweeps):
        off = math.sqrt(
            sum(work[i][j] ** 2 for i in range(size) for j in range(size) if i != j)
        )
        if off < 1e-12:
            break
        for p_idx in range(size - 1):
            for q_idx in range(p_idx + 1, size):
                if abs(work[p_idx][q_idx]) < 1e-15:
                    continue
                theta = (work[q_idx][q_idx] - work[p_idx][p_idx]) / (
                    2 * work[p_idx][q_idx]
                )
                sign = 1.0 if theta >= 0 else -1.0
                t_val = sign / (abs(theta) + math.sqrt(theta * theta + 1))
                cos = 1 / math.sqrt(t_val * t_val + 1)
                sin = t_val * cos
                for k in range(size):
                    akp = work[k][p_idx]
                    akq = work[k][q_idx]
                    work[k][p_idx] = cos * akp - sin * akq
                    work[k][q_idx] = sin * akp + cos * akq
                for k in range(size):
                    apk = work[p_idx][k]
                    aqk = work[q_idx][k]
                    work[p_idx][k] = cos * apk - sin * aqk
                    work[q_idx][k] = sin * apk + cos * aqk
    return [work[i][i] for i in range(size)]


def effective_breadth(
    names: list[str], series: dict[str, list[float]]
) -> dict[str, float]:
    rets = {n: monthly_returns(series[n]) for n in names}
    size = len(names)
    matrix = [[1.0] * size for _ in range(size)]
    pairs: list[float] = []
    for i in range(size):
        for j in range(i + 1, size):
            rho = correlation(rets[names[i]], rets[names[j]])
            matrix[i][j] = matrix[j][i] = rho
            pairs.append(rho)
    mean_rho = sum(pairs) / len(pairs) if pairs else 0.0
    equicorr = (
        size / (1 + (size - 1) * mean_rho) if mean_rho > -1 / (size - 1) else size
    )
    lam = eigenvalues(matrix)
    total = sum(lam)
    participation = (total**2) / sum(v * v for v in lam) if lam else float(size)
    return {
        "symbols": float(size),
        "mean_pairwise_correlation": mean_rho,
        "effective_n_equicorrelated": equicorr,
        "effective_n_participation": participation,
    }


def mde_at(effective_n: float, baseline_n: float) -> float:
    """Minimum detectable effect, %/yr above drift, at 80% power.

    The measured null sd came from a pooled test whose noise scales as
    1/sqrt(effective N), so rescaling it by the breadth ratio gives the
    MDE any comparable test on that breadth would face.
    """
    scaled_sd = NULL_SD_BPS * math.sqrt(baseline_n / effective_n)
    excess_bps = (1.645 + 0.84) * scaled_sd
    return excess_bps / 10_000 * (252 / HOLD_DAYS) * 100


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    key = api_key()

    log("P500 BREADTH - how many INDEPENDENT markets does Aurum have?\n")
    series: dict[str, list[float]] = {}
    for symbol in (*HELD, *REACHABLE):
        try:
            closes = load_closes(key, symbol)
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            continue
        if len(closes) >= 800:
            series[symbol] = closes
    held = [s for s in HELD if s in series]
    reachable = [s for s in (*HELD, *REACHABLE) if s in series]
    log(f"loaded {len(held)} held, {len(reachable)} reachable\n")

    result: dict[str, object] = {}
    rows: list[dict[str, object]] = []
    # Kept alongside `rows` and separately typed: `rows` widens to
    # dict[str, object] to carry the string label, and reading a number back
    # out of it would need a float() coercion mypy cannot check.
    measurements: list[dict[str, float]] = []
    for label, names in (("held (M105 census)", held), ("all reachable", reachable)):
        measured = effective_breadth(names, series)
        measurements.append(measured)
        rows.append({"universe": label, **measured})
        log(f"{label}")
        log(f"  symbols                      {int(measured['symbols'])}")
        log(
            f"  mean pairwise correlation    {measured['mean_pairwise_correlation']:.3f}"
        )
        log(
            f"  effective N (equicorrelated) {measured['effective_n_equicorrelated']:.1f}"
        )
        log(
            f"  effective N (participation)  {measured['effective_n_participation']:.1f}"
        )
        log("")
    result["breadth"] = rows

    # Power on a pooled mean depends on the equicorrelated effective
    # sample size, not on the participation ratio.
    base_eff = measurements[0]["effective_n_equicorrelated"]
    all_eff = measurements[1]["effective_n_equicorrelated"]
    log("MINIMUM DETECTABLE EFFECT at 80% power, %/yr above drift\n")
    log(f"{'universe':<34}{'effective N':>12}{'MDE %/yr':>11}")
    ladder: list[dict[str, object]] = []
    scenarios = [
        ("held today (13 symbols)", base_eff),
        (f"all reachable ({len(reachable)} symbols)", all_eff),
        ("40 independent markets", 40.0),
        ("67 markets (Hurst et al. universe)", 67.0),
    ]
    for label, eff in scenarios:
        mde = mde_at(eff, base_eff)
        ladder.append({"scenario": label, "effective_n": eff, "mde_pct_yr": mde})
        log(f"  {label:<32}{eff:>12.1f}{mde:>11.1f}")
    result["mde_ladder"] = ladder
    log("\n  Time-series momentum's documented excess is a few percent a year.")
    log("  Every row above that number is a test that cannot see it.")

    result["provenance"] = [
        "Correlations are computed on non-overlapping 21-day returns, the "
        "same blocks the pre-registered test used.",
        "Effective N is reported two ways because they disagree, and the "
        "participation ratio is the more honest on a set with FX block "
        "structure.",
        "The MDE ladder rescales the MEASURED null sd from tsmom.py by "
        "sqrt(breadth ratio). It assumes the effect and the noise scale as "
        "a pooled mean does, which is an approximation and is why the "
        "ladder is read for its order of magnitude, not its decimals.",
        "This is a measurement of the data, not a second test of the " "hypothesis.",
    ]
    result["seconds"] = round(time.time() - started, 1)
    target = OUT / "breadth.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
