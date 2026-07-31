"""Feature Discovery (`docs/76` §11, ADR-0060) -- surfacing already-
computed `feature_mining` features whose quality is good enough to
research over.

**Entirely reused from `feature_mining` (Milestone 21), which already
computes thirty real, deterministic quantitative features and grades
each one's own `FeatureQuality`.** This module's only job is selection:
a feature computed with `GOOD` or `DEGRADED` quality is a usable
research input; `POOR`/`UNAVAILABLE` is not, and is filtered rather than
surfaced with a caveat -- the same "never publish a partially-validated
result" discipline `feature_mining.engine` itself follows for a
partial feature set.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.feature_mining import (
    FeatureCategory,
    FeatureComputationContext,
    FeatureResult,
    QualityState,
    compute_feature,
    get_registry,
)
from aurum_core.research_intelligence.identifiers import derive_feature_signal_id

_ACCEPTABLE_QUALITY_STATES: frozenset[QualityState] = frozenset({"GOOD", "DEGRADED"})
"""[DEFAULT -- CONFIGURABLE]. `discover_feature_signals` accepts its own
`acceptable_quality_states` explicitly; this is only the value callers
get if they do not override it."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class FeatureSignal:
    """One usable computed feature. `order=True` sorts by
    `(feature_id, version, instrument, evaluation_time)`."""

    feature_id: str
    version: str
    instrument: str
    evaluation_time: datetime
    value: Decimal
    quality_state: QualityState
    signal_id: str
    statement: str


def _signal(result: FeatureResult) -> FeatureSignal | None:
    if result.value is None:
        return None
    return FeatureSignal(
        feature_id=result.feature_id,
        version=result.version,
        instrument=result.instrument,
        evaluation_time=result.evaluation_time,
        value=result.value,
        quality_state=result.quality.quality_state,
        signal_id=derive_feature_signal_id(
            feature_id=result.feature_id,
            version=result.version,
            instrument=result.instrument,
            evaluation_time=result.evaluation_time.isoformat(),
        ),
        statement=(
            f"{result.feature_id} was observed at {result.value} on "
            f"{result.instrument}, computed with {result.quality.quality_state} quality."
        ),
    )


def discover_feature_signals(
    context: FeatureComputationContext,
    *,
    category: FeatureCategory | None = None,
    acceptable_quality_states: frozenset[QualityState] = _ACCEPTABLE_QUALITY_STATES,
) -> tuple[FeatureSignal, ...]:
    """`docs/76` §11. Every registered feature (optionally restricted to
    one `category`) computed over `context`, filtered to acceptable
    quality, sorted."""
    signals: list[FeatureSignal] = []
    for feature in get_registry().list_features(category=category):
        result = compute_feature(
            feature_id=feature.metadata.feature_id,
            version=feature.metadata.version,
            context=context,
        )
        if result.quality.quality_state not in acceptable_quality_states:
            continue
        signal = _signal(result)
        if signal is not None:
            signals.append(signal)
    return tuple(sorted(signals))


def feature_signals_for_category(
    signals: tuple[FeatureSignal, ...], *, feature_ids: tuple[str, ...]
) -> tuple[FeatureSignal, ...]:
    """`docs/76` §11. A view over `signals` restricted to
    `feature_ids` -- lets a caller narrow an already-discovered set
    without recomputing anything."""
    wanted = frozenset(feature_ids)
    return tuple(s for s in signals if s.feature_id in wanted)
