"""Multi-strategy `UltronCoordinator` integration tests (Milestone 5):
an unavailable strategy never blocks an eligible one, Trend Pullback is
structurally ineligible in a real pipeline run (B-06: `RegimeEngine`
always classifies `"uncertain"`, which is outside `supported_regimes`),
and leg-based duplicate suppression (DOC-14 C-08/OD-6) holds across two
separate evaluation cycles. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import cast
from uuid import uuid4

import pytest
from aurum_contracts import CandleClosed, CandleId, DecimalValue, Price, RunCompleted

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.common.clock import RealClock
from aurum_core.common.eventbus import EventBus
from aurum_core.pipeline import (
    UltronCoordinator,
    list_eligibility_results,
    list_ranking_results,
)
from aurum_core.registry import (
    ensure_dataset_snapshot_manifest,
    record_strategy_state_event,
    register_strategy,
)
from aurum_core.risk import AlwaysVetoRiskEvaluator
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from aurum_core.strategies.trend_pullback import (
    STRATEGY_ID,
    STRATEGY_VERSION,
    TrendPullbackStrategy,
    default_parameter_values,
)
from support.fixture_strategies import (
    NullEffectStrategy,
    ensure_fixture_strategy_registered,
)
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAU/USD-MULTISTRATEGY-TEST"


def _register_trend_pullback() -> None:
    register_strategy(
        strategy_id=STRATEGY_ID,
        version=STRATEGY_VERSION,
        implementation_status="implemented",
        supported_regimes=["bull_trend", "bear_trend"],
        prohibited_regimes=["uncertain", "balanced_range", "compression", "transition"],
        supported_sessions=[],
        required_features=["atr", "ema_close_1h"],
        required_market_context=["regime_record"],
        required_news_context=[],
    )
    record_strategy_state_event(
        strategy_id=STRATEGY_ID,
        version=STRATEGY_VERSION,
        validation_status="not_yet_validated",
        research_status="research_in_progress",
        health_state="healthy",
        activation_state="research_only",
        note="Milestone 5 research-only implementation",
    )


def _enable_strategies(
    monkeypatch: pytest.MonkeyPatch, config_version: str, strategy_ids: list[str]
) -> None:
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": strategy_ids},
    )


def _candle_closed(candle_id: str, close_time: datetime) -> CandleClosed:
    return CandleClosed(
        candle_id=CandleId(candle_id),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1900.01"),
        low=Price.from_str("1899.99"),
        close=Price.from_str("1900.00"),
        close_time=close_time,
    )


def test_trend_pullback_is_ineligible_in_a_real_pipeline_run_alongside_an_eligible_strategy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The Opportunity Engine's central honesty claim: Trend Pullback
    never wins in a real coordinator run. Two independent mechanisms
    guarantee this (`pipeline.eligibility`'s module docstring); a real
    `UltronCoordinator` run uses `clock.mode == "real"`, so the
    activation-state gate (`activation_state="research_only"` !=
    `"live_eligible"`) fires first and rejects with `NOT_LIVE_ELIGIBLE`
    — before eligibility ever reaches the regime check, and long before
    `evaluate()` would be called. (The second mechanism —
    `RegimeEngine.classify()` always returning `"uncertain"`, outside
    `supported_regimes` — would independently reject it too if this
    first gate were ever somehow bypassed; it is not exercised by this
    test, which observes only whichever gate fires first.) A second,
    unrelated eligible strategy still gets to trade."""
    instrument = f"{_INSTRUMENT}-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 5, 16, 0, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    prepare_verified_candles(instrument, start, end)
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"multistrategy-test-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    ensure_fixture_strategy_registered("fixture-null-effect")
    _register_trend_pullback()
    _enable_strategies(
        monkeypatch,
        f"multistrategy-config-{uuid4().hex[:8]}",
        ["trend_pullback", "fixture-null-effect"],
    )

    bus = EventBus()
    received: list[RunCompleted] = []
    bus.subscribe(RunCompleted, received.append)
    coordinator = UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=manifest_id,
        instrument=instrument,
        strategy_registry={
            "trend_pullback": TrendPullbackStrategy(),
            "fixture-null-effect": NullEffectStrategy(),
        },
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
        strategy_parameters={"trend_pullback": default_parameter_values()},
    )

    event = _candle_closed("multistrategy-candle-1", start + timedelta(minutes=5))
    coordinator.handle_candle_closed(event)

    assert len(received) == 1
    correlation_id = str(received[0].correlation_id)

    eligibility_rows = list_eligibility_results(correlation_id)
    trend_pullback_eligibility = next(
        row for row in eligibility_rows if row["strategy_id"] == "trend_pullback"
    )
    assert trend_pullback_eligibility["status"] == "ineligible"
    trend_pullback_reason_codes = cast(
        "tuple[str, ...]", trend_pullback_eligibility["reason_codes"]
    )
    assert "NOT_LIVE_ELIGIBLE" in trend_pullback_reason_codes

    null_effect_eligibility = next(
        row for row in eligibility_rows if row["strategy_id"] == "fixture-null-effect"
    )
    assert null_effect_eligibility["status"] == "eligible"

    # trend_pullback never even reaches ranking (it never evaluated).
    ranking_rows = list_ranking_results(correlation_id)
    assert all(row["strategy_id"] != "trend_pullback" for row in ranking_rows)


