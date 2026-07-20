"""`register_task` -- the sole creation entry point this milestone's own
Repositories list names ("Register Task," `docs/64` §5.2, ADR-0048).
Reaches only `queued` -- every later status is reached exclusively
through `queue_management.schedule_task`/`execution.start_task_execution`/
`execution.complete_task_execution`/`queue_management.archive_task`.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research import edge_lifecycle, opportunity_ranking
from aurum_core.research.autonomous_orchestrator import events, repository


def register_task(
    *,
    task_type: str,
    at: datetime,
    edge_id: str | None = None,
    opportunity_id: str | None = None,
    research_task_id: str | None = None,
) -> repository.ResearchTask:
    """`docs/64` §5.2. Raises `LookupError` if `edge_id`/`opportunity_id`
    does not exist, when supplied. Creates a new `ResearchTask` in
    status `queued`, fires `ResearchTaskCreated`, and supersedes
    whichever other task shares the same
    `(task_type, edge_id, opportunity_id)` key and is not already
    `running`/`superseded`/`archived`."""
    if edge_id is not None:
        edge_lifecycle.assemble_edge(edge_id)
    if opportunity_id is not None:
        opportunity_ranking.assemble_opportunity(opportunity_id)

    resolved_research_task_id = research_task_id or new_id()
    repository.insert_research_task(
        research_task_id=resolved_research_task_id,
        task_type=task_type,
        edge_id=edge_id,
        opportunity_id=opportunity_id,
        created_at=at,
    )
    events.record_event(
        research_task_id=resolved_research_task_id,
        kind="ResearchTaskCreated",
        payload={"task_type": task_type},
        recorded_at=at,
    )

    prior_current = repository.get_current_task_for_key(
        task_type=task_type,
        edge_id=edge_id,
        opportunity_id=opportunity_id,
        exclude_research_task_id=resolved_research_task_id,
    )
    if prior_current is not None:
        events.record_event(
            research_task_id=prior_current.research_task_id,
            kind="ResearchTaskSuperseded",
            payload={"superseded_by_research_task_id": resolved_research_task_id},
            recorded_at=at,
        )

    return repository.assemble_research_task(resolved_research_task_id)
