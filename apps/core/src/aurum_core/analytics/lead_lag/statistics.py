"""Deterministic, `Decimal`-only lead/lag statistics (`docs/60` §9,
ADR-0044). No floats, no AI/ML anywhere in this module. Pearson
correlation, the Cross-Correlation Function, and the permutation/
bootstrap routines are each independently reimplemented here -- no
import from `analytics.correlation` or `analytics.cointegration`,
despite all three sharing a schema (ADR-0044 Context).

`cross_correlation`, `lag_sweep`, and `max_correlation_lag` all reduce
to the same underlying primitive -- correlate `series_a` against
`series_b` shifted by a candidate lag `k`, swept across a range of `k`.
They differ only in which lags are searched (bidirectional vs.
directional) and what is reported, never in the correlation formula
itself (ADR-0044 Context). `permutation_p_value`/
`bootstrap_confidence_interval` extend `analytics.correlation`'s own
identical resolution of this platform's now three-times-confirmed
finding: no `erf`, inverse-normal-CDF, Student's-t, or hyperbolic-trig
implementation exists anywhere in this codebase.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.common.rng import SeededRng

LeadLagMethod = Literal["cross_correlation", "lag_sweep", "max_correlation_lag"]
ALL_LEAD_LAG_METHODS: frozenset[str] = frozenset(get_args(LeadLagMethod))


def is_valid_lead_lag_method(value: str) -> bool:
    return value in ALL_LEAD_LAG_METHODS


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `analytics.correlation
    .CorrelationParameters`/`analytics.cointegration
    .CointegrationParameters`'s identical precedent (ADR-0044
    Decision)."""

    max_lag: int = 10
    permutation_trials: int = 200
    bootstrap_resamples: int = 200
    confidence_level: Decimal = Decimal("0.95")
    seed: int = 1337

    def __post_init__(self) -> None:
        if self.max_lag < 1:
            raise ValueError("max_lag must be a positive integer")
        if self.permutation_trials < 1:
            raise ValueError("permutation_trials must be a positive integer")
        if self.bootstrap_resamples < 1:
            raise ValueError("bootstrap_resamples must be a positive integer")
        if not (Decimal(0) < self.confidence_level < Decimal(1)):
            raise ValueError("confidence_level must be strictly between 0 and 1")


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfidenceInterval:
    lower: Decimal
    upper: Decimal
    confidence_level: Decimal


def mean(series: Sequence[Decimal]) -> Decimal:
    if not series:
        raise ValueError("series must not be empty")
    return sum(series, Decimal(0)) / Decimal(len(series))


def clean_paired_series(
    series_a: Sequence[Decimal | None], series_b: Sequence[Decimal | None]
) -> tuple[tuple[Decimal, ...], tuple[Decimal, ...]]:
    """`docs/60` §9.6: listwise deletion -- any index where either raw
    series is `None` is dropped from both series before any lag
    shifting happens. Requires equal length *before* deletion (an
    unequal-length pair is rejected outright, never silently
    truncated) and at least two remaining paired points afterward. A
    disclosed simplification: dropping a gap mildly compresses the
    time axis across it, the same caveat `analytics.correlation`'s own
    listwise deletion already carries, now relevant to a temporally
    ordered computation for the first time (ADR-0044 Context)."""
    if len(series_a) != len(series_b):
        raise ValueError(
            "series_a and series_b must have equal length before missing-value "
            f"removal, got {len(series_a)} and {len(series_b)}"
        )
    cleaned_a: list[Decimal] = []
    cleaned_b: list[Decimal] = []
    for a, b in zip(series_a, series_b, strict=True):
        if a is None or b is None:
            continue
        cleaned_a.append(a)
        cleaned_b.append(b)
    if len(cleaned_a) < 2:
        raise ValueError(
            "fewer than two paired observations remain after removing missing "
            f"values, got {len(cleaned_a)}"
        )
    return tuple(cleaned_a), tuple(cleaned_b)


def is_constant_series(series: Sequence[Decimal]) -> bool:
    """`docs/60` §9.6: `True` if every value in `series` is identical.
    Checked once upfront against the full cleaned series (an explicit,
    clearly-labelled rejection), independent of the per-lag degenerate-
    window skip `compute_cross_correlation_function` already performs
    as a safety net for shorter, edge-of-range windows."""
    if not series:
        raise ValueError("series must not be empty")
    first = series[0]
    return all(value == first for value in series)


def pearson_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> Decimal:
    """`docs/60` §9.1's building block -- independently reimplemented,
    mirrors `analytics.correlation.pearson_correlation`'s identical
    formula. Raises `ValueError` if either series has zero variance or
    fewer than 2 paired points."""
    if len(series_a) != len(series_b):
        raise ValueError(
            f"series_a and series_b must have equal length, got {len(series_a)} "
            f"and {len(series_b)}"
        )
    if len(series_a) < 2:
        raise ValueError("series must have at least 2 paired points")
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
            "pearson correlation is undefined: at least one series has zero variance"
        )
    return covariance / denominator


