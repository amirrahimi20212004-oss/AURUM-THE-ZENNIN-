"""`UltronCoordinator`'s real strategy-invocation + risk-evaluation path
(Milestone 4) — exercised with the null-effect fixture strategy (never a
real trading strategy, B-07 open). Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta

import pytest
from aurum_contracts import CandleClosed, CandleId, Price, RunCompleted

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.common.clock import RealClock
from aurum_core.common.eventbus import EventBus
from aurum_core.pipeline import (
    UltronCoordinator,
    get_risk_decision_ref,
    get_setup_candidate,
)
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.risk import AlwaysVetoRiskEvaluator, RiskApproval
from aurum_core.strategies.framework import SetupCandidate
from support.fixture_candles import fixture_dataset_content_hash
from support.fixture_risk import AlwaysApproveRiskEvaluator
from support.fixture_strategies import (
    NullEffectStrategy,
    ensure_fixture_strategy_registered,
)
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAU/USD-PIPELINE-STRATEGY-TEST"


class _SpyCall:
    def __init__(
        self,
        *,
        correlation_id: str,
        candidate: SetupCandidate,
        risk_approval: RiskApproval,
    ) -> None:
        self.correlation_id = correlation_id
        self.candidate = candidate
        self.risk_approval = risk_approval


class _SpyTradeSink:
    def __init__(self) -> None:
        self.calls: list[_SpyCall] = []

    def handle_approved_candidate(
        self,
        *,
        correlation_id: str,
        candidate: SetupCandidate,
        risk_approval: RiskApproval,
    ) -> None:
        self.calls.append(
            _SpyCall(
                correlation_id=correlation_id,
                candidate=candidate,
                risk_approval=risk_approval,
            )
        )


class _NeverCalledTradeSink:
    def handle_approved_candidate(self, **_kwargs: object) -> None:
        raise AssertionError("trade_sink must not be called on a vetoed run")


def _seed(start: datetime, end: datetime) -> str:
    prepare_verified_candles(_INSTRUMENT, start, end)
    return ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash=f"{fixture_dataset_content_hash()}-{start.isoformat()}",
        row_count=1,
        created_by="test-suite",
    )


def _enable_null_effect_strategy(
    monkeypatch: pytest.MonkeyPatch, config_version: str
) -> None:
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


def test_strategy_candidate_vetoed_by_risk_produces_vetoed_outcome(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = datetime(2026, 1, 5, 14, 0, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    manifest_id = _seed(start, end)
    _enable_null_effect_strategy(monkeypatch, "test-config-with-null-effect")

    bus = EventBus()
    coordinator = UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=manifest_id,
        instrument=_INSTRUMENT,
        strategy_registry={"fixture-null-effect": NullEffectStrategy()},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
    )
    received: list[RunCompleted] = []
    bus.subscribe(RunCompleted, received.append)

    event = _candle_closed("test-candle-1", start + timedelta(minutes=5))
    result = coordinator.handle_candle_closed(event)

    assert result is None  # vetoed path returns None, not a NoTradeRecorded
    assert len(received) == 1
    assert received[0].outcome == "vetoed"

    candidate_row = get_setup_candidate(str(received[0].correlation_id))
    assert candidate_row["strategy_id"] == "fixture-null-effect"

    risk_ref = get_risk_decision_ref(str(received[0].correlation_id))
    assert risk_ref["decision"] == "vetoed"


def test_strategy_candidate_approved_by_risk_calls_trade_sink(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = datetime(2026, 1, 5, 15, 0, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    manifest_id = _seed(start, end)
    _enable_null_effect_strategy(monkeypatch, "test-config-with-null-effect-2")

    bus = EventBus()
    spy_sink = _SpyTradeSink()
    coordinator = UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=manifest_id,
        instrument=_INSTRUMENT,
        strategy_registry={"fixture-null-effect": NullEffectStrategy()},
        risk_evaluator=AlwaysApproveRiskEvaluator(),
        trade_sink=spy_sink,
    )
    received: list[RunCompleted] = []
    bus.subscribe(RunCompleted, received.append)

    event = _candle_closed("test-candle-2", start + timedelta(minutes=5))
    result = coordinator.handle_candle_closed(event)

    assert result is None
    assert len(received) == 1
    assert received[0].outcome == "published"
    assert len(spy_sink.calls) == 1
    assert spy_sink.calls[0].candidate.strategy_id == "fixture-null-effect"
