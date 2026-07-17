"""monte_carlo_scenario_engine -- the Monte Carlo & Scenario Engine
foundation (Milestone 30, ADR-0032). Owns schema
`monte_carlo_scenario_engine`. See README.md for full status.

**This stress-tests validated hypotheses under simulated market
conditions to measure robustness, resilience, and uncertainty -- it
never generates a trading signal, executes a trade, or uses AI/ML/
optimisation/forecasting.** It imports nothing beyond `common`;
`related_hypothesis_id`/`related_scenario_id` are stored as opaque
pointers only, never dereferenced.

Named `monte_carlo_scenario_engine` in full, not the bare
`monte_carlo`, to avoid conceptual (not literal) confusion with the
pre-existing `research.robustness`'s own already-real seeded Monte
Carlo/bootstrap machinery -- see ADR-0032 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.monte_carlo_scenario_engine.events import (
    RiskMetricsCalculated,
    ScenarioArchived,
    ScenarioRegistered,
    SimulationCompleted,
    SimulationFailed,
    SimulationStarted,
)
from aurum_core.monte_carlo_scenario_engine.interfaces import (
    CorrelationBreakdownSimulator,
    CustomScenarioSimulator,
    GapRiskSimulator,
    HistoricalScenarioReplaySimulator,
    LiquidityStressSimulator,
    MonteCarloSimulator,
    SimulationOutcome,
    VolatilityShockSimulator,
)
from aurum_core.monte_carlo_scenario_engine.lifecycle import (
    ALL_SCENARIO_EVENT_KINDS,
    ALL_SCENARIO_STATUSES,
    ALL_SCENARIO_TYPES,
    ALL_SIMULATION_EVENT_KINDS,
    ALL_SIMULATION_STATUSES,
    ALL_SIMULATION_TYPES,
    LifecycleError,
    ScenarioEventKind,
    ScenarioStatus,
    ScenarioType,
    SimulationEventKind,
    SimulationStatus,
    SimulationType,
    is_valid_scenario_type,
    is_valid_simulation_type,
)
from aurum_core.monte_carlo_scenario_engine.monitoring import (
    MonitoringSnapshot,
    archive_simulation,
    calculate_risk_metrics,
    complete_simulation,
    fail_simulation,
    start_simulation,
    summarize_monitoring,
)
from aurum_core.monte_carlo_scenario_engine.repository import (
    DuplicateScenarioError,
    DuplicateSimulationError,
    Scenario,
    Simulation,
    assemble_scenario,
    assemble_simulation,
    get_scenario_row,
    get_simulation_row,
    list_by_hypothesis,
    list_by_scenario,
    list_by_simulation_type,
    list_by_status,
    list_scenarios,
    list_simulations,
)
from aurum_core.monte_carlo_scenario_engine.scenarios import (
    archive_scenario,
    register_scenario,
    update_scenario,
)
from aurum_core.monte_carlo_scenario_engine.simulation import create_simulation
from aurum_core.monte_carlo_scenario_engine.statistics import (
    conditional_value_at_risk,
    drawdown_distribution,
    max_drawdown,
    mean,
    median,
    percentile,
    stdev,
    value_at_risk,
)

__all__ = [
    "ALL_SCENARIO_EVENT_KINDS",
    "ALL_SCENARIO_STATUSES",
    "ALL_SCENARIO_TYPES",
    "ALL_SIMULATION_EVENT_KINDS",
    "ALL_SIMULATION_STATUSES",
    "ALL_SIMULATION_TYPES",
    "CorrelationBreakdownSimulator",
    "CustomScenarioSimulator",
    "DuplicateScenarioError",
    "DuplicateSimulationError",
    "GapRiskSimulator",
    "HistoricalScenarioReplaySimulator",
    "LifecycleError",
    "LiquidityStressSimulator",
    "MonitoringSnapshot",
    "MonteCarloSimulator",
    "RiskMetricsCalculated",
    "Scenario",
    "ScenarioArchived",
    "ScenarioEventKind",
    "ScenarioRegistered",
    "ScenarioStatus",
    "ScenarioType",
    "Simulation",
    "SimulationCompleted",
    "SimulationEventKind",
    "SimulationFailed",
    "SimulationOutcome",
    "SimulationStarted",
    "SimulationStatus",
    "SimulationType",
    "VolatilityShockSimulator",
    "archive_scenario",
    "archive_simulation",
    "assemble_scenario",
    "assemble_simulation",
    "calculate_risk_metrics",
    "complete_simulation",
    "conditional_value_at_risk",
    "create_simulation",
    "drawdown_distribution",
    "fail_simulation",
    "get_scenario_row",
    "get_simulation_row",
    "is_valid_scenario_type",
    "is_valid_simulation_type",
    "list_by_hypothesis",
    "list_by_scenario",
    "list_by_simulation_type",
    "list_by_status",
    "list_scenarios",
    "list_simulations",
    "max_drawdown",
    "mean",
    "median",
    "percentile",
    "register_scenario",
    "start_simulation",
    "stdev",
    "summarize_monitoring",
    "update_scenario",
    "value_at_risk",
]
