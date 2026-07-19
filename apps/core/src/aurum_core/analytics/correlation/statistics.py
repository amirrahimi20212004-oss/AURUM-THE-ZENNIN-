"""Deterministic, `Decimal`-only correlation statistics (`docs/58` §9,
ADR-0042). No floats, no AI/ML anywhere in this module. Pearson,
Spearman, and Kendall's tau-b are each independently reimplemented here
-- no import from `relationship_discovery`, which already implements
Pearson/Spearman for its own, unrelated relationship-lifecycle purpose
(ADR-0042 Context); both modules remain common-only leaves.

`permutation_p_value`/`bootstrap_confidence_interval` extend, rather
than invent, this platform's only two existing precedents for
significance testing and confidence intervals without a closed-form
special function (`discovery.validation.run_permutation_test`;
`research.robustness.bootstrap_confidence_interval`) -- a repository-wide
search before this milestone began confirmed no `erf`, inverse-normal-
CDF, Student's-t, or hyperbolic-trig implementation exists anywhere in
this codebase (ADR-0042 Context). Both are seeded via
`common.rng.SeededRng`, the platform's only sanctioned randomness
source, and are therefore exactly reproducible given the same seed and
trial count -- "deterministic" in the same sense every seeded
Monte-Carlo/bootstrap routine in this platform already is.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.common.rng import SeededRng

CorrelationMethod = Literal["pearson", "spearman", "kendall_tau"]
ALL_CORRELATION_METHODS: frozenset[str] = frozenset(get_args(CorrelationMethod))


def is_valid_correlation_method(value: str) -> bool:
    return value in ALL_CORRELATION_METHODS


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `relationship_discovery
    .ValidationParameters`'s identical precedent (ADR-0042 Decision)."""

    permutation_trials: int = 200
    bootstrap_resamples: int = 200
    confidence_level: Decimal = Decimal("0.95")
    seed: int = 1337

    def __post_init__(self) -> None:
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


def _require_paired(series_a: Sequence[Decimal], series_b: Sequence[Decimal]) -> None:
    if len(series_a) != len(series_b):
        raise ValueError(
            f"series_a and series_b must have equal length, got {len(series_a)} "
            f"and {len(series_b)}"
        )
    if len(series_a) < 2:
        raise ValueError("series must have at least 2 paired points")


def clean_paired_series(
    series_a: Sequence[Decimal | None], series_b: Sequence[Decimal | None]
) -> tuple[tuple[Decimal, ...], tuple[Decimal, ...]]:
    """`docs/58` §9.6: listwise deletion -- any index where either series
    is `None` is dropped from both series before any coefficient is
    computed. Requires equal length *before* deletion (an unequal-length
    pair is rejected outright, never silently truncated) and at least
    two remaining paired points afterward."""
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


def mean(series: Sequence[Decimal]) -> Decimal:
    if not series:
        raise ValueError("series must not be empty")
    return sum(series, Decimal(0)) / Decimal(len(series))


def _rank(series: Sequence[Decimal]) -> tuple[Decimal, ...]:
    """Average-rank tie handling, 1-indexed -- independently
    reimplemented, mirrors `relationship_discovery._rank`'s identical
    algorithm (ADR-0042 Context)."""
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


def pearson_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> Decimal:
    """`docs/58` §9.1. Raises `ValueError` if either series has zero
    variance -- mirrors `relationship_discovery.pearson_correlation`'s
    identical convention (chosen over a `None`-return convention, since
    this milestone must "reject mathematically invalid requests")."""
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
            "pearson correlation is undefined: at least one series has zero variance"
        )
    return covariance / denominator


def spearman_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> Decimal:
    """`docs/58` §9.2: Pearson-of-ranks, nothing else."""
    _require_paired(series_a, series_b)
    return pearson_correlation(_rank(series_a), _rank(series_b))