def test_unavailable_strategy_never_blocks_an_eligible_strategy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    instrument = f"{_INSTRUMENT}-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 5, 17, 0, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    prepare_verified_candles(instrument, start, end)
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"unavailable-test-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    unavailable_id = f"stub-strategy-{uuid4().hex[:8]}"
    register_strategy(
        strategy_id=unavailable_id,
        version="v1",
        implementation_status="not_implemented",
        supported_regimes=[],
        prohibited_regimes=[],
        supported_sessions=[],
        required_features=[],
        required_market_context=[],
        required_news_context=[],
    )
    ensure_fixture_strategy_registered("fixture-null-effect")
    _enable_strategies(
        monkeypatch,
        f"unavailable-config-{uuid4().hex[:8]}",
        [unavailable_id, "fixture-null-effect"],
    )

    bus = EventBus()
    received: list[RunCompleted] = []
    bus.subscribe(RunCompleted, received.append)
    coordinator = UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=manifest_id,
        instrument=instrument,
        strategy_registry={
            unavailable_id: _StubUnimplementedStrategy(unavailable_id),
            "fixture-null-effect": NullEffectStrategy(),
        },
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
    )

    event = _candle_closed("unavailable-candle-1", start + timedelta(minutes=5))
    coordinator.handle_candle_closed(event)

    assert len(received) == 1
    correlation_id = str(received[0].correlation_id)
    eligibility_rows = list_eligibility_results(correlation_id)
    stub_row = next(
        row for row in eligibility_rows if row["strategy_id"] == unavailable_id
    )
    assert stub_row["status"] == "unavailable"
    assert stub_row["reason_codes"] == ("NOT_IMPLEMENTED",)
    null_effect_row = next(
        row for row in eligibility_rows if row["strategy_id"] == "fixture-null-effect"
    )
    assert null_effect_row["status"] == "eligible"


def test_leg_based_duplicate_suppression_holds_across_two_evaluation_cycles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DOC-14 C-08/OD-6: the strategy itself is stateless and may
    re-propose the same leg on a later cycle; the pipeline must suppress
    the second occurrence as a duplicate."""
    instrument = f"{_INSTRUMENT}-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 5, 18, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    prepare_verified_candles(instrument, start, end)
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"leg-dup-test-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    leggy_strategy_id = f"fixture-leggy-{uuid4().hex[:8]}"
    ensure_fixture_strategy_registered(leggy_strategy_id)
    config_version = f"leg-dup-config-{uuid4().hex[:8]}"
    _enable_strategies(monkeypatch, config_version, [leggy_strategy_id])

    bus = EventBus()
    coordinator = UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=manifest_id,
        instrument=instrument,
        strategy_registry={leggy_strategy_id: _LeggyFixtureStrategy(leggy_strategy_id)},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
    )

    received: list[RunCompleted] = []
    bus.subscribe(RunCompleted, received.append)

    first_event = _candle_closed("leg-dup-candle-1", start + timedelta(minutes=5))
    coordinator.handle_candle_closed(first_event)
    second_event = _candle_closed("leg-dup-candle-2", start + timedelta(minutes=10))
    coordinator.handle_candle_closed(second_event)

    assert len(received) == 2
    first_correlation = str(received[0].correlation_id)
    second_correlation = str(received[1].correlation_id)

    from aurum_core.pipeline import list_validation_results

    first_validation = list_validation_results(first_correlation)
    assert any(row["status"] == "accepted" for row in first_validation)

    second_validation = list_validation_results(second_correlation)
    leggy_second = next(
        row for row in second_validation if row["strategy_id"] == leggy_strategy_id
    )
    assert leggy_second["status"] == "rejected"
    assert "DUPLICATE_LEG" in cast("tuple[str, ...]", leggy_second["reason_codes"])


class _NeverCalledTradeSink:
    def handle_approved_candidate(self, **_kwargs: object) -> None:
        raise AssertionError(
            "AlwaysVetoRiskEvaluator vetoes everything; trade_sink must not be called"
        )


class _StubUnimplementedStrategy:
    """A strategy present in the injected registry but marked
    `not_implemented` in the Strategy Registry — proves eligibility, not
    presence in `strategy_registry`, is what gates invocation."""

    def __init__(self, strategy_id: str) -> None:
        self.strategy_id = strategy_id
        self.strategy_version = "v1"

    def evaluate(self, context: StrategyContext) -> NoTrade:
        raise AssertionError(
            "must never be invoked: implementation_status=not_implemented"
        )


class _LeggyFixtureStrategy:
    """Always proposes the *same* two-candle leg reference — deterministic
    and stateless (never remembers it already emitted one), exactly the
    DOC-14 §6 P-01 shape `pipeline`'s leg-based duplicate suppression is
    designed to catch."""

    strategy_id = "fixture-leggy"
    strategy_version = "v1"

    def __init__(self, strategy_id: str) -> None:
        self.strategy_id = strategy_id

    def evaluate(self, context: StrategyContext) -> SetupCandidate:
        return SetupCandidate(
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            direction="long",
            entry_type="market",
            entry_price=DecimalValue.from_decimal(Decimal("1900"), scale=4),
            stop_price=DecimalValue.from_decimal(Decimal("1895"), scale=4),
            target_price=DecimalValue.from_decimal(Decimal("1910"), scale=4),
            entry_valid_until=context.evaluation_time + timedelta(minutes=5),
            trigger_candle_id="leggy-trigger",
            source_candle_ids=("leggy-leg-a", "leggy-leg-b"),
            rule_trace=("FIXTURE_ALWAYS_TRIGGERS",),
            parameters_used=(),
            regime_record_ref=None,
            feature_vector_ref=None,
            evaluation_time=context.evaluation_time,
        )
