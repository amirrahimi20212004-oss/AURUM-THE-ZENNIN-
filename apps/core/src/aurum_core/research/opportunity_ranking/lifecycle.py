"""The Opportunity lifecycle state machine (`docs/63` §3.1/§5.1, ADR-0047).
`archived` is reachable from every non-terminal status via the *same*
single `archive_opportunity()` operation -- read as a happy-path
diagram, not an exhaustive transition enumeration, mirroring every prior
module's identical discipline since Milestone 26. `evaluated ->
superseded` is a genuine, deliberate direct skip (not a typo): a still-
unranked opportunity is immediately superseded if a newer opportunity
for the same edge is evaluated first (ADR-0047 Context) -- "monotonic"
has never meant "must visit every status," only "never regresses."

All five event kinds are named directly by the instruction's own Events
section -- no ADR invention needed (ADR-0047 Context).
"""

from typing import Literal, get_args

OpportunityStatus = Literal[
    "pending",
    "evaluated",
    "ranked",
    "superseded",
    "archived",
]
ALL_OPPORTUNITY_STATUSES: frozenset[str] = frozenset(get_args(OpportunityStatus))

OpportunityEventKind = Literal[
    "OpportunityCreated",
    "OpportunityEvaluated",
    "OpportunityRanked",
    "OpportunitySuperseded",
    "OpportunityArchived",
]
ALL_OPPORTUNITY_EVENT_KINDS: frozenset[str] = frozenset(get_args(OpportunityEventKind))

_OPPORTUNITY_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"evaluated", "archived"}),
    "evaluated": frozenset({"ranked", "superseded", "archived"}),
    "ranked": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class OpportunityRankingError(ValueError):
    """An illegal `Opportunity` status transition was attempted -- "nothing
    may skip stages" (beyond the one disclosed `evaluated -> superseded`
    exception), enforced here, not merely documented (mirrors every
    prior module's identical discipline)."""


def is_valid_opportunity_status(value: str) -> bool:
    return value in ALL_OPPORTUNITY_STATUSES


def assert_legal_opportunity_transition(
    current: OpportunityStatus, target: OpportunityStatus
) -> None:
    if target not in _OPPORTUNITY_TRANSITIONS[current]:
        raise OpportunityRankingError(
            f"illegal opportunity-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_OPPORTUNITY_TRANSITIONS[current]) or 'none — terminal'})"
        )
