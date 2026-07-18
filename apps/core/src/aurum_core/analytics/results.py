"""Result recording (`docs/57` §5.2): `record_result` validates
`execution_id` exists and is legal only when the execution has already
reached a terminal run-state (`completed` or `failed`) -- read literally
from the instruction's own Repositories ordering, which places `Record
result` after `Complete execution`/`Fail execution` (ADR-0041 Context/
Consequences item 5).
"""

from datetime import datetime

from aurum_core.analytics import events, repository
from aurum_core.analytics.lifecycle import LifecycleError
from aurum_core.common.identifiers import new_id

_ELIGIBLE_EXECUTION_STATUSES = frozenset({"completed", "failed"})


def record_result(
    *,
    execution_id: str,
    result_type: str,
    result_reference: str,
    created_at: datetime,
    result_id: str | None = None,
) -> repository.AnalysisResult:
    """`docs/57` §5.2. Legal only when the execution is `completed` or
    `failed`."""
    execution_row = repository.get_execution_row(execution_id)
    if execution_row is None:
        raise LookupError(f"no execution {execution_id!r}")
    current = repository.assemble_execution(execution_id)
    if current.status not in _ELIGIBLE_EXECUTION_STATUSES:
        raise LifecycleError(
            "record_result requires execution status in "
            f"{sorted(_ELIGIBLE_EXECUTION_STATUSES)}, got {current.status!r}"
        )

    resolved_id = result_id or new_id()
    repository.insert_result(
        result_id=resolved_id,
        execution_id=execution_id,
        result_type=result_type,
        result_reference=result_reference,
        created_at=created_at,
    )
    events.record_event(
        analysis_id=current.analysis_id,
        kind="RESULT_RECORDED",
        payload={"execution_id": execution_id, "result_id": resolved_id},
        recorded_at=created_at,
    )
    return repository.assemble_result(resolved_id)
