"""Explainability (`docs/76` §12, ADR-0060) -- the milestone's own
worked example, structured:

    Observed:
    Repeated VWAP reclaim after positive gamma.
    Frequency:
    143 occurrences.
    Confidence:
    High.
    Reason:
    Observed across multiple independent sessions.

**Reused from `hypothesis_generation.scoring`, not reimplemented** --
`explain_breakdown` renders `ranking.py`'s own score breakdown, exactly
as `validation_intelligence.explanation` already reused it for a
different worked example. Nothing here recomputes anything: every value
quoted is copied from `ranking.py`'s already-produced
`RankedOpportunity`.

**`Confidence` here is a three-way label distinct from `ranking.py`'s
four-way `PriorityLevel`** -- the milestone names both "Research
Ranking... Low/Medium/High/Critical" and a separate "Confidence: High"
in its own worked example, so this module carries its own bucketing
function rather than reusing `priority_from_score`, the same way
`validation_intelligence.explanation.ConfidenceLabel` stays a distinct,
three-way vocabulary from that milestone's own ranking output.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.hypothesis_generation.scoring import ScoreBreakdown
from aurum_core.research_intelligence.ranking import RankedOpportunity

ConfidenceLabel = Literal["low", "medium", "high"]
ALL_CONFIDENCE_LABELS: frozenset[str] = frozenset(get_args(ConfidenceLabel))

_HIGH_CONFIDENCE_FLOOR = Decimal("0.7")
_MEDIUM_CONFIDENCE_FLOOR = Decimal("0.4")


def confidence_label(confidence: Decimal) -> ConfidenceLabel:
    """`docs/76` §12. The fixed, named mapping from an already-computed
    confidence to a label -- never a fourth label, never an overlapping
    range."""
    if confidence >= _HIGH_CONFIDENCE_FLOOR:
        return "high"
    if confidence >= _MEDIUM_CONFIDENCE_FLOOR:
        return "medium"
    return "low"


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchExplanation:
    """`docs/76` §12. The milestone's own worked example, structured."""

    observed: str
    frequency: str
    confidence: ConfidenceLabel
    reason: str
    score_breakdown: ScoreBreakdown


def _reason(ranked: RankedOpportunity) -> str:
    """`docs/76` §12. The single highest-weighted component's own
    explanation -- the one dimension that most drove this opportunity's
    score, mirroring the worked example's own single-sentence reason
    rather than restating the whole breakdown."""
    dominant = max(ranked.breakdown.components, key=lambda c: c.value * c.weight)
    return dominant.explanation


def explain_opportunity(ranked: RankedOpportunity) -> ResearchExplanation:
    """`docs/76` §12."""
    opportunity = ranked.opportunity
    return ResearchExplanation(
        observed=opportunity.description,
        frequency=f"{opportunity.evidence_count} occurrence(s).",
        confidence=confidence_label(opportunity.confidence),
        reason=_reason(ranked),
        score_breakdown=ranked.breakdown,
    )


def render_explanation_lines(explanation: ResearchExplanation) -> tuple[str, ...]:
    """`docs/76` §12. Exactly the milestone's own four-section worked
    example, rendering-neutral (plain strings, no markup) -- a caller
    building Markdown/JSON/plain text wraps these, mirroring `operator
    .daily_briefing`'s renderer-neutral document IR precedent applied
    to one explanation instead of a whole document."""
    return (
        "Observed:",
        explanation.observed,
        "Frequency:",
        explanation.frequency,
        "Confidence:",
        explanation.confidence.capitalize() + ".",
        "Reason:",
        explanation.reason,
    )
