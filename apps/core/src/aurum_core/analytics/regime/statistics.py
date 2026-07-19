"""Deterministic, `Decimal`-only regime-detection statistics (`docs/61`
§9, ADR-0045). No floats, no AI/ML, no seeded randomness anywhere in
this module -- every classification is a closed-form comparison of a
computed statistic against a fixed threshold, so unlike `analytics
.correlation`/`.cointegration`/`.lead_lag`, no permutation test or
bootstrap resampling is needed here at all (ADR-0045 Context). `mean`,
`stdev`, and `compute_returns` are each independently reimplemented --
no import from any sibling `analytics.*` subpackage, continuing the
platform's "no shared statistics helper" convention across a fourth
sibling.

`market_state_classification` and `regime_transition_detection` share
one composite decision tree -- disclosed here, not a sixth invented
algorithm (ADR-0045 Context).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from itertools import pairwise
from typing import Literal, get_args

RegimeMethod = Literal[
    "volatility_regime_detection",
    "trend_regime_detection",
    "momentum_regime_detection",
    "market_state_classification",
    "regime_transition_detection",
]
ALL_REGIME_METHODS: frozenset[str] = frozenset(get_args(RegimeMethod))

RegimeClassification = Literal[
    "trending",
    "range_bound",
    "high_volatility",
    "low_volatility",
    "momentum_expansion",
    "momentum_contraction",
]
ALL_REGIME_CLASSIFICATIONS: frozenset[str] = frozenset(get_args(RegimeClassification))


def is_valid_regime_method(value: str) -> bool:
    return value in ALL_REGIME_METHODS


def is_valid_regime_classification(value: str) -> bool:
    return value in ALL_REGIME_CLASSIFICATIONS


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `analytics.lead_lag
    .LeadLagParameters`'s identical precedent (ADR-0045 Decision)."""

    volatility_threshold: Decimal = Decimal("0.02")
    trend_threshold: Decimal = Decimal("0.1")
    min_observations: int = 10

    def __post_init__(self) -> None:
        if self.volatility_threshold <= 0:
            raise ValueError("volatility_threshold must be a positive Decimal")
        if self.trend_threshold <= 0:
            raise ValueError("trend_threshold must be a positive Decimal")
        if self.min_observations < 3:
            raise ValueError("min_observations must be at least 3")


@dataclass(frozen=True, slots=True, kw_only=True)
class ClassificationResult:
    regime_classification: RegimeClassification
    confidence: Decimal


def mean(series: Sequence[Decimal]) -> Decimal:
    if not series:
        raise ValueError("series must not be empty")
    return sum(series, Decimal(0)) / Decimal(len(series))


def stdev(series: Sequence[Decimal]) -> Decimal:
    """Sample standard deviation (`ddof=1`) -- requires at least 2
    points."""
    if len(series) < 2:
        raise ValueError("stdev requires at least 2 points")
    series_mean = mean(series)
    variance = sum(((value - series_mean) ** 2 for value in series), Decimal(0)) / (
        Decimal(len(series)) - Decimal(1)
    )
    return variance.sqrt()


def is_constant_series(series: Sequence[Decimal]) -> bool:
    if not series:
        raise ValueError("series must not be empty")
    first = series[0]
    return all(value == first for value in series)


def clean_series(series: Sequence[Decimal | None]) -> tuple[Decimal, ...]:
    """`docs/61` §9.8: listwise deletion -- any index where the series
    is `None` is dropped before any statistic is computed. Requires at
    least 3 remaining observations (the unconditional hard mathematical
    floor -- `RegimeParameters.min_observations`'s own, typically
    stricter, caller-configurable floor is enforced separately by the
    runner)."""
    cleaned = tuple(value for value in series if value is not None)
    if len(cleaned) < 3:
        raise ValueError(
            f"fewer than three observations remain after removing missing "
            f"values, got {len(cleaned)}"
        )
    return cleaned


