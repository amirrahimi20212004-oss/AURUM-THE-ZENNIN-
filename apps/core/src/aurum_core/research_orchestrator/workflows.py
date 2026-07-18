"""The one-shot creation entry point (`docs/54` §5.2): `create_workflow`
reaches only the first status (`created`) -- every subsequent
transition lives in `monitoring.py`, mirroring every prior module's
identical "create reaches the first status only" split. Always
registers -- there is no gate here.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research_orchestrator import events, repository


def create_workflow(
    *,
    name: str,
    workflow_type: str,
    priority: int,
    created_at: datetime,
    current_stage: str | None = None,
    workflow_id: str | None = None,
    notes: str | None = None,
) -> repository.ResearchWorkflow:
    """`docs/54` §5.2. Always registers -- no significance gate exists
    this milestone, mirroring every prior module's own `create_*`
    entry point. `current_stage` is an optional initial label; it is
    later updated automatically whenever `monitoring.start_step` is
    called (ADR-0038 Decision)."""
    resolved_id = workflow_id or new_id()
    repository.insert_workflow(
        workflow_id=resolved_id,
        name=name,
        workflow_type=workflow_type,
        priority=priority,
        created_at=created_at,
        notes=notes,
    )
    events.record_event(
        workflow_id=resolved_id,
        kind="CREATED",
        payload={
            "name": name,
            "workflow_type": workflow_type,
            "current_stage": current_stage,
        },
        recorded_at=created_at,
    )
    return repository.assemble_workflow(resolved_id)
