"""`compute_queue`/`schedule_task` (`docs/64` §5.3/§5.4, ADR-0048) --
the batch queue-computation pass and the per-task scheduling promotion,
both built on `compute_priority_score`, which is the one function in
this subpackage reading real facts directly from its own siblings
`edge_lifecycle`/`opportunity_ranking` (the first subpackage in this
arc to integrate with two siblings at once). `archive_task` -- the
universal escape hatch to `archived`, legal from any non-terminal
status -- mirrors `opportunity_ranking.archive_opportunity`/
`edge_lifecycle.retire_edge`'s identical universal-terminal precedent.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.research import edge_lifecycle, opportunity_ranking
from aurum_core.research.autonomous_orchestrator import events, repository
from aurum_core.research.autonomous_orchestrator.lifecycle import (
    ResearchTaskLifecycleError,
    assert_legal_research_task_transition,
)
from aurum_core.research.autonomous_orchestrator.scheduling import (
    ResearchTaskPriorityParameters,
    compute_edge_health_urgency,
    compute_evidence_freshness_urgency,
    compute_historical_failure_urgency,
    compute_opportunity_rank_urgency,
    compute_overall_priority_score,
    compute_regime_change_urgency,
    compute_validation_age_urgency,
)


def _current_opportunity_rank(opportunity_id: str | None) -> int | None:
    """A direct, per-opportunity scoped query
    (`get_current_ranking_for_opportunity`) -- deliberately not
    `list_current_rankings()` filtered in Python, which fetches every
    currently-ranked opportunity platform-wide just to discard all but
    one. `compute_priority_score` calls this once per queued task on
    every `compute_queue`/`schedule_task` pass, so its own cost must
    stay O(1) in the platform's own accumulated ranked-opportunity
    count, not O(all ranked opportunities) -- the prior implementation
    made every queue pass more expensive than the last as the shared
    persistent test database's own ranked-opportunity count grew across
    every milestone's test runs (a real, found-and-fixed performance
    bug, mirroring Milestone 47's identical lesson one layer down)."""
    if opportunity_id is None:
        return None
    ranking = opportunity_ranking.get_current_ranking_for_opportunity(opportunity_id)
    return ranking.rank if ranking is not None else None


def count_historical_failures(
    *, edge_id: str | None, exclude_research_task_id: str
) -> int:
    """`docs/64` §9.1: the count of past `ResearchExecution` rows with
    `outcome == "failure"` whose own task references `edge_id` --
    `0` when `edge_id` is `None` (nothing stable to key on)."""
    if edge_id is None:
        return 0
    return sum(
        1
        for execution in repository.list_executions_by_edge(edge_id)
        if execution.outcome == "failure"
        and execution.research_task_id != exclude_research_task_id
    )


def compute_priority_score(
    *,
    task: repository.ResearchTask,
    at: datetime,
    regime_changed: bool = False,
    params: ResearchTaskPriorityParameters | None = None,
) -> Decimal:
    """`docs/64` §9.2. Reads the task's own `edge_id`/`opportunity_id`
    facts directly from `edge_lifecycle`/`opportunity_ranking`, computes
    all six urgencies, and returns the weighted composite score."""
    resolved_params = params or ResearchTaskPriorityParameters()

    rank = _current_opportunity_rank(task.opportunity_id)

    health_score: Decimal | None = None
    last_validation: datetime | None = None
    latest_evidence_at: datetime | None = None
    if task.edge_id is not None:
        latest_health = edge_lifecycle.get_latest_edge_health(task.edge_id)
        if latest_health is not None:
            health_score = latest_health.health_score
            last_validation = latest_health.last_validation
        evidence = edge_lifecycle.list_edge_evidence(task.edge_id)
        if evidence:
            latest_evidence_at = max(e.recorded_at for e in evidence)

    failure_count = count_historical_failures(
        edge_id=task.edge_id, exclude_research_task_id=task.research_task_id
    )

    urgencies = {
        "opportunity_rank": compute_opportunity_rank_urgency(rank=rank),
        "edge_health": compute_edge_health_urgency(health_score=health_score),
        "validation_age": compute_validation_age_urgency(
            last_validation=last_validation, at=at, params=resolved_params
        ),
        "evidence_freshness": compute_evidence_freshness_urgency(
            latest_evidence_at=latest_evidence_at, at=at, params=resolved_params
        ),
        "regime_change": compute_regime_change_urgency(regime_changed=regime_changed),
        "historical_failure_count": compute_historical_failure_urgency(
            failure_count=failure_count, params=resolved_params
        ),
    }
    return compute_overall_priority_score(
        urgencies=urgencies, weights=resolved_params.weights
    )


