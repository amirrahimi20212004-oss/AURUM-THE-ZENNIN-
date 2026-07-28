"""The `DailyPlan` lifecycle state machine (`docs/71` §3, ADR-0055).
Five states, a **linear chain with forward skips**, not a fork -- the
instruction's own diagram (`DRAFT -> GENERATED -> PUBLISHED ->
SUPERSEDED -> ARCHIVED`) never branches, unlike `RiskReview`'s/
`Decision`'s own genuinely-forking `evaluated -> {approved, rejected}`
precedent (ADR-0051/ADR-0052 Context). `generated -> superseded` is a
legal direct skip (a plan can be regenerated, superseding an unpublished
one, before ever reaching `published`) -- mirrors `opportunity_ranking`'s
/`edge_lifecycle`'s own established "skip a middle status" precedent.
`archived` is reachable from every non-terminal status via one universal
escape hatch, mirroring `archive_task`/`archive_opportunity`/
`retire_edge`'s identical convention.

**Operator acknowledgement is deliberately not a sixth status.** The
instruction lists "Operator acknowledgement" under the Timeline's own
audit requirements, not under the five-state Plan Lifecycle diagram --
mirrors `ValidationStudy`'s own "outcome fixed, `expired` is a status
but a violation/condition is not" precedent (ADR-0053 Context):
acknowledging a plan is a fact an operator recorded, not a governance
transition, so it is tracked purely as an event (`DailyPlanAcknowledged`)
alongside `WatchlistPriorityChanged`/`DailyPlanningEvidenceRecorded`,
none of which ever appear in the status-priority table below.
"""

from typing import Literal, get_args

DailyPlanStatus = Literal["draft", "generated", "published", "superseded", "archived"]
ALL_DAILY_PLAN_STATUSES: frozenset[str] = frozenset(get_args(DailyPlanStatus))

DailyPlanEventKind = Literal[
    "DailyPlanCreated",
    "DailyPlanGenerated",
    "DailyPlanPublished",
    "DailyPlanSuperseded",
    "DailyPlanArchived",
    "DailyPlanAcknowledged",
    "WatchlistPriorityChanged",
    "DailyPlanningEvidenceRecorded",
]
ALL_DAILY_PLAN_EVENT_KINDS: frozenset[str] = frozenset(get_args(DailyPlanEventKind))
"""The last three kinds are purely informational for `DailyPlanningTimeline`
reconstruction -- they never appear in `_EVENT_KIND_STATUS_PRIORITY`
below and never change `DailyPlan.status`."""

_DAILY_PLAN_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"generated", "archived"}),
    "generated": frozenset({"published", "superseded", "archived"}),
    "published": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}

_EVENT_KIND_STATUS_PRIORITY: tuple[tuple[str, DailyPlanStatus], ...] = (
    ("DailyPlanArchived", "archived"),
    ("DailyPlanSuperseded", "superseded"),
    ("DailyPlanPublished", "published"),
    ("DailyPlanGenerated", "generated"),
)
"""Highest-priority (most terminal) first -- mirrors every branching
lifecycle's own resolution shape (`risk_governance`/`decision_authorization`
/`validation_science`) even though this particular chain never forks,
for uniformity with the rest of the codebase's own convention."""


class DailyPlanLifecycleError(ValueError):
    """An illegal `DailyPlan` status transition was attempted -- enforced
    here, not merely documented, mirroring every prior module's identical
    discipline since `challenger.lifecycle`."""


def is_valid_daily_plan_status(value: str) -> bool:
    return value in ALL_DAILY_PLAN_STATUSES


def assert_legal_daily_plan_transition(
    current: DailyPlanStatus, target: DailyPlanStatus
) -> None:
    legal_next = _DAILY_PLAN_TRANSITIONS[current]
    if target not in legal_next:
        if not legal_next:
            raise DailyPlanLifecycleError(
                f"illegal daily plan transition: {current!r} is a terminal "
                f"status, no further transition is legal"
            )
        raise DailyPlanLifecycleError(
            f"illegal daily plan transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: {sorted(legal_next)})"
        )


def resolve_daily_plan_status(fired_event_kinds: frozenset[str]) -> DailyPlanStatus:
    """`docs/71` §3. Priority-ordered, most-terminal-first."""
    for event_kind, status in _EVENT_KIND_STATUS_PRIORITY:
        if event_kind in fired_event_kinds:
            return status
    return "draft"
