"""End-to-end backtest engine tests (task scope item 1): the exact live
decision code path (`pipeline.UltronCoordinator`) driven by
`SimulatedClock` over historical data, with
`research.execution.ExecutionSimulator` standing in for a live Signal
Publisher. Uses the null-effect fixture strategy (never a real trading
strategy, B-07 open) with real, varying price data so trades actually
close on stop/target rather than every one expiring unfilled.

Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from aurum_contracts import DecimalValue

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.research import CostModel, compute_metrics, run_backtest
from support.fixture_risk import AlwaysApproveRiskEvaluator
from support.fixture_strategies import (
    NullEffectStrategy,
    ensure_fixture_strategy_registered,
)
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAU/USD-BACKTEST-TEST"


def _generate_varying_bars(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    """Deterministic saw-tooth price path with enough intra-candle range
    to actually cross the null-effect fixture's (tight, ~0.1%) stop/target
    distances — unlike `generate_1m_bars`'s flat fixture, which never
    would."""
    bars: list[HistoricalBar] = []
    price = Decimal("1900.00")
    direction = 1
    current = start
    minute_index = 0
    while current < end:
        if minute_index % 8 == 0:
            direction *= -1
        open_ = price
        close_ = price + Decimal("1.00") * direction
        high_ = max(open_, close_) + Decimal("0.75")
        low_ = min(open_, close_) - Decimal("0.75")
        bars.append(
            HistoricalBar(
                vendor="fake-test-vendor",
                instrument=instrument,
                resolution="1m",
                open_time=current,
                open=str(open_),
                high=str(high_),
                low=str(low_),
                close=str(close_),
                volume="100",
                raw_payload={
                    "open": str(open_),
                    "high": str(high_),
                    "low": str(low_),
                    "close": str(close_),
                    "volume": "100",
                },
            )
        )
        price = close_
        current += timedelta(minutes=1)
        minute_index += 1
    return bars


def _seed_and_manifest(start: datetime, end: datetime, *, suffix: str) -> str:
    prepare_verified_candles(
        _INSTRUMENT, start, end, bars=_generate_varying_bars(_INSTRUMENT, start, end)
    )
    return ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash=f"backtest-test-{suffix}",
        row_count=1,
        created_by="test-suite",
    )


def _enable_null_effect(monkeypatch: pytest.MonkeyPatch, config_version: str) -> None:
    ensure_fixture_strategy_registered("fixture-null-effect")
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": ["fixture-null-effect"]},
    )


def test_backtest_produces_a_mix_of_trade_outcomes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = datetime(2026, 1, 6, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=2)
    manifest_id = _seed_and_manifest(start, end, suffix="mix")
    _enable_null_effect(monkeypatch, "backtest-test-config-mix")

    summary = run_backtest(
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=start,
        end=end,
        dataset_manifest_id=manifest_id,
        strategy_registry={"fixture-null-effect": NullEffectStrategy()},
        risk_evaluator=AlwaysApproveRiskEvaluator(),
        cost_model=CostModel(
            spread=DecimalValue.from_str("0.10"), slippage=DecimalValue.from_str("0.05")
        ),
    )

    assert summary.events_emitted > 0
    assert len(summary.trades) > 0
    outcomes = {trade.outcome for trade in summary.trades}
    # With real, varying price data, at least some trades must actually
    # resolve (not every one merely expiring unfilled or left open).
    assert outcomes & {"CLOSED_STOP", "CLOSED_TARGET"}

    metrics = compute_metrics(summary.trades)
    assert metrics.trade_count == len(summary.trades)
    assert not summary.trades[0].is_frictionless


def test_backtest_is_deterministically_replayable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """T-REPLAY: the same instrument/range/strategy/risk/cost inputs
    must produce byte-identical trade R-multiples on a second run, even
    though a fresh backtest mints new correlation IDs each time."""
    start = datetime(2026, 1, 6, 2, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    manifest_id = _seed_and_manifest(start, end, suffix="replay")
    _enable_null_effect(monkeypatch, "backtest-test-config-replay")

    def _run() -> tuple[Decimal | None, ...]:
        summary = run_backtest(
            instrument=_INSTRUMENT,
            timeframe="5m",
            start=start,
            end=end,
            dataset_manifest_id=manifest_id,
            strategy_registry={"fixture-null-effect": NullEffectStrategy()},
            risk_evaluator=AlwaysApproveRiskEvaluator(),
            cost_model=CostModel(
                spread=DecimalValue.from_str("0.10"),
                slippage=DecimalValue.from_str("0.05"),
            ),
        )
        return tuple(t.r_multiple for t in summary.trades)

    first = _run()
    second = _run()
    assert first == second
    assert len(first) > 0


def test_backtest_refuses_to_run_into_the_holdout_region(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from aurum_core.research import HoldoutViolationError

    start = datetime(2026, 1, 6, 4, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    prepare_verified_candles(
        _INSTRUMENT, start, end, bars=_generate_varying_bars(_INSTRUMENT, start, end)
    )
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash="backtest-test-holdout",
        row_count=1,
        created_by="test-suite",
        holdout_start=start + timedelta(minutes=30),
    )
    _enable_null_effect(monkeypatch, "backtest-test-config-holdout")

    with pytest.raises(HoldoutViolationError):
        run_backtest(
            instrument=_INSTRUMENT,
            timeframe="5m",
            start=start,
            end=end,  # end is after holdout_start
            dataset_manifest_id=manifest_id,
            strategy_registry={"fixture-null-effect": NullEffectStrategy()},
            risk_evaluator=AlwaysApproveRiskEvaluator(),
            cost_model=CostModel(
                spread=DecimalValue.from_str("0"), slippage=DecimalValue.from_str("0")
            ),
        )
