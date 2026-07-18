"""The workflow lifecycle state machine (`docs/54` §3/§5.1, ADR-0038).
`archived` is reachable from every non-terminal status via the *same*
single `archive_workflow()` operation -- read as the instruction's own
happy-path diagram, not an exhaustive transition enumeration, mirroring
the unbroken precedent every module since Milestone 26 has established.
No shared-target-status ambiguity is introduced -- no other operation
reaches `archived`, avoiding the `research_scheduler.retry()` bug class
by construction (ADR-0028).

`paused -> running` is an ADR-added transition, not literally drawn in
the instruction's own linear diagram -- without it, `paused` would be a
dead end (ADR-0038 Context). `start_workflow` fires the same `STARTED`
event kind for both the initial start (`queued -> running`) and a
resume (`paused -> running`) -- unlike `strategy_evolution.REVISED`,
no dual-role branching is needed here, since `STARTED` always means
the same thing regardless of which status it fires from.

`WorkflowStep` has no lifecycle diagram of its own -- see
`repository.py` for how its status is derived from the parent
workflow's own event log.
"""

from typing import Literal, get_args

WorkflowStatus = Literal[
    "created", "queued", "running", "paused", "completed", "failed", "archived"
]
ALL_WORKFLOW_STATUSES: frozenset[str] = frozenset(get_args(WorkflowStatus))

StepStatus = Literal["pending", "running", "completed"]
ALL_STEP_STATUSES: frozenset[str] = frozenset(get_args(StepStatus))
_STEP_STATUS_ORDER: dict[str, int] = {"pending": 0, "running": 1, "completed": 2}

EventKind = Literal[
    "CREATED",
    "QUEUED",
    "STARTED",
    "STEP_STARTED",
    "STEP_COMPLETED",
    "PAUSED",
    "COMPLETED",
    "FAILED",
    "ARCHIVED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "created": frozenset({"queued", "archived"}),
    "queued": frozenset({"running", "archived"}),
    "running": frozenset({"paused", "completed", "failed", "archived"}),
    "paused": frozenset({"running", "completed", "failed", "archived"}),
    "completed": frozenset({"archived"}),
    "failed": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal workflow-status or step-status transition was
    attempted -- "nothing may skip stages," enforced here, not merely
    documented (mirrors every prior module's identical discipline
    since `challenger.lifecycle`)."""


def is_valid_workflow_status(value: str) -> bool:
    return value in ALL_WORKFLOW_STATUSES


def is_valid_step_status(value: str) -> bool:
    return value in ALL_STEP_STATUSES


def assert_legal_transition(current: WorkflowStatus, target: WorkflowStatus) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal workflow-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )


def is_step_status_satisfied(*, actual: StepStatus, required: StepStatus) -> bool:
    """`docs/54` §6: a dependency is satisfied when the referenced
    step's current status has progressed at least as far as the
    required status, on the fixed ordinal scale `pending` < `running`
    < `completed`. A purely deterministic comparison -- not a
    statistical judgment (ADR-0038 Context)."""
    return _STEP_STATUS_ORDER[actual] >= _STEP_STATUS_ORDER[required]
