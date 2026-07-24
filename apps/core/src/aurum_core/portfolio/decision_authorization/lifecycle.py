"""The `Decision` lifecycle state machine (`docs/68` §3/§5.1, ADR-0052).
Extends `risk_governance.lifecycle`'s own priority-ordered branching
resolution one step further -- `evaluated` still forks into two
same-depth siblings (`approved`/`rejected`, mirroring ADR-0051's own
"first genuinely branching lifecycle" precedent exactly), but `approved`
itself now has a genuine successor (`published`) that `RiskReview` never
needed, since Risk renders its own decision as the terminal governance
act while Decision's own "Published" status is what a future Execution
component is actually gated on (ADR-0052 Context: "Execution may
consume only Published Decisions"). A flat monotonic-depth walk still
cannot resolve this status correctly (the `approved`/`rejected` fork
remains), so this module reuses the identical priority-ordered,
most-terminal-first event lookup `risk_governance.lifecycle` established,
extended with one more rung (`published`) between `approved` and
`superseded`/`archived`/`rejected`.

`rejected` is deliberately excluded from ever reaching `superseded` --
identical reasoning and identical exclusion to `RiskReview`'s own
(ADR-0051 Context): a rejection is a deliberate governance judgement,
never quietly swept aside by a later, unrelated re-evaluation.
"""

from typing import Literal, get_args

DecisionStatus = Literal[
    "draft", "evaluated", "approved", "published", "superseded", "rejected", "archived"
]
ALL_DECISION_STATUSES: frozenset[str] = frozenset(get_args(DecisionStatus))

DecisionEventKind = Literal[
    "DecisionCreated",
    "DecisionEvaluated",
    "DecisionApproved",
    "DecisionApprovedWithConditions",
    "DecisionRejected",
    "DecisionPublished",
    "DecisionSuperseded",
    "DecisionArchived",
]
ALL_DECISION_EVENT_KINDS: frozenset[str] = frozenset(get_args(DecisionEventKind))

DecisionOutcome = Literal["approved", "approved_with_conditions", "rejected"]
ALL_DECISION_OUTCOMES: frozenset[str] = frozenset(get_args(DecisionOutcome))

_DECISION_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"evaluated", "archived"}),
    "evaluated": frozenset({"approved", "rejected", "superseded", "archived"}),
    "approved": frozenset({"published", "superseded", "archived"}),
    "published": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}

_EVENT_KIND_STATUS_PRIORITY: tuple[tuple[str, DecisionStatus], ...] = (
    ("DecisionArchived", "archived"),
    ("DecisionSuperseded", "superseded"),
    ("DecisionRejected", "rejected"),
    ("DecisionPublished", "published"),
    ("DecisionApprovedWithConditions", "approved"),
    ("DecisionApproved", "approved"),
    ("DecisionEvaluated", "evaluated"),
)
"""Highest-priority (most terminal) first -- mirrors
`risk_governance.lifecycle._EVENT_KIND_STATUS_PRIORITY` exactly, with
`DecisionPublished` inserted between `superseded`/`rejected` and the two
`approved`-rendering event kinds."""


class DecisionLifecycleError(ValueError):
    """An illegal `Decision` status transition was attempted -- enforced
    here, not merely documented, mirroring every prior module's
    identical discipline since `challenger.lifecycle`."""


def is_valid_decision_status(value: str) -> bool:
    return value in ALL_DECISION_STATUSES


def assert_legal_decision_transition(
    current: DecisionStatus, target: DecisionStatus
) -> None:
    legal_next = _DECISION_TRANSITIONS[current]
    if target not in legal_next:
        if not legal_next:
            raise DecisionLifecycleError(
                f"illegal decision transition: {current!r} is a terminal status, "
                f"no further transition is legal"
            )
        raise DecisionLifecycleError(
            f"illegal decision transition: {current!r} -> {target!r} is not "
            f"permitted (legal next states: {sorted(legal_next)})"
        )


def resolve_decision_status(fired_event_kinds: frozenset[str]) -> DecisionStatus:
    """`docs/68` §5.1. Priority-ordered, most-terminal-first -- a flat
    monotonic-depth walk cannot resolve this status correctly, since
    `evaluated` genuinely forks into `approved`/`rejected` (ADR-0052
    Context, extending ADR-0051's identical precedent)."""
    for event_kind, status in _EVENT_KIND_STATUS_PRIORITY:
        if event_kind in fired_event_kinds:
            return status
    return "draft"
