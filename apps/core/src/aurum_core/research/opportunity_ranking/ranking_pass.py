"""`rank_opportunities` (`docs/63` §5.4, ADR-0047) -- the sole batch
ranking write operation, producing one fresh, immutable leaderboard
snapshot per call. `archive_opportunity` -- the universal escape hatch
to `archived`, legal from any non-terminal status -- mirrors
`edge_lifecycle.retire_edge`/every prior `archive_*_analysis`'s
identical universal-terminal precedent.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research.opportunity_ranking import events, repository
from aurum_core.research.opportunity_ranking.lifecycle import (
    assert_legal_opportunity_transition,
)


def archive_opportunity(
    *, opportunity_id: str, at: datetime, reason: str
) -> repository.Opportunity:
    """`docs/63` §5.5: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_opportunity(opportunity_id)
    assert_legal_opportunity_transition(current.status, "archived")
    events.record_event(
        opportunity_id=opportunity_id,
        kind="OpportunityArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_opportunity(opportunity_id)


def rank_opportunities(*, at: datetime) -> tuple[repository.OpportunityRanking, ...]:
    """`docs/63` §5.4. Gathers every opportunity currently `evaluated`
    or `ranked` (never `pending`/`superseded`/`archived`), sorts by
    `overall_score` descending with `opportunity_id` ascending as the
    deterministic tie-break, and writes one fresh `OpportunityRanking`
    row per opportunity for this pass. Opportunities ranked in a prior
    pass get an `OpportunityRankingHistory` row denormalizing the change
    since their own immediately-prior snapshot. Returns `()`, consuming
    no `ranking_version`, if nothing is currently eligible.

    An "evaluated"/"ranked" opportunity with no `OpportunityScore` row
    (possible only via a raw event-log write that bypasses
    `evaluate_opportunity`, never via this module's own normal write
    path) is skipped rather than crashing the whole platform-wide pass
    -- mirrors `market_universe.list_relationships_by_asset_class`'s/
    `research_orchestrator.list_outstanding_dependencies`'s own
    identical "tolerate pre-existing out-of-band data" precedent."""
    eligible = [
        o
        for o in repository.list_all_opportunities()
        if o.status in ("evaluated", "ranked")
    ]
    if not eligible:
        return ()

    scored: list[tuple[repository.Opportunity, repository.OpportunityScore]] = []
    for opportunity in eligible:
        score = repository.get_opportunity_score_for_opportunity(
            opportunity.opportunity_id
        )
        if score is None:
            continue
        scored.append((opportunity, score))
    if not scored:
        return ()
    scored.sort(key=lambda item: (-item[1].overall_score, item[0].opportunity_id))

    next_version = repository.get_latest_ranking_version() + 1
    rankings: list[repository.OpportunityRanking] = []
    for rank, (opportunity, score) in enumerate(scored, start=1):
        prior_ranking = repository.get_latest_ranking_for_opportunity(
            opportunity.opportunity_id
        )

        resolved_ranking_id = new_id()
        confidence = score.components["statistical_confidence"]
        repository.insert_opportunity_ranking(
            opportunity_ranking_id=resolved_ranking_id,
            opportunity_id=opportunity.opportunity_id,
            edge_id=opportunity.edge_id,
            rank=rank,
            overall_score=score.overall_score,
            confidence=confidence,
            ranking_version=next_version,
            evaluation_timestamp=score.created_at,
            created_at=at,
        )
        events.record_event(
            opportunity_id=opportunity.opportunity_id,
            kind="OpportunityRanked",
            payload={"opportunity_ranking_id": resolved_ranking_id, "rank": rank},
            recorded_at=at,
        )

        if prior_ranking is not None:
            repository.insert_opportunity_ranking_history(
                opportunity_ranking_history_id=new_id(),
                opportunity_id=opportunity.opportunity_id,
                previous_opportunity_ranking_id=prior_ranking.opportunity_ranking_id,
                new_opportunity_ranking_id=resolved_ranking_id,
                previous_rank=prior_ranking.rank,
                new_rank=rank,
                previous_overall_score=prior_ranking.overall_score,
                new_overall_score=score.overall_score,
                new_ranking_version=next_version,
                recorded_at=at,
            )

        rankings.append(repository.assemble_opportunity_ranking(resolved_ranking_id))

    return tuple(rankings)
