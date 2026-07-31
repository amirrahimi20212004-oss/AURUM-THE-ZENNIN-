"""Research Ranking (`docs/76` §5, ADR-0060) -- the seven evidence
dimensions the milestone names, scored transparently over the batch.

Built entirely on `hypothesis_generation.scoring`'s generic "score, but
say what fed it" primitive, exactly the reuse
`validation_intelligence.explanation` already made for the same reason
-- this package needing a second copy of that machinery would be the
"Research Prioritisation... foreseeable future capability" `hypothesis_
generation.scoring`'s own module docstring names, arrived early.

Ranking never filters. A low-scoring opportunity is ranked last, not
removed -- mirroring `hypothesis_generation.ranking`'s identical rule,
for the identical reason: an engine that both discovers evidence and
silently discards some of it could quietly bias what a researcher sees.

Ties are broken by `opportunity_id`, a content address, so two equally-
scored opportunities always order the same way across processes.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.hypothesis_generation.scoring import (
    ScoreBreakdown,
    combine,
    make_component,
)
from aurum_core.research_intelligence.opportunities import (
    PriorityLevel,
    ResearchOpportunity,
    SourceKind,
    priority_from_score,
)

_WEIGHTS: dict[str, Decimal] = {
    "novelty": Decimal("2"),
    "evidence_strength": Decimal("3"),
    "feature_quality": Decimal("1"),
    "historical_frequency": Decimal("2"),
    "market_relevance": Decimal("2"),
    "diversity": Decimal("1"),
    "source_reliability": Decimal("2"),
}
"""The seven dimensions the milestone names, with explicit weights.
Stated here as data, mirroring `hypothesis_generation.ranking._WEIGHTS`'s
identical "readable policy, not buried arithmetic" precedent."""

_HISTORICAL_FREQUENCY_TARGET = 10
"""The `evidence_count` at which that component saturates -- beyond it,
more occurrences reflect how much data the caller supplied rather than
how good the opportunity is (mirrors `hypothesis_generation.ranking
._OBSERVATION_TARGET`'s identical reasoning)."""

_MARKET_RELEVANCE_BY_SOURCE: dict[SourceKind, Decimal] = {
    "relationship": Decimal("1.0"),
    "pattern": Decimal("0.8"),
    "regime": Decimal("0.8"),
    "anomaly": Decimal("0.7"),
    "feature": Decimal("0.6"),
    "external_research": Decimal("0.4"),
}
"""A fixed, disclosed table -- how directly each discovery kind connects
to live market structure. `relationship` scores highest since it
connects two instruments; `external_research` lowest since a concept is
about literature, not an observed market. Never learned."""

_SOURCE_RELIABILITY_BY_SOURCE: dict[SourceKind, Decimal] = {
    "pattern": Decimal("0.9"),
    "relationship": Decimal("0.9"),
    "regime": Decimal("0.9"),
    "anomaly": Decimal("0.9"),
    "feature": Decimal("0.9"),
    "external_research": Decimal("0.5"),
}
"""A fixed, disclosed table -- the five internal engines are
deterministic computations over caller-supplied data; `external_research`
depends on an unverified provider (`providers.py` names zero concrete
implementations this milestone), so it defaults lower."""

_ZERO = Decimal("0")
_ONE = Decimal("1")


def _ratio(numerator: Decimal | int, denominator: Decimal | int) -> Decimal:
    if denominator == 0:
        return _ZERO
    return max(_ZERO, min(_ONE, Decimal(numerator) / Decimal(denominator)))


@dataclass(frozen=True, slots=True, kw_only=True)
class RankedOpportunity:
    """One opportunity with its rank and full score breakdown. The
    breakdown travels with the rank, mirroring `hypothesis_generation
    .ranking.RankedHypothesis`'s identical shape."""

    rank: int
    opportunity: ResearchOpportunity
    breakdown: ScoreBreakdown

    @property
    def score(self) -> Decimal:
        return self.breakdown.total

    @property
    def priority(self) -> PriorityLevel:
        """The batch-relative priority -- `priority_from_score` applied
        to this breakdown's own total, which may differ from
        `opportunity.priority` (the cheaper, self-contained estimate
        `opportunities.py` computed from confidence alone). Both use the
        same bucketing rule; only the evidence behind the score differs
        (module docstring)."""
        return priority_from_score(self.score)


def score_opportunity(
    opportunity: ResearchOpportunity,
    *,
    population: tuple[ResearchOpportunity, ...],
) -> ScoreBreakdown:
    """`docs/76` §5. The seven named dimensions, each individually
    explained. `population` is the full batch this opportunity was
    discovered alongside -- `novelty` and `diversity` are relative to
    it, so scoring one opportunity in isolation (`population=()`) is
    valid but yields the most favourable possible value for both.
    """
    same_title = sum(1 for o in population if o.title == opportunity.title) or 1
    novelty_value = _ratio(1, same_title)

    same_source_kind = (
        sum(1 for o in population if o.source_kind == opportunity.source_kind) or 1
    )
    diversity_value = _ratio(1, same_source_kind)

    feature_quality_value = _ONE if opportunity.supporting_features else Decimal("0.5")

    historical_frequency_value = _ratio(
        opportunity.evidence_count, _HISTORICAL_FREQUENCY_TARGET
    )

    market_relevance_value = _MARKET_RELEVANCE_BY_SOURCE[opportunity.source_kind]
    source_reliability_value = _SOURCE_RELIABILITY_BY_SOURCE[opportunity.source_kind]

    return combine(
        (
            make_component(
                name="novelty",
                value=novelty_value,
                weight=_WEIGHTS["novelty"],
                explanation=(
                    f"{same_title} opportunity/opportunities in this batch share "
                    f"the title {opportunity.title!r}."
                ),
            ),
            make_component(
                name="evidence_strength",
                value=opportunity.confidence,
                weight=_WEIGHTS["evidence_strength"],
                explanation=f"Own confidence {opportunity.confidence}.",
            ),
            make_component(
                name="feature_quality",
                value=feature_quality_value,
                weight=_WEIGHTS["feature_quality"],
                explanation=(
                    f"{len(opportunity.supporting_features)} supporting feature(s)."
                ),
            ),
            make_component(
                name="historical_frequency",
                value=historical_frequency_value,
                weight=_WEIGHTS["historical_frequency"],
                explanation=(
                    f"{opportunity.evidence_count} underlying occurrence(s) against "
                    f"a target of {_HISTORICAL_FREQUENCY_TARGET}."
                ),
            ),
            make_component(
                name="market_relevance",
                value=market_relevance_value,
                weight=_WEIGHTS["market_relevance"],
                explanation=f"Source kind {opportunity.source_kind!r}.",
            ),
            make_component(
                name="diversity",
                value=diversity_value,
                weight=_WEIGHTS["diversity"],
                explanation=(
                    f"{same_source_kind} opportunity/opportunities in this batch "
                    f"share source kind {opportunity.source_kind!r}."
                ),
            ),
            make_component(
                name="source_reliability",
                value=source_reliability_value,
                weight=_WEIGHTS["source_reliability"],
                explanation=f"Source kind {opportunity.source_kind!r}.",
            ),
        )
    )


def rank_opportunities(
    opportunities: tuple[ResearchOpportunity, ...],
) -> tuple[RankedOpportunity, ...]:
    """`docs/76` §5. Highest score first; ties broken by
    `opportunity_id`. Nothing is filtered (module docstring). Ranks are
    1-based and contiguous."""
    scored = [
        (score_opportunity(o, population=opportunities), o) for o in opportunities
    ]
    scored.sort(key=lambda pair: (-pair[0].total, pair[1].opportunity_id))
    return tuple(
        RankedOpportunity(rank=index + 1, opportunity=opportunity, breakdown=breakdown)
        for index, (breakdown, opportunity) in enumerate(scored)
    )


def top_opportunities(
    ranked: tuple[RankedOpportunity, ...], *, limit: int
) -> tuple[RankedOpportunity, ...]:
    """`docs/76` §5. A view, not a filter."""
    if limit < 0:
        raise ValueError("limit must not be negative")
    return ranked[:limit]
