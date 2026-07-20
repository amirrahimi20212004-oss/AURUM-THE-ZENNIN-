"""The ResearchTask lifecycle state machine (`docs/64` §3.1/§5.1,
ADR-0048). `archived` is reachable from every non-terminal status via
the *same* single `archive_task()` operation -- read as a happy-path
diagram, not an exhaustive transition enumeration, mirroring every
prior module's identical discipline since Milestone 26.
`scheduled -> superseded` is a genuine, deliberate direct skip (not a
typo): a still-unstarted scheduled task is immediately superseded if a
newer task sharing the same key is registered first, mirroring
`opportunity_ranking`'s identical `evaluated -> superseded` precedent
(ADR-0048 Context).

All six event kinds are named directly by the instruction's own Events
section -- no ADR invention needed (ADR-0048 Context). The instruction's
own six-state lifecycle has no "Failed" branch -- `ResearchExecution
.outcome` (`success`/`failure`), not `ResearchTaskStatus`, carries that
distinction (ADR-0048 Context).
"""

from typing import Literal, get_args

ResearchTaskStatus = Literal[
    "queued",
    "scheduled",
    "running",
    "completed",
    "superseded",
    "archived",
]
ALL_RESEARCH_TASK_STATUSES: frozenset[str] = frozenset(get_args(ResearchTaskStatus))

ResearchTaskEventKind = Literal[
    "ResearchTaskCreated",
    "ResearchTaskScheduled",
    "ResearchTaskStarted",
    "ResearchTaskCompleted",
    "ResearchTaskSuperseded",
    "ResearchTaskArchived",
]
ALL_RESEARCH_TASK_EVENT_KINDS: frozenset[str] = frozenset(
    get_args(ResearchTaskEventKind)
)

ExecutionOutcome = Literal["success", "failure"]
ALL_EXECUTION_OUTCOMES: frozenset[str] = frozenset(get_args(ExecutionOutcome))

_RESEARCH_TASK_TRANSITIONS: dict[str, frozenset[str]] = {
    "queued": frozenset({"scheduled", "archived"}),
    "scheduled": frozenset({"running", "superseded", "archived"}),
    "running": frozenset({"completed", "archived"}),
    "completed": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class ResearchTaskLifecycleError(ValueError):
    """An illegal `ResearchTask` status transition was attempted --
    "nothing may skip stages" (beyond the one disclosed
    `scheduled -> superseded` exception), enforced here, not merely
    documented (mirrors every prior module's identical discipline)."""


def is_valid_research_task_status(value: str) -> bool:
    return value in ALL_RESEARCH_TASK_STATUSES


def assert_legal_research_task_transition(
    current: ResearchTaskStatus, target: ResearchTaskStatus
) -> None:
    if target not in _RESEARCH_TASK_TRANSITIONS[current]:
        raise ResearchTaskLifecycleError(
            f"illegal research-task-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_RESEARCH_TASK_TRANSITIONS[current]) or 'none — terminal'})"
        )