def compute_queue(
    *,
    at: datetime,
    regime_changed: bool = False,
    params: ResearchTaskPriorityParameters | None = None,
) -> tuple[repository.ResearchQueue, ...]:
    """`docs/64` §5.3. Gathers every task currently `queued`, computes
    each one's priority score, sorts by `(priority_score descending,
    research_task_id ascending)`, and writes one fresh `ResearchQueue`
    row per task for this pass. Returns `()`, consuming no
    `queue_version`, if nothing is currently queued."""
    resolved_params = params or ResearchTaskPriorityParameters()
    queued = repository.list_tasks_by_status("queued")
    if not queued:
        return ()

    scored = [
        (
            task,
            compute_priority_score(
                task=task, at=at, regime_changed=regime_changed, params=resolved_params
            ),
        )
        for task in queued
    ]
    scored.sort(key=lambda item: (-item[1], item[0].research_task_id))

    next_version = repository.get_latest_queue_version() + 1
    entries: list[repository.ResearchQueue] = []
    for position, (task, score) in enumerate(scored, start=1):
        resolved_queue_id = new_id()
        repository.insert_research_queue_entry(
            research_queue_id=resolved_queue_id,
            research_task_id=task.research_task_id,
            task_type=task.task_type,
            priority_score=score,
            queue_position=position,
            queue_version=next_version,
            computed_at=at,
            created_at=at,
        )
        entries.append(repository.assemble_research_queue_entry(resolved_queue_id))

    return tuple(entries)


def schedule_task(
    *,
    research_task_id: str,
    at: datetime,
    regime_changed: bool = False,
    params: ResearchTaskPriorityParameters | None = None,
    research_schedule_id: str | None = None,
) -> repository.ResearchSchedule:
    """`docs/64` §5.4. Raises `LookupError` if the task does not exist,
    `ResearchTaskLifecycleError` if it is not `queued`. Recomputes
    priority fresh (never trusts a stale queue snapshot), looks up the
    latest queue position for this task if one exists, inserts
    `ResearchSchedule`, fires `ResearchTaskScheduled`
    (`queued -> scheduled`), and supersedes whichever other task shares
    this task's own `(task_type, edge_id, opportunity_id)` key."""
    current = repository.assemble_research_task(research_task_id)
    if current.status != "queued":
        raise ResearchTaskLifecycleError(
            f"schedule_task requires a 'queued' task, got {current.status!r}"
        )
    resolved_params = params or ResearchTaskPriorityParameters()

    priority_score = compute_priority_score(
        task=current, at=at, regime_changed=regime_changed, params=resolved_params
    )
    latest_queue_entry = repository.get_latest_queue_entry_for_task(research_task_id)
    queue_position = (
        latest_queue_entry.queue_position if latest_queue_entry is not None else None
    )

    resolved_schedule_id = research_schedule_id or new_id()
    repository.insert_research_schedule(
        research_schedule_id=resolved_schedule_id,
        research_task_id=research_task_id,
        priority_score=priority_score,
        queue_position=queue_position,
        scheduled_at=at,
        created_at=at,
    )
    events.record_event(
        research_task_id=research_task_id,
        kind="ResearchTaskScheduled",
        payload={"research_schedule_id": resolved_schedule_id},
        recorded_at=at,
    )

    prior_current = repository.get_current_task_for_key(
        task_type=current.task_type,
        edge_id=current.edge_id,
        opportunity_id=current.opportunity_id,
        exclude_research_task_id=research_task_id,
    )
    if prior_current is not None:
        events.record_event(
            research_task_id=prior_current.research_task_id,
            kind="ResearchTaskSuperseded",
            payload={"superseded_by_research_task_id": research_task_id},
            recorded_at=at,
        )

    return repository.assemble_research_schedule(resolved_schedule_id)


def archive_task(
    *, research_task_id: str, at: datetime, reason: str
) -> repository.ResearchTask:
    """`docs/64` §5.6: any non-terminal status -> `archived`. Legal from
    every non-terminal status via this one operation."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    current = repository.assemble_research_task(research_task_id)
    assert_legal_research_task_transition(current.status, "archived")
    events.record_event(
        research_task_id=research_task_id,
        kind="ResearchTaskArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_research_task(research_task_id)
