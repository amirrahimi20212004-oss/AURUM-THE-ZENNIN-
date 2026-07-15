"""Automatic feature-quality assessment (Milestone 21 task brief
"Feature Quality"): every `FeatureResult` carries a `FeatureQuality`
computed the same way, by this one module, for every feature — never a
per-feature bespoke scoring function that could silently drift from
another's.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from aurum_core.feature_mining.feature import FeatureStatus, MarketBar
from aurum_core.feature_mining.statistics import rolling_mean, rolling_variance

QualityState = Literal["GOOD", "DEGRADED", "POOR", "UNAVAILABLE"]

ALL_QUALITY_STATES: frozenset[str] = frozenset(
    {"GOOD", "DEGRADED", "POOR", "UNAVAILABLE"}
)


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureQuality:
    availability: Decimal
    stability: Decimal | None
    coverage: Decimal
    missing_percentage: Decimal
    warmup_percentage: Decimal
    drift: Decimal | None
    variance: Decimal | None
    reproducibility: bool
    quality_state: QualityState


def _availability(
    bars: tuple[MarketBar, ...], *, required_inputs: tuple[str, ...]
) -> Decimal:
    """Fraction of `bars` carrying every declared required per-bar input
    (`volume`/`spread`; `open`/`high`/`low`/`close` are mandatory fields
    and therefore always present). `1` when no optional input is
    required at all."""
    optional_inputs = [i for i in required_inputs if i in ("volume", "spread")]
    if not optional_inputs or not bars:
        return Decimal(1)
    satisfied = sum(
        1
        for bar in bars
        if all(getattr(bar, name) is not None for name in optional_inputs)
    )
    return Decimal(satisfied) / Decimal(len(bars))


def _stability(values: list[Decimal]) -> Decimal | None:
    """This module's own definition (the same disclosed, chronological-
    halves convention `discovery.metrics.compute_stability_score`/
    `discovery.feature_importance.compute_feature_stability` already
    use, independently reimplemented here): `max(0, 1 -
    abs(mean_first_half - mean_second_half))`, clamped to `[0, 1]`.
    `None` when either half is empty."""
    n = len(values)
    if n < 2:
        return None
    midpoint = n // 2
    first_mean = rolling_mean(values[:midpoint])
    second_mean = rolling_mean(values[midpoint:])
    if first_mean is None or second_mean is None:
        return None
    return max(Decimal(0), Decimal(1) - abs(first_mean - second_mean))


def _drift(values: list[Decimal]) -> Decimal | None:
    """The raw, unclamped chronological-halves drift magnitude —
    distinct from `_stability` (which reports `1 - drift`, clamped);
    mirrors `discovery.evidence._compute_feature_drift`'s own
    distinction between "stability score" and "drift" independently."""
    n = len(values)
    if n < 2:
        return None
    midpoint = n // 2
    first_mean = rolling_mean(values[:midpoint])
    second_mean = rolling_mean(values[midpoint:])
    if first_mean is None or second_mean is None:
        return None
    return abs(second_mean - first_mean)


def _quality_state(
    *,
    status: FeatureStatus,
    availability: Decimal,
    warmup_percentage: Decimal,
) -> QualityState:
    if status in ("UNAVAILABLE", "CORRUPT", "LOOKAHEAD_VIOLATION"):
        return "UNAVAILABLE"
    if status == "WARMUP":
        return "POOR"
    if availability < Decimal("0.5") or warmup_percentage < Decimal(100):
        return "DEGRADED"
    return "GOOD"


def compute_feature_quality(
    *,
    bars: tuple[MarketBar, ...],
    closes: list[Decimal],
    status: FeatureStatus,
    warmup_length: int,
    required_inputs: tuple[str, ...],
    reproducibility: bool,
) -> FeatureQuality:
    """The one function `engine.py` calls to build every `FeatureResult`'s
    `quality` field — `closes` is whichever underlying value series is
    most relevant to the feature being scored (its own window of closes,
    by default; a feature computing over a different series, e.g.
    volume, passes that series instead)."""
    availability = _availability(bars, required_inputs=required_inputs)
    coverage = min(Decimal(1), Decimal(len(bars)) / Decimal(warmup_length))
    warmup_percentage = min(
        Decimal(100), Decimal(100) * Decimal(len(bars)) / Decimal(warmup_length)
    )
    missing_percentage = (Decimal(1) - availability) * Decimal(100)
    stability = _stability(closes)
    drift = _drift(closes)
    variance = rolling_variance(closes)
    quality_state = _quality_state(
        status=status, availability=availability, warmup_percentage=warmup_percentage
    )
    return FeatureQuality(
        availability=availability,
        stability=stability,
        coverage=coverage,
        missing_percentage=missing_percentage,
        warmup_percentage=warmup_percentage,
        drift=drift,
        variance=variance,
        reproducibility=reproducibility,
        quality_state=quality_state,
    )