def kendall_tau_correlation(
    series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> Decimal:
    """`docs/58` §9.3: Kendall's tau-b via exhaustive `O(n^2)` pairwise
    concordant/discordant/tied counting -- the standard tie-adjusted
    variant (tau-a is undefined in the presence of ties without this
    adjustment). Raises `ValueError` if every value is tied on either
    axis (the tie-adjusted denominator is then zero)."""
    _require_paired(series_a, series_b)
    n = len(series_a)
    concordant = 0
    discordant = 0
    ties_x = 0
    ties_y = 0
    for i in range(n):
        for j in range(i + 1, n):
            delta_a = series_a[i] - series_a[j]
            delta_b = series_b[i] - series_b[j]
            if delta_a == 0:
                ties_x += 1
            if delta_b == 0:
                ties_y += 1
            if delta_a == 0 or delta_b == 0:
                continue
            if (delta_a > 0) == (delta_b > 0):
                concordant += 1
            else:
                discordant += 1
    total_pairs = Decimal(n * (n - 1)) / Decimal(2)
    denominator = (
        (total_pairs - Decimal(ties_x)) * (total_pairs - Decimal(ties_y))
    ).sqrt()
    if denominator == 0:
        raise ValueError(
            "kendall tau is undefined: at least one series is constant or fully tied"
        )
    return (Decimal(concordant) - Decimal(discordant)) / denominator


_CoefficientFn = Callable[[Sequence[Decimal], Sequence[Decimal]], Decimal]
_METHOD_FUNCTIONS: dict[str, _CoefficientFn] = {
    "pearson": pearson_correlation,
    "spearman": spearman_correlation,
    "kendall_tau": kendall_tau_correlation,
}


def compute_correlation(
    method: CorrelationMethod, series_a: Sequence[Decimal], series_b: Sequence[Decimal]
) -> Decimal:
    if not is_valid_correlation_method(method):
        raise ValueError(
            f"method must be one of {sorted(ALL_CORRELATION_METHODS)}, got {method!r}"
        )
    return _METHOD_FUNCTIONS[method](series_a, series_b)


def permutation_p_value(
    method: CorrelationMethod,
    series_a: Sequence[Decimal],
    series_b: Sequence[Decimal],
    *,
    observed_coefficient: Decimal,
    params: CorrelationParameters | None = None,
) -> Decimal:
    """`docs/58` §9.4: extends `discovery.validation
    .run_permutation_test`'s pattern -- shuffle `series_b` against
    `series_a` under the null hypothesis of no association,
    recompute the same coefficient on each shuffle, and report the
    fraction of shuffles whose |coefficient| meets or exceeds the
    observed value."""
    params = params or CorrelationParameters()
    rng = SeededRng(seed=params.seed)
    coefficient_fn = _METHOD_FUNCTIONS[method]
    extreme_count = 0
    for _ in range(params.permutation_trials):
        shuffled_b = rng.shuffled(series_b)
        trial_coefficient = coefficient_fn(series_a, shuffled_b)
        if abs(trial_coefficient) >= abs(observed_coefficient):
            extreme_count += 1
    return Decimal(extreme_count) / Decimal(params.permutation_trials)


def bootstrap_confidence_interval(
    method: CorrelationMethod,
    series_a: Sequence[Decimal],
    series_b: Sequence[Decimal],
    *,
    params: CorrelationParameters | None = None,
) -> ConfidenceInterval:
    """`docs/58` §9.5: extends `research.robustness
    .bootstrap_confidence_interval`'s pattern -- resample paired
    observations with replacement, recompute the coefficient on each
    resample, sort, and read the alpha/2 and 1-alpha/2 percentile-
    indexed bounds. A resample that happens to be degenerate (e.g. every
    picked index identical) is skipped rather than raising -- unlike
    permutation shuffling, resampling *can* legitimately produce a
    constant series even from non-degenerate original data."""
    params = params or CorrelationParameters()
    rng = SeededRng(seed=params.seed)
    coefficient_fn = _METHOD_FUNCTIONS[method]
    n = len(series_a)
    resampled: list[Decimal] = []
    for _ in range(params.bootstrap_resamples):
        indices = rng.choices_with_replacement(range(n), n)
        resample_a = [series_a[i] for i in indices]
        resample_b = [series_b[i] for i in indices]
        try:
            resampled.append(coefficient_fn(resample_a, resample_b))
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
    alpha = (Decimal(1) - params.confidence_level) / Decimal(2)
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
        confidence_level=params.confidence_level,
    )
