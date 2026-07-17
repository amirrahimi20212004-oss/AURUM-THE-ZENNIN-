"""The assembled `Simulation`/`Scenario` read models (`docs/48` §4.5) --
mirrors every other module's "immutable row + fields resolved fresh
from the event log" assembly exactly. Every derived field is
recomputed from the corresponding `*_events` table at read time --
never cached, never a mutable column (P-06). Two entirely separate
persistence surfaces live here -- simulations and scenarios never share
an identity space or a query.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.monte_carlo_scenario_engine.db import session_scope
from aurum_core.monte_carlo_scenario_engine.events import (
    list_events_for_scenario,
    list_events_for_simulation,
)
from aurum_core.monte_carlo_scenario_engine.lifecycle import (
    ScenarioStatus,
    ScenarioType,
    SimulationStatus,
    SimulationType,
    is_valid_scenario_type,
    is_valid_simulation_type,
)
from aurum_core.monte_carlo_scenario_engine.models import (
    ScenarioRow,
    SimulationRow,
)

_SIMULATION_STATUS_BY_KIND: dict[str, SimulationStatus] = {
    "CREATED": "pending",
    "STARTED": "running",
    "COMPLETED": "completed",
    "FAILED": "failed",
    "ARCHIVED": "archived",
}
"""`RISK_METRICS_CALCULATED` is deliberately absent -- it never changes
status (ADR-0032 Decision)."""

_SCENARIO_STATUS_BY_KIND: dict[str, ScenarioStatus] = {
    "REGISTERED": "active",
    "ARCHIVED": "archived",
}
"""`UPDATED` is deliberately absent -- it never changes status."""


class DuplicateSimulationError(ValueError):
    """Raised when `insert_simulation` is asked to create a
    `simulation_id` that already exists -- mirrors
    `validation_evidence_engine.DuplicateValidationError`'s identical
    discipline."""


class DuplicateScenarioError(ValueError):
    """Raised when `insert_scenario` is asked to create a
    `scenario_id` that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Simulation:
    simulation_id: str
    related_hypothesis_id: str
    related_scenario_id: str | None
    simulation_type: SimulationType
    status: SimulationStatus
    num_iterations: int
    random_seed: int
    confidence_level: Decimal
    worst_drawdown: Decimal | None
    best_outcome: Decimal | None
    median_outcome: Decimal | None
    mean_outcome: Decimal | None
    standard_deviation: Decimal | None
    value_at_risk: Decimal | None
    conditional_value_at_risk: Decimal | None
    created_at: datetime
    simulation_timestamp: datetime
    notes: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Scenario:
    scenario_id: str
    name: str
    description: str
    scenario_type: ScenarioType
    parameters: dict[str, str]
    created_at: datetime
    status: ScenarioStatus


def insert_simulation(
    *,
    simulation_id: str,
    related_hypothesis_id: str,
    simulation_type: SimulationType,
    num_iterations: int,
    random_seed: int,
    confidence_level: Decimal,
    created_at: datetime,
    related_scenario_id: str | None = None,
    notes: str | None = None,
) -> None:
    if not simulation_id.strip():
        raise ValueError("simulation_id must be a non-empty string")
    if not related_hypothesis_id.strip():
        raise ValueError("related_hypothesis_id must be a non-empty string")
    if not is_valid_simulation_type(simulation_type):
        raise ValueError(f"unknown simulation_type {simulation_type!r}")
    if num_iterations < 1:
        raise ValueError(f"num_iterations must be >= 1, got {num_iterations}")
    if not (Decimal("0") < confidence_level < Decimal("1")):
        raise ValueError(
            f"confidence_level must be within (0, 1), got {confidence_level}"
        )
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(SimulationRow, simulation_id) is not None:
            raise DuplicateSimulationError(
                f"simulation_id {simulation_id!r} already exists"
            )
        session.add(
            SimulationRow(
                simulation_id=simulation_id,
                related_hypothesis_id=related_hypothesis_id,
                related_scenario_id=related_scenario_id,
                simulation_type=simulation_type,
                num_iterations=num_iterations,
                random_seed=random_seed,
                confidence_level=str(confidence_level),
                created_at=created_at,
                notes=notes,
            )
        )


def get_simulation_row(simulation_id: str) -> SimulationRow | None:
    with session_scope() as session:
        return session.get(SimulationRow, simulation_id)


def assemble_simulation(simulation_id: str) -> Simulation:
    row = get_simulation_row(simulation_id)
    if row is None:
        raise LookupError(f"no simulation {simulation_id!r}")
    events = list_events_for_simulation(simulation_id)

    status: SimulationStatus = "pending"
    worst_drawdown: Decimal | None = None
    best_outcome: Decimal | None = None
    median_outcome: Decimal | None = None
    mean_outcome: Decimal | None = None
    standard_deviation: Decimal | None = None
    value_at_risk: Decimal | None = None
    conditional_value_at_risk: Decimal | None = None
    simulation_timestamp: datetime = row.created_at

    for event in events:
        if event.kind in _SIMULATION_STATUS_BY_KIND:
            status = _SIMULATION_STATUS_BY_KIND[event.kind]
        simulation_timestamp = event.recorded_at
        if event.kind == "COMPLETED":
            worst_drawdown = Decimal(event.payload["worst_drawdown"])
            best_outcome = Decimal(event.payload["best_outcome"])
            median_outcome = Decimal(event.payload["median_outcome"])
            mean_outcome = Decimal(event.payload["mean_outcome"])
            standard_deviation = Decimal(event.payload["standard_deviation"])
        if event.kind == "RISK_METRICS_CALCULATED":
            value_at_risk = Decimal(event.payload["value_at_risk"])
            conditional_value_at_risk = Decimal(
                event.payload["conditional_value_at_risk"]
            )

    return Simulation(
        simulation_id=row.simulation_id,
        related_hypothesis_id=row.related_hypothesis_id,
        related_scenario_id=row.related_scenario_id,
        simulation_type=row.simulation_type,  # type: ignore[arg-type]
        status=status,
        num_iterations=row.num_iterations,
        random_seed=row.random_seed,
        confidence_level=Decimal(row.confidence_level),
        worst_drawdown=worst_drawdown,
        best_outcome=best_outcome,
        median_outcome=median_outcome,
        mean_outcome=mean_outcome,
        standard_deviation=standard_deviation,
        value_at_risk=value_at_risk,
        conditional_value_at_risk=conditional_value_at_risk,
        created_at=row.created_at,
        simulation_timestamp=simulation_timestamp,
        notes=row.notes,
    )


