"""`monte_carlo_scenario_engine.interfaces` tests -- pure, no database
required. Proves each of the seven simulation-type `Protocol`s is a
usable, injectable seam even though this module ships zero concrete
implementations (ADR-0032 Context).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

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


def test_simulation_outcome_defaults() -> None:
    outcome = SimulationOutcome(outcomes=(Decimal("1"),))
    assert outcome.worst_drawdown is None
    assert outcome.notes == ""


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubMonteCarloSimulator:
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome:
        return SimulationOutcome(outcomes=tuple(historical_series))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubHistoricalScenarioReplaySimulator:
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome:
        return SimulationOutcome(outcomes=tuple(historical_series))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubVolatilityShockSimulator:
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome:
        return SimulationOutcome(outcomes=tuple(historical_series))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubCorrelationBreakdownSimulator:
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome:
        return SimulationOutcome(outcomes=tuple(historical_series))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubLiquidityStressSimulator:
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome:
        return SimulationOutcome(outcomes=tuple(historical_series))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubGapRiskSimulator:
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome:
        return SimulationOutcome(outcomes=tuple(historical_series))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubCustomScenarioSimulator:
    def simulate(
        self,
        historical_series: Sequence[Decimal],
        *,
        num_iterations: int,
        seed: int,
        parameters: Mapping[str, str],
    ) -> SimulationOutcome:
        return SimulationOutcome(outcomes=tuple(historical_series))


def test_monte_carlo_simulator_protocol_is_structurally_satisfiable() -> None:
    stub: MonteCarloSimulator = _StubMonteCarloSimulator()
    assert isinstance(stub, MonteCarloSimulator)
    outcome = stub.simulate((Decimal("1"),), num_iterations=10, seed=1)
    assert outcome.outcomes == (Decimal("1"),)


def test_historical_scenario_replay_simulator_protocol_is_structurally_satisfiable() -> (
    None
):
    stub: HistoricalScenarioReplaySimulator = _StubHistoricalScenarioReplaySimulator()
    assert isinstance(stub, HistoricalScenarioReplaySimulator)


def test_volatility_shock_simulator_protocol_is_structurally_satisfiable() -> None:
    stub: VolatilityShockSimulator = _StubVolatilityShockSimulator()
    assert isinstance(stub, VolatilityShockSimulator)


def test_correlation_breakdown_simulator_protocol_is_structurally_satisfiable() -> None:
    stub: CorrelationBreakdownSimulator = _StubCorrelationBreakdownSimulator()
    assert isinstance(stub, CorrelationBreakdownSimulator)


def test_liquidity_stress_simulator_protocol_is_structurally_satisfiable() -> None:
    stub: LiquidityStressSimulator = _StubLiquidityStressSimulator()
    assert isinstance(stub, LiquidityStressSimulator)


def test_gap_risk_simulator_protocol_is_structurally_satisfiable() -> None:
    stub: GapRiskSimulator = _StubGapRiskSimulator()
    assert isinstance(stub, GapRiskSimulator)


def test_custom_scenario_simulator_protocol_is_structurally_satisfiable() -> None:
    stub: CustomScenarioSimulator = _StubCustomScenarioSimulator()
    assert isinstance(stub, CustomScenarioSimulator)
    outcome = stub.simulate(
        (Decimal("1"),), num_iterations=10, seed=1, parameters={"shock": "0.1"}
    )
    assert outcome.outcomes == (Decimal("1"),)
