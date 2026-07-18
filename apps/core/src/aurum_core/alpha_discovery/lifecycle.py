"""The alpha candidate lifecycle state machine (`docs/53` §3/§5.1,
ADR-0037). `archived` is reachable from every non-terminal status via
the *same* single `archive_alpha()` operation -- read as the
instruction's own happy-path diagram, not an exhaustive transition
enumeration, mirroring the unbroken precedent every module since
Milestone 26 has established. No shared-target-status ambiguity is
introduced -- no other operation reaches `archived`, avoiding the
`research_scheduler.retry()` bug class by construction (ADR-0028).

Unlike `strategy_evolution.REVISED` (which had to serve a dual role
because no separate event existed for `candidate -> draft`), every
status here has its own dedicated event kind, including `REVIEWED` for
`discovered -> candidate` -- no conditional/dual-role logic is needed
in `repository.assemble_candidate` (ADR-0037 Context).

`AlphaEvidence`/`AlphaAssessment` have no lifecycle of their own -- see
`evidence.py`/`assessments.py`.
"""

from typing import Literal, get_args

AlphaStatus = Literal[
    "discovered",
    "candidate",
    "under_review",
    "validated",
    "approved",
    "rejected",
    "archived",
]
ALL_ALPHA_STATUSES: frozenset[str] = frozenset(get_args(AlphaStatus))

EventKind = Literal[
    "DISCOVERED",
    "REVIEWED",
    "SUBMITTED",
    "VALIDATED",
    "APPROVED",
    "REJECTED",
    "ARCHIVED",
    "ASSESSMENT_RECORDED",
    "EVIDENCE_ATTACHED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "discovered": frozenset({"candidate", "archived"}),
    "candidate": frozenset({"under_review", "archived"}),
    "under_review": frozenset({"validated", "archived"}),
    "validated": frozenset({"approved", "rejected", "archived"}),
    "approved": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal alpha-status transition was attempted -- "nothing may
    skip stages," enforced here, not merely documented (mirrors every
    prior module's identical discipline since `challenger.lifecycle`)."""


def is_valid_alpha_status(value: str) -> bool:
    return value in ALL_ALPHA_STATUSES


def assert_legal_transition(current: AlphaStatus, target: AlphaStatus) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal alpha-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
