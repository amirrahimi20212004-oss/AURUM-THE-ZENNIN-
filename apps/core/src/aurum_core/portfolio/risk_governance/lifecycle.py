"""The RiskReview lifecycle state machine (`docs/67` §3/§5.1, ADR-0051).
`archived` is reachable from every non-terminal status via the *same*
single `archive_risk_review()` operation -- read as a happy-path
diagram, not an exhaustive transition enumeration, mirroring every
prior module's identical discipline since Milestone 26.

**The first genuinely branching lifecycle in this arc.** Every prior
milestone's own lifecycle was strictly linear (plus the universal
archive escape hatch and, since Milestone 45, one disclosed "skip one
step" shortcut) -- status derivation could always take the single
highest-index event across the whole history. Here, `evaluated` forks
into two mutually exclusive terminal-ish branches (`approved` via
`RiskApproved`/`RiskApprovedWithWarnings`, or `rejected` via
`RiskRejected`), exactly matching the instruction's own two literal
lifecycle diagrams. `superseded` is reachable only from `evaluated`
(a still-undecided review superseded by a newer one, mirroring every
prior milestone's identical "skip one step" precedent) and from
`approved` (the instruction's own first diagram) -- **deliberately
never from `rejected`** (the instruction's own second diagram draws
`rejected -> archived` only, no `rejected -> superseded` arrow): once
rejected, a review stays rejected until explicitly archived, never
silently superseded by a later attempt (ADR-0051 Context) -- a
rejection is a deliberate governance judgement, not a stale draft to
be quietly swept aside.

`RiskReviewCreated`/`RiskReviewCompleted`/`RiskApproved`/
`RiskApprovedWithWarnings`/`RiskRejected`/`RiskViolationRecorded`/
`ConstraintEvaluated` are named directly by the instruction's own
Events section; `RiskReviewSuperseded`/`RiskReviewArchived` are two
ADR-added events filling the instruction's own undrawn-but-required
gaps (the lifecycle diagrams themselves require both `superseded` and
`archived` transitions, but neither has a named firing event) --
mirrors every prior milestone's identical "universal archive needs its
own event" precedent, extended once more here for `superseded` since,
unlike Milestones 46-48, this instruction's own Events list omits it
too.
"""

from typing import Literal, get_args

RiskReviewStatus = Literal[
    "draft",
    "evaluated",
    "approved",
    "rejected",
    "superseded",
    "archived",
]
ALL_RISK_REVIEW_STATUSES: frozenset[str] = frozenset(get_args(RiskReviewStatus))

RiskReviewEventKind = Literal[
    "RiskReviewCreated",
    "RiskReviewCompleted",
    "ConstraintEvaluated",
    "RiskViolationRecorded",
    "RiskApproved",
    "RiskApprovedWithWarnings",
    "RiskRejected",
    "RiskReviewSuperseded",
    "RiskReviewArchived",
]
ALL_RISK_REVIEW_EVENT_KINDS: frozenset[str] = frozenset(get_args(RiskReviewEventKind))

RiskGovernanceOutcome = Literal["approved", "approved_with_warnings", "rejected"]
ALL_RISK_GOVERNANCE_OUTCOMES: frozenset[str] = frozenset(
    get_args(RiskGovernanceOutcome)
)

_RISK_REVIEW_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"evaluated", "archived"}),
    "evaluated": frozenset({"approved", "rejected", "superseded", "archived"}),
    "approved": frozenset({"superseded", "archived"}),
    "rejected": frozenset({"archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}

# Status derivation priority, highest-priority (most terminal) first --
# a disclosed generalization of the "monotonic index, take the max"
# technique to this milestone's own branching lifecycle: `approved` and
# `rejected` sit at the identical "depth" (both reachable only from
# `evaluated`), so a flat integer index cannot distinguish them. Instead,
# `assemble_risk_review` walks this list top-down and returns the first
# status whose event kind is present -- structurally equivalent to a
# monotonic index for every linear segment, with an explicit priority
# order resolving the one genuine fork (ADR-0051 Context).
_EVENT_KIND_STATUS_PRIORITY: tuple[tuple[str, RiskReviewStatus], ...] = (
    ("RiskReviewArchived", "archived"),
    ("RiskReviewSuperseded", "superseded"),
    ("RiskRejected", "rejected"),
    ("RiskApprovedWithWarnings", "approved"),
    ("RiskApproved", "approved"),
    ("RiskReviewCompleted", "evaluated"),
)


class RiskReviewLifecycleError(ValueError):
    """An illegal `RiskReview` status transition was attempted --
    "nothing may skip stages" (beyond the disclosed `evaluated ->
    superseded` exception), enforced here, not merely documented
    (mirrors every prior module's identical discipline)."""


def is_valid_risk_review_status(value: str) -> bool:
    return value in ALL_RISK_REVIEW_STATUSES


def assert_legal_risk_review_transition(
    current: RiskReviewStatus, target: RiskReviewStatus
) -> None:
    if target not in _RISK_REVIEW_TRANSITIONS[current]:
        raise RiskReviewLifecycleError(
            f"illegal risk-review-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_RISK_REVIEW_TRANSITIONS[current]) or 'none — terminal'})"
        )


def resolve_risk_review_status(fired_event_kinds: frozenset[str]) -> RiskReviewStatus:
    """`docs/67` §5.1. Walks `_EVENT_KIND_STATUS_PRIORITY` highest-
    priority first, returning the first status whose event kind fired.
    Defaults to `"draft"` (index 0, reached by the row's own existence,
    no event required to reach it -- mirrors every prior milestone's
    identical "first status is a default, not an event" precedent)."""
    for event_kind, status in _EVENT_KIND_STATUS_PRIORITY:
        if event_kind in fired_event_kinds:
            return status
    return "draft"
