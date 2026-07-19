"""The Edge lifecycle state machine (`docs/62` §3.1/§5.1, ADR-0046).
`retired` is reachable from every non-terminal status via the *same*
single `retire_edge()` operation -- read as a happy-path diagram, not
an exhaustive transition enumeration, mirroring every prior module's
identical discipline since Milestone 26. Unlike Milestone 40-43's own
`archived` terminal, `retired` is not an ADR-invented catch-all -- it
is the instruction's own named terminal state, filling the identical
structural role (ADR-0046 Context).

All nine event kinds are named directly by the instruction's own
Events section -- the first fully-specified Events list since Milestone
39, needing no ADR invention (ADR-0046 Context).
"""

from typing import Literal, get_args

EdgeStatus = Literal[
    "candidate",
    "validated",
    "active",
    "monitoring",
    "weakening",
    "under_review",
    "retired",
]
ALL_EDGE_STATUSES: frozenset[str] = frozenset(get_args(EdgeStatus))

EdgeEventKind = Literal[
    "EdgeRegistered",
    "EdgeValidated",
    "EdgeActivated",
    "EdgeMonitoringStarted",
    "EdgeWeakeningDetected",
    "EdgeReviewStarted",
    "EdgeRetired",
    "EdgeHealthUpdated",
    "EdgeEvidenceAdded",
]
ALL_EDGE_EVENT_KINDS: frozenset[str] = frozenset(get_args(EdgeEventKind))

_EDGE_TRANSITIONS: dict[str, frozenset[str]] = {
    "candidate": frozenset({"validated", "retired"}),
    "validated": frozenset({"active", "retired"}),
    "active": frozenset({"monitoring", "retired"}),
    "monitoring": frozenset({"weakening", "retired"}),
    "weakening": frozenset({"under_review", "retired"}),
    "under_review": frozenset({"retired"}),
    "retired": frozenset(),
}


class EdgeLifecycleError(ValueError):
    """An illegal `Edge` status transition was attempted -- "nothing
    may skip stages," enforced here, not merely documented (mirrors
    every prior module's identical discipline)."""


def is_valid_edge_status(value: str) -> bool:
    return value in ALL_EDGE_STATUSES


def assert_legal_edge_transition(current: EdgeStatus, target: EdgeStatus) -> None:
    if target not in _EDGE_TRANSITIONS[current]:
        raise EdgeLifecycleError(
            f"illegal edge-status transition: {current!r} -> {target!r} is not "
            f"permitted (legal next states: "
            f"{sorted(_EDGE_TRANSITIONS[current]) or 'none — terminal'})"
        )