def compute_returns(series: Sequence[Decimal]) -> tuple[Decimal, ...]:
    """`docs/61` §9.1: simple returns `(p_t - p_{t-1}) / p_{t-1}` -- a
    disclosed simplification over logarithmic returns (ADR-0045
    Context). Raises `ValueError` if any earlier value is zero (a
    division-by-zero guard)."""
    if len(series) < 2:
        raise ValueError("compute_returns requires at least 2 points")
    returns: list[Decimal] = []
    for previous, current in pairwise(series):
        if previous == 0:
            raise ValueError("cannot compute returns: series contains a zero value")
        returns.append((current - previous) / previous)
    return tuple(returns)


def _distance_confidence(statistic: Decimal, threshold: Decimal) -> Decimal:
    """`min(1, |statistic - threshold| / threshold)` -- the shared
    distance-from-threshold confidence formula every two-way method
    uses (`docs/61` §9.2/§9.3)."""
    if threshold == 0:
        return Decimal(0)
    distance = abs(statistic - threshold) / threshold
    return min(Decimal(1), distance)


def compute_volatility_statistic(series: Sequence[Decimal]) -> Decimal:
    return stdev(compute_returns(series))


def classify_volatility_regime(
    series: Sequence[Decimal], *, params: RegimeParameters
) -> ClassificationResult:
    """`docs/61` §9.2."""
    volatility = compute_volatility_statistic(series)
    classification: RegimeClassification = (
        "high_volatility"
        if volatility > params.volatility_threshold
        else "low_volatility"
    )
    confidence = _distance_confidence(volatility, params.volatility_threshold)
    return ClassificationResult(
        regime_classification=classification, confidence=confidence
    )


def compute_trend_statistic(series: Sequence[Decimal]) -> Decimal:
    """`docs/61` §9.3: a normalized OLS slope of `series` against its
    own time index `[0, 1, ..., n-1]`, scaled by `n / mean(series)` into
    a scale-free "total % move over the window" measure. Raises
    `ValueError` if `mean(series) == 0` (a degenerate price series)."""
    n = len(series)
    if n < 2:
        raise ValueError("compute_trend_statistic requires at least 2 points")
    index = [Decimal(i) for i in range(n)]
    mean_index = mean(index)
    mean_series = mean(series)
    if mean_series == 0:
        raise ValueError("trend regime detection is undefined: mean price is zero")
    numerator = sum(
        (
            (i - mean_index) * (v - mean_series)
            for i, v in zip(index, series, strict=True)
        ),
        Decimal(0),
    )
    denominator = sum(((i - mean_index) ** 2 for i in index), Decimal(0))
    if denominator == 0:
        raise ValueError(
            "trend regime detection is undefined: time index has zero variance"
        )
    slope = numerator / denominator
    return (slope * Decimal(n)) / mean_series


def classify_trend_regime(
    series: Sequence[Decimal], *, params: RegimeParameters
) -> ClassificationResult:
    """`docs/61` §9.3."""
    normalized_slope = compute_trend_statistic(series)
    magnitude = abs(normalized_slope)
    classification: RegimeClassification = (
        "trending" if magnitude > params.trend_threshold else "range_bound"
    )
    confidence = _distance_confidence(magnitude, params.trend_threshold)
    return ClassificationResult(
        regime_classification=classification, confidence=confidence
    )


def compute_momentum_statistic(series: Sequence[Decimal]) -> Decimal:
    """`docs/61` §9.4: the ratio of the second half-window's mean
    absolute return to the first half-window's. Raises `ValueError` if
    the first half's mean absolute return is zero."""
    returns = compute_returns(series)
    half = len(returns) // 2
    if half < 1 or (len(returns) - half) < 1:
        raise ValueError(
            "momentum regime detection requires at least one return in each "
            "half-window"
        )
    first_half = returns[:half]
    second_half = returns[half:]
    first_avg_abs = mean([abs(value) for value in first_half])
    second_avg_abs = mean([abs(value) for value in second_half])
    if first_avg_abs == 0:
        raise ValueError(
            "momentum regime detection is undefined: zero average absolute "
            "return in the first half-window"
        )
    return second_avg_abs / first_avg_abs


