"""`run_backtest` — the backtest engine (task scope item 1). Runs the
exact live decision code path (`pipeline.UltronCoordinator`) against
historical data via `SimulatedClock` + `pipeline.run_replay`, with
`research.execution.ExecutionSimulator` standing in for what a live
Signal Publisher would do with an approved candidate — the one
documented divergence point (P-03).

Enforces the holdout gate (docs/15 §5.4) structurally: a backtest whose
`end` falls inside `dataset_manifest_id`'s declared holdout region
raises before a single candle is replayed, never silently proceeds.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from aurum_contracts import DecimalValue

from aurum_core.common.clock import SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.pipeline import UltronCoordinator, run_replay
from aurum_core.research.execution import (
    EXECUTION_MODEL_VERSION,
    CostModel,
    ExecutionSimulator,
    TradeResult,
)
from aurum_core.research.snapshots import assert_not_holdout
from aurum_core.risk import RiskEvaluator
from aurum_core.strategies.framework import StrategyInterface


@dataclass(frozen=True, slots=True, kw_only=True)
class BacktestSummary:
    instrument: str
    timeframe: str
    start: datetime
    end: datetime
    events_emitted: int
    stream_fingerprint: str
    trades: tuple[TradeResult, ...]
    execution_model_version: str = EXECUTION_MODEL_VERSION


def run_backtest(
    *,
    instrument: str,
    timeframe: str,
    start: datetime,
    end: datetime,
    dataset_manifest_id: str,
    strategy_registry: Mapping[str, StrategyInterface],
    risk_evaluator: RiskEvaluator,
    cost_model: CostModel,
    strategy_parameters: Mapping[str, Mapping[str, DecimalValue]] | None = None,
    execution_model_version: str = EXECUTION_MODEL_VERSION,
) -> BacktestSummary:
    assert_not_holdout(manifest_id=dataset_manifest_id, evaluation_time=end)

    clock = SimulatedClock()
    bus = EventBus()
    execution_simulator = ExecutionSimulator(
        cost_model=cost_model,
        bus=bus,
        execution_model_version=execution_model_version,
    )
    coordinator = UltronCoordinator(
        clock=clock,
        bus=bus,
        dataset_manifest_id=dataset_manifest_id,
        instrument=instrument,
        strategy_registry=strategy_registry,
        risk_evaluator=risk_evaluator,
        trade_sink=execution_simulator,
        strategy_parameters=strategy_parameters,
    )
    replay_summary = run_replay(
        instrument=instrument,
        timeframe=timeframe,
        start=start,
        end=end,
        clock=clock,
        bus=bus,
        coordinator=coordinator,
    )
    execution_simulator.resolve_unresolved_at_end_of_data()

    return BacktestSummary(
        instrument=instrument,
        timeframe=timeframe,
        start=start,
        end=end,
        events_emitted=replay_summary.events_emitted,
        stream_fingerprint=replay_summary.stream_fingerprint,
        trades=execution_simulator.completed_trades,
        execution_model_version=execution_simulator.execution_model_version,
    )
