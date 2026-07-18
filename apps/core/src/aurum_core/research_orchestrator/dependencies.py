"""Dependency declaration (`docs/54` §5.2/§6): `add_dependency` inserts
an immutable, purely declarative fact -- no lifecycle, no event.
Validates both `workflow_id` and `depends_on_step` (a `step_id`) exist
-- both are same-module references. `required_status` is validated
against this module's own closed `StepStatus` vocabulary, an
intra-module structural check, not a statistical judgment.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research_orchestrator import repository
from aurum_core.research_orchestrator.lifecycle import StepStatus, is_valid_step_status


def add_dependency(
    *,
    workflow_id: str,
    depends_on_step: str,
    required_status: StepStatus,
    created_at: datetime,
    dependency_id: str | None = None,
) -> repository.WorkflowDependency:
    """`docs/54` §5.2/§6. Purely declarative -- never automatically
    enforced (ADR-0038 Context)."""
    if not is_valid_step_status(required_status):
        raise ValueError(f"unknown required_status {required_status!r}")
    if repository.get_workflow_row(workflow_id) is None:
        raise LookupError(f"no workflow {workflow_id!r}")
    if repository.get_step_row(depends_on_step) is None:
        raise LookupError(f"no step {depends_on_step!r}")

    resolved_id = dependency_id or new_id()
    repository.insert_dependency(
        dependency_id=resolved_id,
        workflow_id=workflow_id,
        depends_on_step=depends_on_step,
        required_status=required_status,
        created_at=created_at,
    )
    return repository.assemble_dependency(resolved_id)
