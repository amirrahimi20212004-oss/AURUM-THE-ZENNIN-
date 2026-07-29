"""The Hypothesis Generator (`docs/74` §7, ADR-0058).

**A generated hypothesis is a proposal, never an accepted claim.**
Milestone 56 states it directly -- the engine "must never automatically
promote hypotheses" -- and this module enforces it structurally: it does
not import `hypothesis_engine` (Milestone 28, which owns registration
and the accept/reject lifecycle) or anything else that could persist a
hypothesis, and a regression test proves no such import exists.

The reasoning, recorded once here and again in ADR-0058: a generated
hypothesis has, by construction, never been tested. It is a restatement
of a co-occurrence someone already recorded, phrased so that it *could*
be tested. Promoting one automatically would let a pattern that survived
no scrutiny at all enter the research record with the same standing as a
validated finding -- and the volume matters, because this engine can
propose far more hypotheses than a human could review. The queue exists
precisely so a person decides what gets examined.

Every field the milestone's own Hypothesis Generator section names is
present, and `generation_reason` is mandatory rather than optional: a
hypothesis that cannot say why it was generated is not auditable.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.hypothesis_generation.identifiers import derive_hypothesis_id
from aurum_core.hypothesis_generation.observations import (
    MarketObservation,
    sources_referenced,
)
from aurum_core.hypothesis_generation.relationships import CandidateRelationship

ExpectedDirection = Literal["long", "short", "neutral", "undetermined"]
ALL_EXPECTED_DIRECTIONS: frozenset[str] = frozenset(get_args(ExpectedDirection))

HoldingPeriod = Literal["intraday", "swing", "position", "undetermined"]
ALL_HOLDING_PERIODS: frozenset[str] = frozenset(get_args(HoldingPeriod))

_DIRECTION_BY_FORM: dict[str, ExpectedDirection] = {
    # A divergence proposes a relative trade: long the strengthening
    # leg, short the weakening one.
    "divergence_conditional": "long",
    # Co-movement proposes no direction of its own -- two things moving
    # together says nothing about which way.
    "co_movement_conditional": "neutral",
    "regime_conditional": "undetermined",
    "sequence_conditional": "undetermined",
}

_HOLDING_PERIOD_BY_FORM: dict[str, HoldingPeriod] = {
    "divergence_conditional": "swing",
    "co_movement_conditional": "swing",
    "regime_conditional": "position",
    "sequence_conditional": "intraday",
}

_CONFIDENCE_SUPPORT_CAP = Decimal("10")
"""Support counts above this add no further confidence. Without a cap,
a subject observed a hundred times would dominate the ranking on volume
alone, which measures how much data a caller supplied rather than how
good the idea is."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class CandidateHypothesis:
    """`docs/74` §7. Every field the milestone names. `order=True` sorts
    by `(title, expected_direction)` -- ranking is a separate concern
    (`ranking.py`), and this ordering exists only so an unranked list is
    still stable."""

    title: str
    expected_direction: ExpectedDirection
    hypothesis_id: str
    description: str
    supporting_observations: tuple[str, ...]
    originating_features: tuple[str, ...]
    affected_assets: tuple[str, ...]
    expected_holding_period: HoldingPeriod
    confidence: Decimal
    generation_reason: str
    source_relationship_id: str
    data_sources: tuple[str, ...]
    assumptions: tuple[str, ...]
    invalidation_conditions: tuple[str, ...]


def compute_confidence(*, support_count: int, domain_count: int) -> Decimal:
    """`docs/74` §7. A transparent, bounded confidence.

    Deliberately simple and fully stated: support (capped) contributes
    two thirds, breadth across domains contributes one third. It is
    **not** a probability and makes no claim to be calibrated -- it is a
    reproducible ordering aid, and `ranking.py` prints every component
    that fed it. An opaque learned score would rank more sharply and
    would violate the milestone's "every score must be explainable".
    """
    capped = min(Decimal(support_count), _CONFIDENCE_SUPPORT_CAP)
    support_component = (capped / _CONFIDENCE_SUPPORT_CAP) * Decimal(2)
    breadth_component = min(Decimal(domain_count), Decimal(3)) / Decimal(3)
    return (support_component + breadth_component) / Decimal(3)


def _assumptions(relationship: CandidateRelationship) -> tuple[str, ...]:
    """`docs/74` §7. What must hold for the hypothesis to be worth
    testing -- stated so a reviewer can reject it on an assumption
    rather than having to reconstruct one."""
    return (
        "The supplied observations are representative of the period studied.",
        f"The {relationship.condition} that produced this relationship persists.",
        "Co-occurrence in the observation window is not assumed to be causal.",
        "No survivorship or selection bias was introduced when the "
        "observations were selected by the caller.",
    )


def _invalidation_conditions(
    relationship: CandidateRelationship,
) -> tuple[str, ...]:
    """`docs/74` §7. What would invalidate it."""
    return (
        f"{relationship.antecedent} no longer co-occurs with "
        f"{relationship.consequent}.",
        "The supporting observation count falls below the pattern "
        "support threshold.",
        f"The {relationship.condition} ceases to hold.",
        "A validation study over an out-of-sample window fails to "
        "reproduce the relationship.",
    )


def generate_hypothesis(
    relationship: CandidateRelationship,
    *,
    observations: tuple[MarketObservation, ...],
) -> CandidateHypothesis:
    """`docs/74` §7. One hypothesis from one candidate relationship."""
    referenced = tuple(o for o in observations if o.subject in relationship.subjects)
    assets = tuple(sorted({o.asset for o in referenced if o.asset is not None}))
    features = tuple(sorted({o.subject for o in referenced if o.domain == "feature"}))
    title = (
        f"{relationship.antecedent} versus {relationship.consequent} "
        f"({relationship.condition})"
    )
    direction = _DIRECTION_BY_FORM[relationship.form]
    return CandidateHypothesis(
        title=title,
        expected_direction=direction,
        hypothesis_id=derive_hypothesis_id(
            title=title, expected_direction=direction, assets=assets
        ),
        description=relationship.statement,
        supporting_observations=tuple(
            sorted(
                f"{o.domain}:{o.subject}@{o.observed_at.isoformat()}"
                for o in referenced
            )
        ),
        originating_features=features,
        affected_assets=assets,
        expected_holding_period=_HOLDING_PERIOD_BY_FORM[relationship.form],
        confidence=compute_confidence(
            support_count=relationship.support_count,
            domain_count=len(relationship.domains),
        ),
        generation_reason=(
            f"Generated from a {relationship.form} relationship supported by "
            f"{relationship.support_count} observation(s) across "
            f"{len(relationship.domains)} domain(s)."
        ),
        source_relationship_id=relationship.relationship_id,
        data_sources=sources_referenced(referenced),
        assumptions=_assumptions(relationship),
        invalidation_conditions=_invalidation_conditions(relationship),
    )


def generate_hypotheses(
    relationships: tuple[CandidateRelationship, ...],
    *,
    observations: tuple[MarketObservation, ...],
) -> tuple[CandidateHypothesis, ...]:
    """`docs/74` §7. One hypothesis per relationship, sorted.

    Nothing is filtered out here: a weak hypothesis is ranked low
    (`ranking.py`) and may be merged (`duplicates.py`), but it is never
    silently dropped -- the milestone requires that hypotheses are never
    silently discarded.
    """
    return tuple(
        sorted(generate_hypothesis(r, observations=observations) for r in relationships)
    )
