"""The Edge Health Engine (`docs/73` §7, ADR-0057) -- the four states
Milestone 55 names, each with explicit supporting evidence.

The state is chosen by an **ordered rule cascade over named boolean
conditions**, never a weighted score. Two properties follow, and both
are required by the milestone: the first matching rule is the whole
explanation, so "why did it say Broken?" always has a one-line answer;
and identical inputs always yield an identical state, because there is
no arithmetic in the decision at all.

This mirrors the discipline `operator.daily_planning.priority`
established (ADR-0055) -- ordinal rules over weighted sums -- applied
here to a four-state classification rather than a ranking.

The `confidence` reported alongside a state is **not** a probability and
is not fitted. It is the fraction of the checked conditions that agree
with the state chosen, which is exactly what the milestone's own worked
example shows: a state, its evidence, and how much of the evidence
pointed that way.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.edge_intelligence.decay import DecayReport
from aurum_core.edge_intelligence.identifiers import derive_assessment_id
from aurum_core.edge_intelligence.measurement import EdgeMeasurement

EdgeHealthState = Literal["improving", "stable", "weakening", "broken"]
ALL_EDGE_HEALTH_STATES: frozenset[str] = frozenset(get_args(EdgeHealthState))

_BROKEN_DECAY_SIGNALS = 3
"""Three or more of the five decay signals firing at once is treated as
broken rather than weakening. Named here, not buried in a threshold
table, because it is the single most consequential constant in this
module."""

_STABILITY_FLOOR = Decimal("0.5")
_NEGATIVE_EXPECTANCY = Decimal("0")


@dataclass(frozen=True, slots=True, kw_only=True)
class HealthCondition:
    """One named, checked condition and the value behind it."""

    name: str
    holds: bool
    evidence: str


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeHealthAssessment:
    """`docs/73` §7. A state, the conditions checked to reach it, the
    rule that fired, and the agreement fraction."""

    assessment_id: str
    edge_id: str
    measurement_id: str
    state: EdgeHealthState
    conditions: tuple[HealthCondition, ...]
    supporting_evidence: tuple[str, ...]
    deciding_rule: str
    confidence: Decimal


def _conditions(
    measurement: EdgeMeasurement, decay: DecayReport
) -> tuple[HealthCondition, ...]:
    """The six conditions every assessment checks, in fixed order."""
    expectancy = measurement.expectancy
    stability = measurement.stability

    negative_expectancy = expectancy is not None and expectancy < _NEGATIVE_EXPECTANCY
    unstable = stability is not None and stability < _STABILITY_FLOOR
    deteriorating = any(
        s.detected and s.kind == "rolling_performance_deterioration"
        for s in decay.signals
    )
    confidence_degraded = any(
        s.detected and s.kind == "confidence_degradation" for s in decay.signals
    )
    regime_shifted = any(s.detected and s.kind == "regime_shift" for s in decay.signals)
    insufficient_sample = any(
        s.detected and s.kind == "significance_loss" for s in decay.signals
    )
    many_signals = decay.detected_count >= _BROKEN_DECAY_SIGNALS

    return (
        HealthCondition(
            name="negative_expectancy",
            holds=negative_expectancy,
            evidence=f"Expectancy {expectancy}.",
        ),
        HealthCondition(
            name="unstable",
            holds=unstable,
            evidence=f"Stability {stability} versus floor {_STABILITY_FLOOR}.",
        ),
        HealthCondition(
            name="rolling_deterioration",
            holds=deteriorating,
            evidence=next(
                s.evidence
                for s in decay.signals
                if s.kind == "rolling_performance_deterioration"
            ),
        ),
        HealthCondition(
            name="confidence_degraded",
            holds=confidence_degraded,
            evidence=next(
                s.evidence for s in decay.signals if s.kind == "confidence_degradation"
            ),
        ),
        HealthCondition(
            name="regime_shifted",
            holds=regime_shifted,
            evidence=next(
                s.evidence for s in decay.signals if s.kind == "regime_shift"
            ),
        ),
        HealthCondition(
            name="insufficient_sample",
            holds=insufficient_sample,
            evidence=next(
                s.evidence for s in decay.signals if s.kind == "significance_loss"
            ),
        ),
        HealthCondition(
            name="multiple_decay_signals",
            holds=many_signals,
            evidence=(
                f"{decay.detected_count} of {len(decay.signals)} decay signals "
                f"detected versus the {_BROKEN_DECAY_SIGNALS} that indicate a "
                f"broken edge."
            ),
        ),
    )


def _classify(
    conditions: tuple[HealthCondition, ...],
) -> tuple[EdgeHealthState, str]:
    """The ordered cascade. The first rule that matches decides, and its
    name *is* the explanation (module docstring)."""
    holding = {c.name for c in conditions if c.holds}

    if "negative_expectancy" in holding:
        return "broken", "negative_expectancy: the edge loses money over the window"
    if "multiple_decay_signals" in holding:
        return (
            "broken",
            f"multiple_decay_signals: at least {_BROKEN_DECAY_SIGNALS} decay "
            f"signals fired together",
        )
    if "rolling_deterioration" in holding or "confidence_degraded" in holding:
        return (
            "weakening",
            "rolling_deterioration or confidence_degraded: performance or "
            "confidence is falling but the edge is still positive",
        )
    if "unstable" in holding or "regime_shifted" in holding:
        return (
            "weakening",
            "unstable or regime_shifted: the edge's direction or context is "
            "no longer steady",
        )
    if "insufficient_sample" in holding:
        return (
            "stable",
            "insufficient_sample: no adverse condition, but the sample is too "
            "thin to claim improvement",
        )
    if not holding:
        return (
            "improving",
            "no_adverse_condition: every checked condition is clear",
        )
    return "stable", "residual: adverse conditions present but none decisive"


def _confidence(
    conditions: tuple[HealthCondition, ...], state: EdgeHealthState
) -> Decimal:
    """The fraction of checked conditions agreeing with `state` -- not a
    probability (module docstring). For an adverse state, agreement means
    the condition holds; for `improving`/`stable`, it means the condition
    is clear."""
    adverse = state in ("broken", "weakening")
    agreeing = sum(1 for c in conditions if c.holds == adverse)
    return Decimal(agreeing) / Decimal(len(conditions))


def assess_edge_health(
    *, measurement: EdgeMeasurement, decay: DecayReport
) -> EdgeHealthAssessment:
    """`docs/73` §7. Raises nothing -- a thin sample yields `improving`
    or `stable` with low-agreement confidence and evidence saying so,
    never an exception, because "not enough data" is a legitimate health
    finding rather than an error."""
    conditions = _conditions(measurement, decay)
    state, deciding_rule = _classify(conditions)
    return EdgeHealthAssessment(
        assessment_id=derive_assessment_id(
            edge_id=measurement.edge_id, measurement_id=measurement.measurement_id
        ),
        edge_id=measurement.edge_id,
        measurement_id=measurement.measurement_id,
        state=state,
        conditions=conditions,
        supporting_evidence=tuple(c.evidence for c in conditions if c.holds)
        or tuple(c.evidence for c in conditions),
        deciding_rule=deciding_rule,
        confidence=_confidence(conditions, state),
    )
