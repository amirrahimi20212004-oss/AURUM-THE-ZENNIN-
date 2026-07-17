"""Closed vocabularies and the two independent state machines this
module owns (`docs/48` §3/§5.1/§5.2, ADR-0032) -- **Simulation** and
**Scenario** are two distinct entities, never sharing an identity space
or an event log; each gets its own status/event-kind vocabulary and its
own legal-transition table. `SimulationType` doubles as `ScenarioType`
(a registered Scenario is, in substance, a named reusable preset of one
of the same seven simulation approaches -- ADR-0032 Context). No
research-domain vocabulary exists here at all -- a simulation's implicit
domain is already carried by whatever hypothesis its
`related_hypothesis_id` points at.
"""

from typing import Literal, get_args

SimulationType = Literal[
    "monte_carlo",
    "historical_scenario_replay",
    "volatility_shock",
    "correlation_breakdown",
    "liquidity_stress",
    "gap_risk",
    "custom_scenario",
]
ALL_SIMULATION_TYPES: frozenset[str] = frozenset(get_args(SimulationType))

ScenarioType = SimulationType
ALL_SCENARIO_TYPES: frozenset[str] = ALL_SIMULATION_TYPES

SimulationStatus = Literal["pending", "running", "completed", "failed", "archived"]
ALL_SIMULATION_STATUSES: frozenset[str] = frozenset(get_args(SimulationStatus))

ScenarioStatus = Literal["active", "archived"]
ALL_SCENARIO_STATUSES: frozenset[str] = frozenset(get_args(ScenarioStatus))

SimulationEventKind = Literal[
    "CREATED",
    "STARTED",
    "COMPLETED",
    "FAILED",
    "RISK_METRICS_CALCULATED",
    "ARCHIVED",
]
ALL_SIMULATION_EVENT_KINDS: frozenset[str] = frozenset(get_args(SimulationEventKind))

ScenarioEventKind = Literal["REGISTERED", "UPDATED", "ARCHIVED"]
ALL_SCENARIO_EVENT_KINDS: frozenset[str] = frozenset(get_args(ScenarioEventKind))

_SIMULATION_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "archived"}),
    "running": frozenset({"completed", "failed", "archived"}),
    "completed": frozenset({"archived"}),
    "failed": frozenset({"archived"}),
    "archived": frozenset(),
}

_SCENARIO_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "active": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal status transition (simulation or scenario) was
    attempted -- "nothing may skip stages," enforced here, not merely
    documented (mirrors `challenger.lifecycle`/`discovery.lifecycle`/
    `research_scheduler.vocabulary`/`relationship_discovery.lifecycle`/
    `hypothesis_engine.lifecycle`/`validation_evidence_engine.
    lifecycle`'s identical discipline)."""


def is_valid_simulation_type(value: str) -> bool:
    return value in ALL_SIMULATION_TYPES


def is_valid_scenario_type(value: str) -> bool:
    return value in ALL_SCENARIO_TYPES


def assert_legal_simulation_transition(
    current: SimulationStatus, target: SimulationStatus
) -> None:
    if target not in _SIMULATION_LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal simulation-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_SIMULATION_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )


def assert_legal_scenario_transition(
    current: ScenarioStatus, target: ScenarioStatus
) -> None:
    if target not in _SCENARIO_LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal scenario-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_SCENARIO_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
