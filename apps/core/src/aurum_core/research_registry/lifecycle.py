"""The experiment lifecycle state machine (`docs/51` §3/§5.1, ADR-0035).
`archived` is reachable from every non-terminal status via the *same*
single `archive_experiment()` operation -- read as the instruction's own
happy-path diagram, not an exhaustive transition enumeration, mirroring
the unbroken precedent every module since Milestone 26 has established
(`research_scheduler.cancel`, `relationship_discovery`/
`market_universe.retire_relationship`, `hypothesis_engine`/
`validation_evidence_engine`/`monte_carlo_scenario_engine`/
`behavioural_finance.archive_*`). No shared-target-status ambiguity is
introduced -- no other operation reaches `archived`, avoiding the
`research_scheduler.retry()` bug class by construction (ADR-0028).

`ExperimentResult` has no lifecycle of its own -- see `results.py`.
"""

from typing import Literal, get_args

ExperimentStatus = Literal[
    "created", "running", "completed", "reviewed", "approved", "rejected", "archived"
]
ALL_EXPERIMENT_STATUSES: frozenset[str] = frozenset(get_args(ExperimentStatus))

EventKind = Literal[
    "CREATED",
    "STARTED",
    "COMPLETED",
    "REVIEWED",
    "APPROVED",
    "REJECTED",
    "ARCHIVED",
    "RESULT_RECORDED",
    "EVIDENCE_ATTACHED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "created": frozenset({"running", "archived"}),
    "running": frozenset({"completed", "archived"}),
    "completed": frozenset({"reviewed", "archived"}),
    "reviewed": frozenset({"approved", "rejected", "archived"}),
    "approved": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal experiment-status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors `challenger.lifecycle`/`discovery.lifecycle`/
    `research_scheduler.vocabulary`/`relationship_discovery.lifecycle`/
    `hypothesis_engine.lifecycle`/`validation_evidence_engine.
    lifecycle`/`monte_carlo_scenario_engine.lifecycle`/
    `behavioural_finance.lifecycle`/`market_universe.lifecycle`'s
    identical discipline)."""


def is_valid_experiment_status(value: str) -> bool:
    return value in ALL_EXPERIMENT_STATUSES


def assert_legal_transition(
    current: ExperimentStatus, target: ExperimentStatus
) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal experiment-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