def list_simulations(
    *,
    related_hypothesis_id: str | None = None,
    simulation_type: SimulationType | None = None,
    status: SimulationStatus | None = None,
    related_scenario_id: str | None = None,
) -> tuple[Simulation, ...]:
    """Generic filter query the four named repository queries (`docs/48`
    §9) are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column."""
    with session_scope() as session:
        query = select(SimulationRow)
        if related_hypothesis_id is not None:
            query = query.where(
                SimulationRow.related_hypothesis_id == related_hypothesis_id
            )
        if simulation_type is not None:
            query = query.where(SimulationRow.simulation_type == simulation_type)
        if related_scenario_id is not None:
            query = query.where(
                SimulationRow.related_scenario_id == related_scenario_id
            )
        query = query.order_by(SimulationRow.created_at)
        rows = session.execute(query).scalars().all()
        simulation_ids = tuple(row.simulation_id for row in rows)

    simulations = tuple(
        assemble_simulation(simulation_id) for simulation_id in simulation_ids
    )
    if status is not None:
        simulations = tuple(s for s in simulations if s.status == status)
    return simulations


def list_by_hypothesis(related_hypothesis_id: str) -> tuple[Simulation, ...]:
    return list_simulations(related_hypothesis_id=related_hypothesis_id)


def list_by_simulation_type(simulation_type: SimulationType) -> tuple[Simulation, ...]:
    return list_simulations(simulation_type=simulation_type)


def list_by_status(status: SimulationStatus) -> tuple[Simulation, ...]:
    return list_simulations(status=status)


def list_by_scenario(related_scenario_id: str) -> tuple[Simulation, ...]:
    return list_simulations(related_scenario_id=related_scenario_id)


def insert_scenario(
    *,
    scenario_id: str,
    name: str,
    description: str,
    scenario_type: ScenarioType,
    created_at: datetime,
) -> None:
    if not scenario_id.strip():
        raise ValueError("scenario_id must be a non-empty string")
    if not name.strip():
        raise ValueError("name must be a non-empty string")
    if not description.strip():
        raise ValueError("description must be a non-empty string")
    if not is_valid_scenario_type(scenario_type):
        raise ValueError(f"unknown scenario_type {scenario_type!r}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ScenarioRow, scenario_id) is not None:
            raise DuplicateScenarioError(f"scenario_id {scenario_id!r} already exists")
        session.add(
            ScenarioRow(
                scenario_id=scenario_id,
                name=name,
                description=description,
                scenario_type=scenario_type,
                created_at=created_at,
            )
        )


def get_scenario_row(scenario_id: str) -> ScenarioRow | None:
    with session_scope() as session:
        return session.get(ScenarioRow, scenario_id)


def assemble_scenario(scenario_id: str) -> Scenario:
    row = get_scenario_row(scenario_id)
    if row is None:
        raise LookupError(f"no scenario {scenario_id!r}")
    events = list_events_for_scenario(scenario_id)

    status: ScenarioStatus = "active"
    parameters: dict[str, str] = {}

    for event in events:
        if event.kind in _SCENARIO_STATUS_BY_KIND:
            status = _SCENARIO_STATUS_BY_KIND[event.kind]
        if event.kind == "REGISTERED":
            parameters = dict(event.payload.get("parameters", {}))
        if event.kind == "UPDATED":
            parameters = dict(event.payload["parameters"])

    return Scenario(
        scenario_id=row.scenario_id,
        name=row.name,
        description=row.description,
        scenario_type=row.scenario_type,  # type: ignore[arg-type]
        parameters=parameters,
        created_at=row.created_at,
        status=status,
    )


def list_scenarios(
    *,
    status: ScenarioStatus | None = None,
    scenario_type: ScenarioType | None = None,
) -> tuple[Scenario, ...]:
    with session_scope() as session:
        query = select(ScenarioRow)
        if scenario_type is not None:
            query = query.where(ScenarioRow.scenario_type == scenario_type)
        query = query.order_by(ScenarioRow.created_at)
        rows = session.execute(query).scalars().all()
        scenario_ids = tuple(row.scenario_id for row in rows)

    scenarios = tuple(assemble_scenario(scenario_id) for scenario_id in scenario_ids)
    if status is not None:
        scenarios = tuple(s for s in scenarios if s.status == status)
    return scenarios


__all__ = [
    "DuplicateScenarioError",
    "DuplicateSimulationError",
    "Scenario",
    "Simulation",
    "assemble_scenario",
    "assemble_simulation",
    "get_scenario_row",
    "get_simulation_row",
    "insert_scenario",
    "insert_simulation",
    "list_by_hypothesis",
    "list_by_scenario",
    "list_by_simulation_type",
    "list_by_status",
    "list_scenarios",
    "list_simulations",
]
