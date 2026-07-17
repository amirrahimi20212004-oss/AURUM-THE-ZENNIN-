"""Domain events (`docs/48` §3.5) -- `SimulationStarted`,
`SimulationCompleted`, `SimulationFailed`, `ScenarioRegistered`,
`ScenarioArchived`, `RiskMetricsCalculated` are real, importable
dataclasses, not just string labels in a log. `CREATED` (simulations)
and `UPDATED` (scenarios) are additive, disclosed event kinds
(ADR-0032 Decision) -- neither gets a named dataclass, mirroring every
other module's own additive-event precedent. Two entirely separate
sets of append-only primitives exist here -- simulations and scenarios
never share an event log.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.monte_carlo_scenario_engine.db import session_scope
from aurum_core.monte_carlo_scenario_engine.lifecycle import (
    ALL_SCENARIO_EVENT_KINDS,
    ALL_SIMULATION_EVENT_KINDS,
    ScenarioEventKind,
    SimulationEventKind,
)
from aurum_core.monte_carlo_scenario_engine.models import (
    ScenarioEventRow,
    SimulationEventRow,
)


def record_event(
    *,
    simulation_id: str,
    kind: SimulationEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_SIMULATION_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_SIMULATION_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            SimulationEventRow(
                simulation_id=simulation_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_simulation(simulation_id: str) -> tuple[SimulationEventRow, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(SimulationEventRow)
                .where(SimulationEventRow.simulation_id == simulation_id)
                .order_by(SimulationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


def record_scenario_event(
    *,
    scenario_id: str,
    kind: ScenarioEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_SCENARIO_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_SCENARIO_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            ScenarioEventRow(
                scenario_id=scenario_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_scenario(scenario_id: str) -> tuple[ScenarioEventRow, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ScenarioEventRow)
                .where(ScenarioEventRow.scenario_id == scenario_id)
                .order_by(ScenarioEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class SimulationStarted:
    simulation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class SimulationCompleted:
    simulation_id: str
    best_outcome: str
    median_outcome: str
    mean_outcome: str
    standard_deviation: str
    worst_drawdown: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class SimulationFailed:
    simulation_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskMetricsCalculated:
    simulation_id: str
    value_at_risk: str
    conditional_value_at_risk: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ScenarioRegistered:
    scenario_id: str
    name: str
    scenario_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ScenarioArchived:
    scenario_id: str
    reason: str
    at: datetime
