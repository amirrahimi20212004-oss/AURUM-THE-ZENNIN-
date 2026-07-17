"""Deterministic, `Decimal`-only statistical primitives (`docs/45`
§5.5). No floats, no randomness, no AI/ML anywhere in this module.

Pearson/Spearman/rolling/lagged correlation, z-score, and spread
statistics are real, working implementations. `CointegrationTest`/
`HalfLifeEstimator` are named **interfaces only** -- zero concrete
implementations, per the instruction's own "Interface" wording
(ADR-0029 Context) -- the identical "inject an evaluator, ship the seam
without the engine" shape `research_scheduler.executor.
ResearchJobExecutor` already established.

Rank correlation is independently reimplemented here, not imported from
`discovery` (which has its own rank-correlation Information Coefficient
statistic) -- this module has no import path to `discovery` regardless
(common-only contract), mirroring the "mirrors X's own precedent,
independently reimplemented" pattern `edge`/`probability`/
`execution_analysis`/`discovery`/`feature_mining` already set relative
to `intelligence`/`research`/`paper`/`shadow`'s own metric
implementations.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol, runtime_checkable


def mean(series: Sequence[Decimal]) -> Decimal:
    if not series:
        raise ValueError("series must be non-empty")
    return sum(series, Decimal(0)) / Decimal(len(series))


def stdev(series: Sequence[Decimal]) -> Decimal:
    """Sample standard deviation (ddof=1) -- requires at least 2 points."""
    if len(series) < 2:
        raise ValueError("series must have at least 2 points for a stdev")
    series_mean = mean(series)
    variance = sum(((x - series_mean) ** 2 for x in series), Decimal(0)) / Decimal(
        len(series) - 1
    )
    return variance.sqrt()


def _require_paired(series_a: Sequence[Decimal], series_b: Sequence[Decimal]) -> int:
    if len(series_a) != len(series_b):
        raise ValueError(
            f"series_a and series_b must have equal length, got "
            f"{len(series_a)} and {len(series_b)}"
        )
    if len(series_a) < 2:
        raise ValueError("series must have at least 2 paired observations")
    return len(series_a)


def pearson_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> Decimal:
    _require_paired(series_a, series_b)
    mean_a, mean_b = mean(series_a), mean(series_b)
    covariance = sum(
        ((a - mean_a) * (b - mean_b) for a, b in zip(series_a, series_b, strict=True)),
        Decimal(0),
    )
    variance_a = sum(((a - mean_a) ** 2 for a in series_a), Decimal(0))
    variance_b = sum(((b - mean_b) ** 2 for b in series_b), Decimal(0))
    denominator = (variance_a * variance_b).sqrt()
    if denominator == 0:
        raise ValueError(
            "correlation is undefined: at least one series has zero variance"
        )
    return covariance / denominator


def _rank(series: Sequence[Decimal]) -> tuple[Decimal, ...]:
    """Average-rank tie handling, 1-indexed."""
    order = sorted(range(len(series)), key=lambda i: series[i])
    ranks = [Decimal(0)] * len(series)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and series[order[j + 1]] == series[order[i]]:
            j += 1
        average_rank = Decimal(i + j + 2) / Decimal(2)
        for k in range(i, j + 1):
            ranks[order[k]] = average_rank
        i = j + 1
    return tuple(ranks)


def spearman_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> Decimal:
    _require_paired(series_a, series_b)
    return pearson_correlation(_rank(series_a), _rank(series_b))


def rolling_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal], *, window: int
) -> tuple[Decimal, ...]:
    n = _require_paired(series_a, series_b)
    if window < 2:
        raise ValueError("window must be >= 2")
    if window > n:
        raise ValueError(f"window ({window}) must not exceed series length ({n})")
    return tuple(
        pearson_correlation(
            series_a[start : start + window], series_b[start : start + window]
        )
        for start in range(n - window + 1)
    )


def lagged_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal], *, lag: int
) -> Decimal:
    """Supports Lead/Lag relationship discovery: `lag > 0` compares
    `series_a[t]` against `series_b[t + lag]` (A leads B by `lag`
    periods); `lag < 0` is the symmetric case (B leads A)."""
    n = _require_paired(series_a, series_b)
    if abs(lag) >= n:
        raise ValueError(f"abs(lag) ({abs(lag)}) must be less than series length ({n})")
    if lag >= 0:
        a_slice = series_a[: n - lag] if lag > 0 else series_a
        b_slice = series_b[lag:]
    else:
        a_slice = series_a[-lag:]
        b_slice = series_b[: n + lag]
    return pearson_correlation(a_slice, b_slice)


def zscore(value: Decimal, series: Sequence[Decimal]) -> Decimal:
    series_stdev = stdev(series)
    if series_stdev == 0:
        raise ValueError("z-score is undefined: series has zero variance")
    return (value - mean(series)) / series_stdev


def zscore_series(series: Sequence[Decimal]) -> tuple[Decimal, ...]:
    series_mean = mean(series)
    series_stdev = stdev(series)
    if series_stdev == 0:
        raise ValueError("z-score is undefined: series has zero variance")
    return tuple((value - series_mean) / series_stdev for value in series)


@dataclass(frozen=True, slots=True, kw_only=True)
class SpreadStatistics:
    mean: Decimal
    stdev: Decimal
    minimum: Decimal
    maximum: Decimal
    current: Decimal


def spread_statistics(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> SpreadStatistics:
    _require_paired(series_a, series_b)
    spread = tuple(a - b for a, b in zip(series_a, series_b, strict=True))
    return SpreadStatistics(
        mean=mean(spread),
        stdev=stdev(spread),
        minimum=min(spread),
        maximum=max(spread),
        current=spread[-1],
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationTestResult:
    is_cointegrated: bool | None
    test_statistic: Decimal | None
    notes: str


@runtime_checkable
class CointegrationTest(Protocol):
    """Named interface only (ADR-0029 Context) -- a real Engle-Granger/
    ADF cointegration test needs a regression + critical-value table
    this deterministic foundation milestone does not implement. A
    future Statistical Arbitrage Lab milestone supplies a concrete
    implementation without changing any call site."""

    def test(
        self, series_a: Sequence[Decimal], series_b: Sequence[Decimal]
    ) -> CointegrationTestResult: ...


@runtime_checkable
class HalfLifeEstimator(Protocol):
    """Named interface only (ADR-0029 Context) -- a real half-life
    estimate needs an AR(1)-on-residuals regression this deterministic
    foundation milestone does not implement."""

    def estimate(self, spread_series: Sequence[Decimal]) -> Decimal | None: ...
