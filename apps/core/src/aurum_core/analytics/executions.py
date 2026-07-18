"""The sole creation-and-first-transition entry point for executions
(`docs/57` §5.2): `start_execution` validates `analysis_id` exists --
the one same-module reference this entity has -- and is legal only
when the analysis is `active` (the instruction's own Repositories
ordering places `Start execution` directly between `Activate analysis`
and `Deprecate analysis`). Unlike every prior secondary entity in this
arc, there is no separate "create" step: `start_execution` both inserts
the execution's identity row and fires `EXECUTION_STARTED` in the same
call (ADR-0041 Context/Consequences item 2).
"""

from datetime import datetime

from aurum_core.analytics import events, repository
from aurum_core.analytics.lifecycle import LifecycleError
from aurum_core.common.identifiers import new_id


def start_execution(
    *,
    analysis_id: str,
    execution_identifier: str,
    dataset_reference: str,
    started_at: datetime,
    execution_id: str | None = None,
) -> repository.AnalysisExecution:
    """`docs/57` §5.2. Validates `analysis_id` exists; legal only when
    the analysis is `active`."""
    analysis = repository.get_analysis_row(analysis_id)
    if analysis is None:
        raise LookupError(f"no analysis {analysis_id!r}")
    current = repository.assemble_analysis(analysis_id)
    if current.status != "active":
        raise LifecycleError(
            f"start_execution requires analysis status 'active', got {current.status!r}"
        )

    resolved_id = execution_id or new_id()
    repository.insert_execution(
        execution_id=resolved_id,
        analysis_id=analysis_id,
        execution_identifier=execution_identifier,
        dataset_reference=dataset_reference,
        started_at=started_at,
    )
    events.record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_STARTED",
        payload={"execution_id": resolved_id},
        recorded_at=started_at,
    )
    return repository.assemble_execution(resolved_id)
