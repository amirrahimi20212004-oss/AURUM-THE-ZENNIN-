"""Fact-gathering for the capital-allocation pool (`docs/66` §5.2,
ADR-0050) -- every function here calls only `assemble_*`/`get_*`/
`list_*` on `research.opportunity_ranking`/`research.edge_lifecycle`/
`research.explainability`, never a mutator. This is the structural
expression of "allocation reads governed research facts, it never
performs research itself": `calculate_allocation_set` reads through
exactly these functions and never touches those three sibling bounded-
context modules anywhere else.

`OpportunityClassification` is the one caller-supplied input this
module cannot derive on its own: `Edge`/`Opportunity` carry no asset
class, sector, instrument, or strategy field anywhere in the platform
(a genuine, disclosed data-model gap -- ADR-0050 Context, the same
"caller-supplied, never fabricated" resolution Milestone 18's Risk
Profile dimension and Milestone 46's Regime Change indicator already
established for an analogous missing platform fact). A classification
absent for a given opportunity defaults to `"unclassified"` for every
field -- never guessed.
"""

from dataclasses import dataclass

from aurum_core.research import edge_lifecycle, opportunity_ranking
from aurum_core.research.explainability import (
    Explanation,
    get_latest_explanation_for_target,
)

UNCLASSIFIED = "unclassified"


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityClassification:
    instrument: str = UNCLASSIFIED
    asset_class: str = UNCLASSIFIED
    sector: str = UNCLASSIFIED
    strategy_id: str = UNCLASSIFIED


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityAllocationFacts:
    opportunity: opportunity_ranking.Opportunity
    score: opportunity_ranking.OpportunityScore
    ranking: opportunity_ranking.OpportunityRanking
    edge: edge_lifecycle.Edge
    edge_health: edge_lifecycle.EdgeHealth
    classification: OpportunityClassification
    supporting_explanation: Explanation | None


def gather_opportunity_allocation_facts(
    opportunity_id: str,
    *,
    classification: OpportunityClassification | None = None,
) -> OpportunityAllocationFacts | None:
    """Raises `LookupError` if `opportunity_id` does not exist at all
    (the same "reject an unknown reference, never silently substitute"
    discipline every prior milestone's own entry point uses). Returns
    `None` (rather than raising) when the opportunity genuinely exists
    but is not currently eligible for allocation -- no `OpportunityScore`,
    no `EdgeHealth` recorded yet, or the opportunity's own current status
    is no longer `"ranked"` (it may have been superseded/archived since
    the ranking pass this allocation cycle is reading from). Mirrors
    `research.opportunity_ranking.rank_opportunities`'s own "skip,
    never crash the whole pass" tolerance for pre-existing out-of-band
    data (ADR-0047 Consequences item 10)."""
    opportunity = opportunity_ranking.assemble_opportunity(opportunity_id)
    if opportunity.status != "ranked":
        return None
    score = opportunity_ranking.get_opportunity_score_for_opportunity(opportunity_id)
    if score is None:
        return None
    ranking = opportunity_ranking.get_latest_ranking_for_opportunity(opportunity_id)
    if ranking is None:
        return None
    edge = edge_lifecycle.assemble_edge(opportunity.edge_id)
    edge_health = edge_lifecycle.get_latest_edge_health(opportunity.edge_id)
    if edge_health is None:
        return None
    supporting_explanation = get_latest_explanation_for_target(
        "opportunity", opportunity_id
    )
    return OpportunityAllocationFacts(
        opportunity=opportunity,
        score=score,
        ranking=ranking,
        edge=edge,
        edge_health=edge_health,
        classification=classification or OpportunityClassification(),
        supporting_explanation=supporting_explanation,
    )


def gather_allocation_pool(
    *,
    classifications: dict[str, OpportunityClassification] | None = None,
    opportunity_ids: tuple[str, ...] | None = None,
) -> tuple[OpportunityAllocationFacts, ...]:
    """The currently-eligible allocation pool -- every opportunity from
    `opportunity_ranking.list_current_rankings()` (the single most
    recent platform-wide ranking pass) that is still genuinely eligible
    per `gather_opportunity_allocation_facts`'s own tolerance rules.
    Ordered by current rank ascending, the same order the ranking pass
    itself already established.

    `opportunity_ids`, when given, scopes the pool to exactly that
    subset (still subject to the same eligibility checks below) --
    mirrors `portfolio.allocation.compute_and_record_allocation`'s own
    caller-specified `strategy_ids` shape; when omitted, every currently
    ranked opportunity platform-wide is considered, which is the real
    production default."""
    resolved_classifications = classifications or {}
    scope = set(opportunity_ids) if opportunity_ids is not None else None
    facts: list[OpportunityAllocationFacts] = []
    for current_ranking in opportunity_ranking.list_current_rankings():
        if scope is not None and current_ranking.opportunity_id not in scope:
            continue
        gathered = gather_opportunity_allocation_facts(
            current_ranking.opportunity_id,
            classification=resolved_classifications.get(current_ranking.opportunity_id),
        )
        if gathered is not None:
            facts.append(gathered)
    return tuple(facts)
