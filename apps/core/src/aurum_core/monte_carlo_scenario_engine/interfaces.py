"""Seven named simulation-type interfaces (`docs/48` §6), each a
`Protocol` with **zero concrete implementations** -- per the
instruction's own "Implement interfaces only where detailed simulation
logic belongs to future milestones" (ADR-0032 Context). This platform
already has real, working, seeded Monte Carlo/bootstrap machinery in
`research.robustness` (via `common.rng.SeededRng`); this common-only
foundation has no import path to it and should not duplicate or
approximate it independently. A future concrete implementation for any
of the seven most plausibly reuses `common.rng.SeededRng` directly --
the one import this module already has -- without changing any call
site here.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol, runtime_checkable


@dataclass(frozen=True, slots=True, kw_only=True)
class SimulationOutcome:
    outcomes: tuple[Decimal, ...]
    worst_drawdown: Decimal | None = None
    notes: str = ""


@runtime_checkable
class MonteCarloSimulator(Protocol):
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome: ...


@runtime_checkable
class HistoricalScenarioReplaySimulator(Protocol):
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome: ...


@runtime_checkable
class VolatilityShockSimulator(Protocol):
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome: ...


@runtime_checkable
class CorrelationBreakdownSimulator(Protocol):
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome: ...


@runtime_checkable
class LiquidityStressSimulator(Protocol):
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome: ...


@runtime_checkable
class GapRiskSimulator(Protocol):
    def simulate(
        self, historical_series: Sequence[Decimal], *, num_iterations: int, seed: int
    ) -> SimulationOutcome: ...


@runtime_checkable
class CustomScenarioSimulator(Protocol):
    def simulate(
        self,
        historical_series: Sequence[Decimal],
        *,
        num_iterations: int,
        seed: int,
        parameters: Mapping[str, str],
    ) -> SimulationOutcome: ...