def shift_pair(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal], lag: int
) -> tuple[tuple[Decimal, ...], tuple[Decimal, ...]]:
    """`docs/60` §9.1: the paired subset used to test lag `k`. For
    `k >= 0`, `series_a[t]` is compared against `series_b[t+k]` -- a
    strong correlation means series A leads series B. For `k < 0`, the
    roles invert -- a strong correlation means series B leads series A
    (ADR-0044 Context)."""
    n = len(series_a)
    if lag >= 0:
        return tuple(series_a[: n - lag]), tuple(series_b[lag:])
    shift = -lag
    return tuple(series_a[shift:]), tuple(series_b[: n - shift])


def compute_cross_correlation_function(
    series_a: Sequence[Decimal],
    series_b: Sequence[Decimal],
    *,
    min_lag: int,
    max_lag: int,
) -> tuple[tuple[int, Decimal], ...]:
    """`docs/60` §9.1/§9.2: the Cross-Correlation Function -- Pearson
    correlation at every lag `k` in `[min_lag, max_lag]`. A candidate
    lag whose shifted window happens to be degenerate (fewer than 2
    points, or zero variance in either shifted slice) is skipped from
    the returned function rather than raising -- mirrors `analytics
    .correlation.bootstrap_confidence_interval`'s identical "skip
    degenerate trials" discipline. Callers needing the full curve for
    monitoring ("correlation by lag," `docs/60` §8) call this function
    directly -- no persisted table stores it (ADR-0044 Context)."""
    if min_lag > max_lag:
        raise ValueError(
            f"min_lag must not exceed max_lag, got min_lag={min_lag} > "
            f"max_lag={max_lag}"
        )
    results: list[tuple[int, Decimal]] = []
    for lag in range(min_lag, max_lag + 1):
        shifted_a, shifted_b = shift_pair(series_a, series_b, lag)
        if len(shifted_a) < 2:
            continue
        try:
            correlation = pearson_correlation(shifted_a, shifted_b)
        except ValueError:
            continue
        results.append((lag, correlation))
    return tuple(results)


def find_best_lag(ccf: Sequence[tuple[int, Decimal]]) -> tuple[int, Decimal]:
    """`docs/60` §9.3: the lag with the strongest `|correlation|`.
    Deterministic tie-break: smallest `|lag|` first, then lowest signed
    `lag` -- never an unspecified "first found" (ADR-0044 Context)."""
    if not ccf:
        raise ValueError(
            "cross-correlation function is empty: no candidate lag produced a "
            "defined correlation"
        )
    return min(ccf, key=lambda item: (-abs(item[1]), abs(item[0]), item[0]))


def permutation_p_value(
    series_a: Sequence[Decimal],
    series_b: Sequence[Decimal],
    *,
    observed_correlation: Decimal,
    params: LeadLagParameters | None = None,
) -> Decimal:
    """`docs/60` §9.4: extends `analytics.correlation
    .permutation_p_value`'s pattern -- shuffle the *lagged* `series_b`
    slice against the *lagged* `series_a` slice under the null
    hypothesis of no association at this specific lag, recompute
    Pearson correlation on each shuffle, and report the fraction of
    shuffles whose `|correlation|` meets or exceeds the observed
    value."""
    resolved_params = params or LeadLagParameters()
    rng = SeededRng(seed=resolved_params.seed)
    extreme_count = 0
    for _ in range(resolved_params.permutation_trials):
        shuffled_b = rng.shuffled(series_b)
        trial_correlation = pearson_correlation(series_a, shuffled_b)
        if abs(trial_correlation) >= abs(observed_correlation):
            extreme_count += 1
    return Decimal(extreme_count) / Decimal(resolved_params.permutation_trials)


def bootstrap_confidence_interval(
    series_a: Sequence[Decimal],
    series_b: Sequence[Decimal],
    *,
    params: LeadLagParameters | None = None,
) -> ConfidenceInterval:
    """`docs/60` §9.5: extends `analytics.correlation
    .bootstrap_confidence_interval`'s pattern -- resample the paired
    observations at the best lag with replacement, recompute the
    correlation on each resample, sort, and read the `alpha/2`/
    `1-alpha/2` percentile-indexed bounds. A resample that happens to
    be degenerate is skipped rather than raising."""
    resolved_params = params or LeadLagParameters()
    rng = SeededRng(seed=resolved_params.seed)
    n = len(series_a)
    resampled: list[Decimal] = []
    for _ in range(resolved_params.bootstrap_resamples):
        indices = rng.choices_with_replacement(range(n), n)
        resample_a = [series_a[i] for i in indices]
        resample_b = [series_b[i] for i in indices]
        try:
            resampled.append(pearson_correlation(resample_a, resample_b))
        except ValueError:
            continue
    if len(resampled) < 2:
        raise ValueError(
            "bootstrap resampling produced too few valid resamples to compute a "
            "confidence interval -- the input series may be too small or too "
            "close to constant"
        )
    resampled.sort()
    resample_count = len(resampled)
    alpha = (Decimal(1) - resolved_params.confidence_level) / Decimal(2)
    lower_idx = max(0, min(int(alpha * Decimal(resample_count)), resample_count - 1))
    upper_idx = max(
        0,
        min(
            int((Decimal(1) - alpha) * Decimal(resample_count)) - 1, resample_count - 1
        ),
    )
    return ConfidenceInterval(
        lower=resampled[lower_idx],
        upper=resampled[upper_idx],
        confidence_level=resolved_params.confidence_level,
    )
