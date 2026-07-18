"""The observation lifecycle state machine (`docs/49` §3/§5.1, ADR-0033).
No research-domain vocabulary exists here at all -- the same resolution
`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_
engine` already gave for their own domain requirements. Review is
required before a verdict: `observed` cannot reach `accepted`/
`rejected` directly, mirroring `validation_evidence_engine`'s own
`pending`->`running`->{`passed`,`failed`} shape. `archived` is
reachable from every non-terminal status via the *same* single
`archive_observation()` operation, mirroring every prior module's
universal-terminal precedent.
"""

from typing import Literal, get_args

ObservationStatus = Literal["observed", "reviewed", "accepted", "rejected", "archived"]
ALL_OBSERVATION_STATUSES: frozenset[str] = frozenset(get_args(ObservationStatus))

EventKind = Literal[
    "OBSERVED",
    "REVIEWED",
    "ACCEPTED",
    "REJECTED",
    "EVIDENCE_ASSOCIATED",
    "ARCHIVED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "observed": frozenset({"reviewed", "archived"}),
    "reviewed": frozenset({"accepted", "rejected", "archived"}),
    "accepted": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal observation-status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors `challenger.lifecycle`/`discovery.lifecycle`/
    `research_scheduler.vocabulary`/`relationship_discovery.lifecycle`/
    `hypothesis_engine.lifecycle`/`validation_evidence_engine.
    lifecycle`/`monte_carlo_scenario_engine.lifecycle`'s identical
    discipline)."""


def is_valid_observation_status(value: str) -> bool:
    return value in ALL_OBSERVATION_STATUSES


def assert_legal_transition(
    current: ObservationStatus, target: ObservationStatus
) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal observation-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
