"""The Analysis/Execution lifecycle state machines (`docs/57` §3/§5.1,
ADR-0041). `archived` (Analysis) is reachable from every non-terminal
status via the *same* single `archive_analysis()` operation -- read as
the instruction's own happy-path diagram, not an exhaustive transition
enumeration, mirroring the unbroken precedent every module since
Milestone 26 has established. `Analysis`'s own five-state chain is
strictly linear otherwise -- the first lifecycle in this arc with no
`OR` branch anywhere in its own diagram, and needing no cross-entity
dual-role event at all, since every one of its five statuses has its
own dedicated named event (ADR-0041 Context).

`AnalysisExecution.created` is documented here for completeness (the
instruction's own diagram draws it) but is never actually produced
through the public API -- `start_execution` is the sole creation entry
point and always fires `EXECUTION_STARTED` in the same call, so every
execution that exists has already transitioned to `running` by
construction (ADR-0041 Context/Consequences item 2). `archived` for an
execution is reachable only as a sweep effect of the parent Analysis's
own `ARCHIVED` event, regardless of prior status -- see `repository.py`
-- since no dedicated `ExecutionArchived` event exists (ADR-0041
Context/Consequences item 3).

`AnalysisResult` has no lifecycle diagram of its own -- its `status` is
fixed at `"recorded"` for its entire life (see `repository.py`).
"""

from typing import Literal, get_args

AnalysisStatus = Literal["created", "registered", "active", "deprecated", "archived"]
ALL_ANALYSIS_STATUSES: frozenset[str] = frozenset(get_args(AnalysisStatus))

ExecutionStatus = Literal["created", "running", "completed", "failed", "archived"]
ALL_EXECUTION_STATUSES: frozenset[str] = frozenset(get_args(ExecutionStatus))

ResultStatus = Literal["recorded"]
ALL_RESULT_STATUSES: frozenset[str] = frozenset(get_args(ResultStatus))

EventKind = Literal[
    "CREATED",
    "REGISTERED",
    "ACTIVATED",
    "EXECUTION_STARTED",
    "EXECUTION_COMPLETED",
    "EXECUTION_FAILED",
    "RESULT_RECORDED",
    "DEPRECATED",
    "ARCHIVED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_ANALYSIS_TRANSITIONS: dict[str, frozenset[str]] = {
    "created": frozenset({"registered", "archived"}),
    "registered": frozenset({"active", "archived"}),
    "active": frozenset({"deprecated", "archived"}),
    "deprecated": frozenset({"archived"}),
    "archived": frozenset(),
}

_EXECUTION_TRANSITIONS: dict[str, frozenset[str]] = {
    "created": frozenset({"running", "archived"}),
    "running": frozenset({"completed", "failed", "archived"}),
    "completed": frozenset({"archived"}),
    "failed": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal Analysis/Execution status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors every prior module's identical discipline since
    `challenger.lifecycle`)."""


def is_valid_analysis_status(value: str) -> bool:
    return value in ALL_ANALYSIS_STATUSES


def is_valid_execution_status(value: str) -> bool:
    return value in ALL_EXECUTION_STATUSES


def is_valid_result_status(value: str) -> bool:
    return value in ALL_RESULT_STATUSES


def assert_legal_analysis_transition(
    current: AnalysisStatus, target: AnalysisStatus
) -> None:
    if target not in _ANALYSIS_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal analysis-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_ANALYSIS_TRANSITIONS[current]) or 'none — terminal'})"
        )


def assert_legal_execution_transition(
    current: ExecutionStatus, target: ExecutionStatus
) -> None:
    if target not in _EXECUTION_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal execution-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_EXECUTION_TRANSITIONS[current]) or 'none — terminal'})"
        )