def classify_momentum_regime(
    series: Sequence[Decimal],
    *,
    params: RegimeParameters,
) -> ClassificationResult:
    """`docs/61` §9.4. A tie at `ratio == 1` resolves to
    `momentum_contraction` -- a deterministic, disclosed convention.
    `params` is unused -- kept for dispatch signature consistency with
    every other classifier in `_CLASSIFIER_FUNCTIONS`."""
    ratio = compute_momentum_statistic(series)
    classification: RegimeClassification = (
        "momentum_expansion" if ratio > Decimal(1) else "momentum_contraction"
    )
    confidence = min(Decimal(1), abs(ratio - Decimal(1)))
    return ClassificationResult(
        regime_classification=classification, confidence=confidence
    )


def classify_market_state(
    series: Sequence[Decimal], *, params: RegimeParameters
) -> ClassificationResult:
    """`docs/61` §9.5: the composite, six-way decision tree. Checked in
    priority order -- trend, then volatility (high, then low), then
    momentum (expansion, then contraction), else `range_bound` as the
    residual default."""
    normalized_slope = compute_trend_statistic(series)
    trend_magnitude = abs(normalized_slope)
    volatility = compute_volatility_statistic(series)
    momentum_ratio = compute_momentum_statistic(series)

    low_volatility_threshold = params.volatility_threshold / Decimal(2)

    if trend_magnitude > params.trend_threshold:
        return ClassificationResult(
            regime_classification="trending",
            confidence=_distance_confidence(trend_magnitude, params.trend_threshold),
        )
    if volatility > params.volatility_threshold:
        return ClassificationResult(
            regime_classification="high_volatility",
            confidence=_distance_confidence(volatility, params.volatility_threshold),
        )
    if volatility < low_volatility_threshold:
        return ClassificationResult(
            regime_classification="low_volatility",
            confidence=_distance_confidence(volatility, low_volatility_threshold),
        )
    if momentum_ratio > Decimal("1.1"):
        return ClassificationResult(
            regime_classification="momentum_expansion",
            confidence=min(Decimal(1), abs(momentum_ratio - Decimal(1))),
        )
    if momentum_ratio < Decimal("0.9"):
        return ClassificationResult(
            regime_classification="momentum_contraction",
            confidence=min(Decimal(1), abs(momentum_ratio - Decimal(1))),
        )

    trend_distance = trend_magnitude / params.trend_threshold
    volatility_distance = volatility / params.volatility_threshold
    momentum_distance = abs(momentum_ratio - Decimal(1))
    residual_confidence = Decimal(1) - max(
        trend_distance, volatility_distance, momentum_distance
    )
    return ClassificationResult(
        regime_classification="range_bound",
        confidence=max(Decimal(0), min(Decimal(1), residual_confidence)),
    )


def classify_regime_transition(
    series: Sequence[Decimal], *, params: RegimeParameters
) -> ClassificationResult:
    """`docs/61` §9.6: a disclosed alias of `classify_market_state`'s
    own composite decision tree (ADR-0045 Context) -- chosen because
    assessing whether a transition occurred is most meaningful against
    the broadest, six-label classifier."""
    return classify_market_state(series, params=params)


_CLASSIFIER_FUNCTIONS = {
    "volatility_regime_detection": classify_volatility_regime,
    "trend_regime_detection": classify_trend_regime,
    "momentum_regime_detection": classify_momentum_regime,
    "market_state_classification": classify_market_state,
    "regime_transition_detection": classify_regime_transition,
}


def classify(
    regime_method: RegimeMethod, series: Sequence[Decimal], *, params: RegimeParameters
) -> ClassificationResult:
    if not is_valid_regime_method(regime_method):
        raise ValueError(
            f"regime_method must be one of {sorted(ALL_REGIME_METHODS)}, got "
            f"{regime_method!r}"
        )
    return _CLASSIFIER_FUNCTIONS[regime_method](series, params=params)
