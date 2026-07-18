"""The strategy lifecycle state machine (`docs/52` §3/§5.1, ADR-0036).
`archived` is reachable from every non-terminal status via the *same*
single `archive_strategy()` operation -- read as the instruction's own
happy-path diagram, not an exhaustive transition enumeration, mirroring
the unbroken precedent every module since Milestone 26 has established.
No shared-target-status ambiguity is introduced -- no other operation
reaches `archived`, avoiding the `research_scheduler.retry()` bug class
by construction (ADR-0028).

`REVISED` is a dual-role event kind: `revisions.create_revision`
advances `candidate` -> `draft` on a strategy's *first* recorded
revision only; every subsequent revision leaves status unchanged
(bookkeeping, exactly like `EVALUATION_RECORDED`/`EVIDENCE_ATTACHED`).
This is why `_STATUS_BY_KIND` below has no `"REVISED"` entry at all --
the conditional status change lives in `revisions.py`/`repository.py`,
not here (ADR-0036 Context).

`StrategyRevision`/`StrategyEvaluation` have no lifecycle of their own
-- see `revisions.py`/`evaluations.py`.
"""

from typing import Literal, get_args

StrategyStatus = Literal[
    "candidate",
    "draft",
    "under_review",
    "validated",
    "promoted",
    "rejected",
    "archived",
]
ALL_STRATEGY_STATUSES: frozenset[str] = frozenset(get_args(StrategyStatus))

EventKind = Literal[
    "CREATED",
    "REVISED",
    "SUBMITTED",
    "VALIDATED",
    "PROMOTED",
    "REJECTED",
    "ARCHIVED",
    "EVALUATION_RECORDED",
    "EVIDENCE_ATTACHED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "candidate": frozenset({"draft", "archived"}),
    "draft": frozenset({"under_review", "archived"}),
    "under_review": frozenset({"validated", "archived"}),
    "validated": frozenset({"promoted", "rejected", "archived"}),
    "promoted": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal strategy-status transition was attempted -- "nothing
    may skip stages," enforced here, not merely documented (mirrors
    every prior module's identical discipline since `challenger.
    lifecycle`)."""


def is_valid_strategy_status(value: str) -> bool:
    return value in ALL_STRATEGY_STATUSES


def assert_legal_transition(current: StrategyStatus, target: StrategyStatus) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal strategy-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
