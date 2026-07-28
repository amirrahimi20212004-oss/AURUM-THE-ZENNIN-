"""The Explainability layer (`docs/73` §11, ADR-0057).

Milestone 55's own worked example fixes the shape of every output:

    Edge Status: Weakening
    Evidence:
      - Win rate declined
      - ...
    Recommendation: Watch
    Confidence: 0.87

`EdgeExplanation` is that example as a structured type -- state,
evidence lines, recommendation, confidence -- so the reasoning is
machine-readable rather than a rendered string. Rendering is
deliberately *not* done here: this module must never perform
presentation (the milestone's Architecture section), and
`operator.daily_briefing` already owns that role for the platform.

Every evidence line terminates in a number or a named condition that
appears elsewhere in the same result, so "no opaque scoring" holds
literally: there is no value in an explanation that cannot be traced to
a field of the measurement, attribution, or decay report it was built
from.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.edge_intelligence.attribution import EdgeAttribution
from aurum_core.edge_intelligence.decay import DecayReport
from aurum_core.edge_intelligence.health import EdgeHealthAssessment
from aurum_core.edge_intelligence.measurement import EdgeMeasurement
from aurum_core.edge_intelligence.recommendations import LifecycleRecommendation

_MAX_ATTRIBUTION_LINES = 5
"""An explanation lists at most this many strengthening and weakening
conditions each. A full attribution can run to dozens of partitions;
an explanation that long is not an explanation. The complete set stays
available on `EdgeAttribution` itself -- nothing is lost, only
summarised, and the line says how many were omitted."""


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeExplanation:
    """`docs/73` §11. The milestone's own worked example, structured."""

    edge_id: str
    status: str
    health_state: str
    evidence: tuple[str, ...]
    recommendation: str
    confidence: Decimal
    deciding_rules: tuple[str, ...]


def _attribution_lines(attribution: EdgeAttribution) -> tuple[str, ...]:
    lines: list[str] = []
    for label, conditions in (
        ("Strengthened by", attribution.strengthening_conditions),
        ("Weakened by", attribution.weakening_conditions),
    ):
        if not conditions:
            continue
        shown = conditions[:_MAX_ATTRIBUTION_LINES]
        omitted = len(conditions) - len(shown)
        suffix = f" (and {omitted} more)" if omitted else ""
        lines.append(f"{label}: {', '.join(shown)}{suffix}.")
    return tuple(lines)


def _measurement_lines(measurement: EdgeMeasurement) -> tuple[str, ...]:
    return (
        f"Expectancy {measurement.expectancy} over "
        f"{measurement.resolved_count} resolved observation(s).",
        f"Win rate {measurement.win_rate}.",
        f"Profit factor {measurement.profit_factor}.",
        f"Volatility {measurement.volatility}; stability {measurement.stability}.",
        f"Confidence score {measurement.confidence}.",
    )


def explain_edge(
    *,
    status: str,
    measurement: EdgeMeasurement,
    attribution: EdgeAttribution,
    decay: DecayReport,
    assessment: EdgeHealthAssessment,
    recommendation: LifecycleRecommendation,
) -> EdgeExplanation:
    """`docs/73` §11. Assembles the structured reasoning from the five
    already-computed results -- it recomputes nothing, so an explanation
    can never disagree with the analysis it explains."""
    detected = tuple(s.evidence for s in decay.signals if s.detected)
    return EdgeExplanation(
        edge_id=measurement.edge_id,
        status=status,
        health_state=assessment.state,
        evidence=(
            *_measurement_lines(measurement),
            *_attribution_lines(attribution),
            *detected,
        ),
        recommendation=recommendation.action,
        confidence=assessment.confidence,
        deciding_rules=(assessment.deciding_rule, recommendation.deciding_rule),
    )
