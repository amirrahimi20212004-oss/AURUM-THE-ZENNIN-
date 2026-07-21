"""The Explanation lifecycle state machine (`docs/65` §3/§5.1, ADR-0049).
`archived` is reachable from every non-terminal status via the *same*
single `archive_explanation()` operation -- read as a happy-path
diagram, not an exhaustive transition enumeration, mirroring every prior
module's identical discipline since Milestone 26. `generated ->
superseded` is a genuine, deliberate direct skip (not a typo): a still-
unpublished explanation is immediately superseded if a newer generation
for the same target arrives first (ADR-0049 Context) -- "monotonic" has
never meant "must visit every status," only "never regresses."

All four event kinds are named directly by the instruction's own Events
section -- no ADR invention needed (ADR-0049 Context).

`ExplanationTargetType` (three supported targets) and
`ExplanationSectionType` (seven supported sections, `summary`
mandatory) are both closed vocabularies, structurally validated here
rather than merely documented -- unlike `KNOWN_TASK_TYPES`/
`KNOWN_RANKING_INPUTS`, the instruction names no "future target type"
or "future section type" extensibility requirement for either.
"""

from typing import Literal, get_args

ExplanationStatus = Literal["generated", "published", "superseded", "archived"]
ALL_EXPLANATION_STATUSES: frozenset[str] = frozenset(get_args(ExplanationStatus))

ExplanationEventKind = Literal[
    "ExplanationGenerated",
    "ExplanationPublished",
    "ExplanationSuperseded",
    "ExplanationArchived",
]
ALL_EXPLANATION_EVENT_KINDS: frozenset[str] = frozenset(get_args(ExplanationEventKind))

ExplanationTargetType = Literal["edge", "opportunity", "research_task"]
ALL_EXPLANATION_TARGET_TYPES: frozenset[str] = frozenset(
    get_args(ExplanationTargetType)
)

ExplanationSectionType = Literal[
    "summary",
    "evidence",
    "health",
    "ranking",
    "scheduling",
    "historical_changes",
    "confidence",
]
ALL_EXPLANATION_SECTION_TYPES: frozenset[str] = frozenset(
    get_args(ExplanationSectionType)
)

_EXPLANATION_TRANSITIONS: dict[str, frozenset[str]] = {
    "generated": frozenset({"published", "superseded", "archived"}),
    "published": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class ExplanationLifecycleError(ValueError):
    """An illegal `Explanation` status transition was attempted --
    "nothing may skip stages" (beyond the one disclosed `generated ->
    superseded` exception), enforced here, not merely documented
    (mirrors every prior module's identical discipline)."""


def is_valid_explanation_status(value: str) -> bool:
    return value in ALL_EXPLANATION_STATUSES


def is_valid_explanation_target_type(value: str) -> bool:
    return value in ALL_EXPLANATION_TARGET_TYPES


def is_valid_explanation_section_type(value: str) -> bool:
    return value in ALL_EXPLANATION_SECTION_TYPES


def assert_legal_explanation_transition(
    current: ExplanationStatus, target: ExplanationStatus
) -> None:
    if target not in _EXPLANATION_TRANSITIONS[current]:
        raise ExplanationLifecycleError(
            f"illegal explanation-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_EXPLANATION_TRANSITIONS[current]) or 'none — terminal'})"
        )
