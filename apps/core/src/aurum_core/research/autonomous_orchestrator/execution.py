"""`start_task_execution`/`complete_task_execution` (`docs/64` §5.5,
ADR-0048) -- execution is only ever *reported back*, never invoked.
This module never imports `aurum_core.analytics` and calls no analysis
runner -- "what/when/why, never how" (ADR-0048 Context)."""

from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.research.autonomous_orchestrator import events, repository
from aurum_core.research.autonomous_orchestrator.lifecycle import (
    ResearchTaskLifecycleError,
)
from aurum_core.research.autonomous_orchestrator.scheduling import compute_age_in_days


def start_task_execution(
    *, research_task_id: str, at: datetime
) -> repository.ResearchTask:
    """`docs/64` §5.5. Raises `LookupError` if the task does not exist,
    `ResearchTaskLifecycleError` if it is not `scheduled`. Fires
    `ResearchTaskStarted` (`scheduled -> running`)."""
    current = repository.assemble_research_task(research_task_id)
    if current.status != "scheduled":
        raise ResearchTaskLifecycleError(
            f"start_task_execution requires a 'scheduled' task, got "
            f"{current.status!r}"
        )
    events.record_event(
        research_task_id=research_task_id,
        kind="ResearchTaskStarted",
        payload={},
        recorded_at=at,
    )
    return repository.assemble_research_task(research_task_id)


def complete_task_execution(
    *,
    research_task_id: str,
    at: datetime,
    outcome: str,
    failure_reason: str | None = None,
    research_execution_id: str | None = None,
) -> repository.ResearchExecution:
    """`docs/64` §5.5. Raises `LookupError` if the task does not exist,
    `ResearchTaskLifecycleError` if it is not `running`, `ValueError` if
    `outcome` is invalid or `failure_reason` is missing/present
    inconsistently with `outcome`. Looks up `started_at` from the
    task's own `ResearchTaskStarted` event, computes `duration_seconds`
    exactly, inserts `ResearchExecution`, and fires
    `ResearchTaskCompleted` (`running -> completed`)."""
    current = repository.assemble_research_task(research_task_id)
    if current.status != "running":
        raise ResearchTaskLifecycleError(
            f"complete_task_execution requires a 'running' task, got "
            f"{current.status!r}"
        )
    if outcome not in ("success", "failure"):
        raise ValueError(f"outcome must be 'success' or 'failure', got {outcome!r}")
    if outcome == "failure" and not (failure_reason and failure_reason.strip()):
        raise ValueError("failure_reason is required when outcome is 'failure'")
    if outcome == "success" and failure_reason is not None:
        raise ValueError(
            "failure_reason must not be supplied when outcome is 'success'"
        )

    history = repository.list_research_task_history(research_task_id)
    started_events = [h for h in history if h.kind == "ResearchTaskStarted"]
    assert started_events, (
        f"task {research_task_id!r} is 'running' but has no ResearchTaskStarted "
        "event"
    )
    started_at = started_events[-1].recorded_at

    duration_days = compute_age_in_days(start=started_at, at=at)
    duration_seconds = duration_days * Decimal(86400)

    resolved_execution_id = research_execution_id or new_id()
    repository.insert_research_execution(
        research_execution_id=resolved_execution_id,
        research_task_id=research_task_id,
        started_at=started_at,
        completed_at=at,
        duration_seconds=duration_seconds,
        outcome=outcome,
        failure_reason=failure_reason,
        created_at=at,
    )
    events.record_event(
        research_task_id=research_task_id,
        kind="ResearchTaskCompleted",
        payload={"research_execution_id": resolved_execution_id, "outcome": outcome},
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

    return repository.assemble_research_execution(resolved_execution_id)
