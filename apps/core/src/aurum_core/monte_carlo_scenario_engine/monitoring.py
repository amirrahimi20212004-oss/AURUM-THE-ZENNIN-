"""Every lifecycle-driving operation from `running` onward for
Simulations (`docs/48` §5.1/§5.3): starting a run, completing,
failing, calculating risk metrics, and archiving. Mirrors every prior
module's exact split (`simulation.create_simulation` reaches only
`pending`; everything else lives here). Raw simulated-outcome
distributions are never persisted -- only the small, derived scalars
`statistics.py` computes from them (ADR-0032 Decision).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.monte_carlo_scenario_engine import events, repository
from aurum_core.monte_carlo_scenario_engine.lifecycle import (
    LifecycleError,
    assert_legal_simulation_transition,
)
from aurum_core.monte_carlo_scenario_engine.statistics import (
    conditional_value_at_risk,
    mean,
    median,
    stdev,
    value_at_risk,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    simulation_id: str
    status: str
    worst_drawdown: Decimal | None
    best_outcome: Decimal | None
    median_outcome: Decimal | None
    mean_outcome: Decimal | None
    standard_deviation: Decimal | None
    value_at_risk: Decimal | None
    conditional_value_at_risk: Decimal | None
    simulation_timestamp: datetime


def start_simulation(*, simulation_id: str, at: datetime) -> repository.Simulation:
    """`docs/48` §5.1: `pending` -> `running`."""
    current = repository.assemble_simulation(simulation_id)
    assert_legal_simulation_transition(current.status, "running")
    events.record_event(
        simulation_id=simulation_id, kind="STARTED", payload={}, recorded_at=at
    )
    return repository.assemble_simulation(simulation_id)


def complete_simulation(
    *,
    simulation_id: str,
    at: datetime,
    outcomes: Sequence[Decimal],
    worst_drawdown: Decimal,
) -> repository.Simulation:
    """`docs/48` §5.1/§5.3: `running` -> `completed`. `outcomes` is
    transient -- never persisted itself, only `best`/`median`/`mean`/
    `standard_deviation` derived from it here via this module's own
    real `statistics.py` functions (ADR-0032 Decision)."""
    current = repository.assemble_simulation(simulation_id)
    assert_legal_simulation_transition(current.status, "completed")
    if not outcomes:
        raise ValueError("outcomes must be non-empty")
    events.record_event(
        simulation_id=simulation_id,
        kind="COMPLETED",
        payload={
            "best_outcome": str(max(outcomes)),
            "median_outcome": str(median(outcomes)),
            "mean_outcome": str(mean(outcomes)),
            "standard_deviation": str(stdev(outcomes)),
            "worst_drawdown": str(worst_drawdown),
        },
        recorded_at=at,
    )
    return repository.assemble_simulation(simulation_id)


def fail_simulation(
    *, simulation_id: str, at: datetime, reason: str
) -> repository.Simulation:
    """`docs/48` §5.1: `running` -> `failed`."""
    current = repository.assemble_simulation(simulation_id)
    assert_legal_simulation_transition(current.status, "failed")
    events.record_event(
        simulation_id=simulation_id,
        kind="FAILED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_simulation(simulation_id)


def calculate_risk_metrics(
    *, simulation_id: str, at: datetime, outcomes: Sequence[Decimal]
) -> repository.Simulation:
    """`docs/48` §5.1/§5.3: bookkeeping only, never changes `status`.
    Only legal once a run has completed. `outcomes` is supplied again
    here -- never persisted from the completion step either (ADR-0032
    Decision)."""
    current = repository.assemble_simulation(simulation_id)
    if current.status != "completed":
        raise LifecycleError(
            f"calculate_risk_metrics requires status 'completed', got "
            f"{current.status!r}"
        )
    if not outcomes:
        raise ValueError("outcomes must be non-empty")
    var = value_at_risk(outcomes, confidence_level=current.confidence_level)
    cvar = conditional_value_at_risk(
        outcomes, confidence_level=current.confidence_level
    )
    events.record_event(
        simulation_id=simulation_id,
        kind="RISK_METRICS_CALCULATED",
        payload={
            "value_at_risk": str(var),
            "conditional_value_at_risk": str(cvar),
        },
        recorded_at=at,
    )
    return repository.assemble_simulation(simulation_id)


def archive_simulation(
    *, simulation_id: str, at: datetime, reason: str
) -> repository.Simulation:
    """`docs/48` §5.1: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    every prior module's universal-terminal precedent."""
    current = repository.assemble_simulation(simulation_id)
    assert_legal_simulation_transition(current.status, "archived")
    events.record_event(
        simulation_id=simulation_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_simulation(simulation_id)


def summarize_monitoring(simulation_id: str) -> MonitoringSnapshot:
    """`docs/48` §5.1: a read-only snapshot assembled from the event
    log, no separate monitoring table."""
    simulation = repository.assemble_simulation(simulation_id)
    return MonitoringSnapshot(
        simulation_id=simulation.simulation_id,
        status=simulation.status,
        worst_drawdown=simulation.worst_drawdown,
        best_outcome=simulation.best_outcome,
        median_outcome=simulation.median_outcome,
        mean_outcome=simulation.mean_outcome,
        standard_deviation=simulation.standard_deviation,
        value_at_risk=simulation.value_at_risk,
        conditional_value_at_risk=simulation.conditional_value_at_risk,
        simulation_timestamp=simulation.simulation_timestamp,
    )
