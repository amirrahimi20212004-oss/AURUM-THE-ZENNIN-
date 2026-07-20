"""`register_opportunity` -- the sole creation entry point this
milestone's own Repositories list names ("Register Opportunity,"
`docs/63` §5.2, ADR-0047). Reaches only `pending` -- every later status
is reached exclusively through `evaluation.evaluate_opportunity`/
`ranking_pass.rank_opportunities`/`ranking_pass.archive_opportunity`.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research.edge_lifecycle import assemble_edge
from aurum_core.research.opportunity_ranking import events, repository
from aurum_core.research.opportunity_ranking.lifecycle import OpportunityRankingError


def register_opportunity(
    *,
    edge_id: str,
    at: datetime,
    regime_context: str | None = None,
    opportunity_id: str | None = None,
) -> repository.Opportunity:
    """`docs/63` §5.2. Raises `LookupError` if `edge_id` does not exist,
    `OpportunityRankingError` if the edge is already `retired`. Creates
    a new `Opportunity` in status `pending` and fires
    `OpportunityCreated`."""
    edge = assemble_edge(edge_id)
    if edge.status == "retired":
        raise OpportunityRankingError(
            "register_opportunity requires a non-retired edge, got 'retired'"
        )
    resolved_opportunity_id = opportunity_id or new_id()
    resolved_regime_context = (
        regime_context if regime_context is not None else edge.regime_context
    )
    repository.insert_opportunity(
        opportunity_id=resolved_opportunity_id,
        edge_id=edge_id,
        regime_context=resolved_regime_context,
        created_at=at,
    )
    events.record_event(
        opportunity_id=resolved_opportunity_id,
        kind="OpportunityCreated",
        payload={"edge_id": edge_id},
        recorded_at=at,
    )
    return repository.assemble_opportunity(resolved_opportunity_id)
