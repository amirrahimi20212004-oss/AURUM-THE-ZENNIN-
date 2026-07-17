"""Deterministic, closed-form priority scoring (`docs/46` §7, HP
register). No machine learning, no AI, no randomness anywhere in this
module. `research_freshness_days`/`supporting_observation_count` are
meant to be derived from the hypothesis's own already-persisted state
(`hypotheses.py`); `evidence_strength`/`relationship_confidence` are
optional, caller-supplied signals -- this module never fetches either
itself (ADR-0030 Decision: "no market-specific assumptions" is
satisfied by this package having no import path to
`relationship_discovery`/`knowledge_graph`/any market-facing module at
all).
"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class PriorityWeights:
    """`docs/46` §7 HP register -- disclosed, reasoned, unvalidated
    research-default round numbers, the same disclosure class
    `research_scheduler`'s PS-xx/`relationship_discovery`'s RD-xx
    already use for their own thresholds."""

    manual_weight: Decimal = Decimal("1")
    """HP-01."""
    evidence_strength_weight: Decimal = Decimal("10")
    """HP-02, multiplier on optional `evidence_strength` (0..1 scale)."""
    relationship_confidence_weight: Decimal = Decimal("10")
    """HP-03, multiplier on optional `relationship_confidence` (0..1 scale)."""
    freshness_weight: Decimal = Decimal("0.1")
    """HP-04, per day since the hypothesis was created."""
    observation_count_weight: Decimal = Decimal("2")
    """HP-05, per supporting evidence reference."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PriorityFactors:
    manual_priority: Decimal
    evidence_strength: Decimal | None = None
    relationship_confidence: Decimal | None = None
    research_freshness_days: Decimal = Decimal("0")
    supporting_observation_count: int = 0


_DEFAULT_WEIGHTS = PriorityWeights()


def compute_effective_priority(
    factors: PriorityFactors, *, weights: PriorityWeights = _DEFAULT_WEIGHTS
) -> Decimal:
    """`docs/46` §7. Unlike `research_scheduler.priorities`'s
    `effective_priority` (always recomputed on demand, never stored),
    the value this computes is recorded as a stored, event-sourced
    `priority_score` by `hypotheses.assign_priority` -- a deliberate
    difference (ADR-0030 Decision)."""
    score = weights.manual_weight * factors.manual_priority
    if factors.evidence_strength is not None:
        score += weights.evidence_strength_weight * factors.evidence_strength
    if factors.relationship_confidence is not None:
        score += (
            weights.relationship_confidence_weight * factors.relationship_confidence
        )
    score += weights.freshness_weight * factors.research_freshness_days
    score += weights.observation_count_weight * Decimal(
        factors.supporting_observation_count
    )
    return score
