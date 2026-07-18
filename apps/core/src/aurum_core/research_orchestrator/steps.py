"""Step registration (`docs/54` §5.2): `add_workflow_step` inserts an
immutable step identity row -- no event is recorded at add-time, since
a step's status begins `pending` implicitly and only changes once
`monitoring.start_step`/`complete_step` fire (ADR-0038 Context).
`step_order` is caller-supplied, not module-computed -- unlike
`strategy_evolution.revision_number`, nothing in this milestone implies
steps must be numbered strictly sequentially by insertion order.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research_orchestrator import repository


def add_workflow_step(
    *,
    workflow_id: str,
    step_name: str,
    step_order: int,
    source_module: str,
    created_at: datetime,
    step_id: str | None = None,
) -> repository.WorkflowStep:
    """`docs/54` §5.2. Validates `workflow_id` exists -- the one
    same-module reference this entity has."""
    if repository.get_workflow_row(workflow_id) is None:
        raise LookupError(f"no workflow {workflow_id!r}")

    resolved_id = step_id or new_id()
    repository.insert_step(
        step_id=resolved_id,
        workflow_id=workflow_id,
        step_name=step_name,
        step_order=step_order,
        source_module=source_module,
        created_at=created_at,
    )
    return repository.assemble_step(resolved_id)
