"""The `ValidationStudy` lifecycle state machine (`docs/69` §3/§5.1,
ADR-0053). Extends `portfolio.decision_authorization.lifecycle`'s own
priority-ordered branching resolution one step further -- `evaluated`
forks into *three* same-depth siblings (`validated`/
`conditionally_validated`/`rejected`), the first genuinely three-way
branch in this arc (`risk_governance`/`decision_authorization` each
forked two ways). A flat monotonic-depth walk cannot resolve this
status, so this module reuses the identical priority-ordered,
most-terminal-first event lookup those two modules established.

`expired` is a genuinely new status shape this milestone introduces:
unlike every prior terminal-adjacent status in this arc, it reflects
*temporal staleness*, not a fresh governance judgement -- `outcome`
(the original scientific verdict: `validated`/`conditionally_validated`/
`rejected`) is fixed at creation and never rewritten, exactly like
`Decision.outcome`; `expire_validation_study` only ever advances
*status*, via its own dedicated event, never touching the immutable
`ValidationStudyRow.outcome` column. A study that scientifically
`rejected` two years ago is still, historically, `"rejected"` -- it is
never retroactively relabelled `"expired"` even once its own evidence
window has gone stale (ADR-0053 Context).
"""

from typing import Literal, get_args

ValidationStatus = Literal[
    "draft",
    "evaluated",
    "validated",
    "conditionally_validated",
    "rejected",
    "expired",
    "superseded",
    "archived",
]
ALL_VALIDATION_STATUSES: frozenset[str] = frozenset(get_args(ValidationStatus))

ValidationEventKind = Literal[
    "ValidationCreated",
    "ValidationCompleted",
    "ValidationPassed",
    "ValidationConditionallyPassed",
    "ValidationRejected",
    "ValidationExpired",
    "ValidationSuperseded",
    "ValidationArchived",
]
ALL_VALIDATION_EVENT_KINDS: frozenset[str] = frozenset(get_args(ValidationEventKind))

ValidationOutcome = Literal["validated", "conditionally_validated", "rejected"]
"""Fixed at creation time, on `ValidationStudyRow.outcome` -- the
original scientific verdict. Deliberately *not* four-valued (no
`"expired"` member here) -- `docs/69` §3.3, ADR-0053 Context: expiry is
a status a study transitions *into* later, never an outcome rendered at
validation time."""
ALL_VALIDATION_OUTCOMES: frozenset[str] = frozenset(get_args(ValidationOutcome))

_VALIDATION_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"evaluated", "archived"}),
    "evaluated": frozenset(
        {"validated", "conditionally_validated", "rejected", "superseded", "archived"}
    ),
    "validated": frozenset({"expired", "superseded", "archived"}),
    "conditionally_validated": frozenset({"expired", "superseded", "archived"}),
    "rejected": frozenset({"archived"}),
    "expired": frozenset({"archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}

_EVENT_KIND_STATUS_PRIORITY: tuple[tuple[str, ValidationStatus], ...] = (
    ("ValidationArchived", "archived"),
    ("ValidationSuperseded", "superseded"),
    ("ValidationExpired", "expired"),
    ("ValidationRejected", "rejected"),
    ("ValidationConditionallyPassed", "conditionally_validated"),
    ("ValidationPassed", "validated"),
    ("ValidationCompleted", "evaluated"),
)
"""Highest-priority (most terminal) first -- mirrors `risk_governance
.lifecycle`/`decision_authorization.lifecycle`'s identical precedent,
extended with `ValidationExpired` sitting between the three-way
`evaluated` fork and `superseded`/`archived`."""


class ValidationLifecycleError(ValueError):
    """An illegal `ValidationStudy` status transition was attempted --
    enforced here, not merely documented, mirroring every prior
    module's identical discipline since `challenger.lifecycle`."""


def is_valid_validation_status(value: str) -> bool:
    return value in ALL_VALIDATION_STATUSES


def assert_legal_validation_transition(
    current: ValidationStatus, target: ValidationStatus
) -> None:
    legal_next = _VALIDATION_TRANSITIONS[current]
    if target not in legal_next:
        if not legal_next:
            raise ValidationLifecycleError(
                f"illegal validation transition: {current!r} is a terminal status, "
                f"no further transition is legal"
            )
        raise ValidationLifecycleError(
            f"illegal validation transition: {current!r} -> {target!r} is not "
            f"permitted (legal next states: {sorted(legal_next)})"
        )


def resolve_validation_status(fired_event_kinds: frozenset[str]) -> ValidationStatus:
    """`docs/69` §5.1. Priority-ordered, most-terminal-first -- a flat
    monotonic-depth walk cannot resolve this status correctly, since
    `evaluated` genuinely forks three ways (ADR-0053 Context)."""
    for event_kind, status in _EVENT_KIND_STATUS_PRIORITY:
        if event_kind in fired_event_kinds:
            return status
    return "draft"
