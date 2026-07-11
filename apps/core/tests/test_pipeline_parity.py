"""T-PARITY (docs/02 P-03): `UltronCoordinator` must produce the same
decision whether driven by `RealClock` or `SimulatedClock` — the two
differ only in how they answer `.now()`/`.mode`, never in anything the
strategy/risk code paths read to decide. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime, timedelta

import pytest
from aurum_contracts import CandleClosed, CandleId, Price, RunCompleted

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.common.clock import RealClock, SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.pipeline import UltronCoordinator, get_setup_candidate
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.risk import AlwaysVetoRiskEvaluator
from support.fixture_strategies import (
    NullEffectStrategy,
    ensure_fixture_strategy_registered,
)
from support.marketdata_fake_adapter import generate_1m_bars
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAU/USD-PARITY-TEST"


class _NeverCalledTradeSink:
    def handle_approved_candidate(self, **_kwargs: object) -> None:
        raise AssertionError("not expected on the veto path")


def test_decision_is_identical_regardless_of_clock_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    prepare_verified_candles(
        _INSTRUMENT, start, end, bars=generate_1m_bars(_INSTRUMENT, start, end)
    )
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash="parity-test",
        row_count=1,
        created_by="test-suite",
    )
    ensure_fixture_strategy_registered("fixture-null-effect")
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: "parity-test-config",
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": ["fixture-null-effect"]},
    )
    event = CandleClosed(
        candle_id=CandleId("parity-candle"),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1900.01"),
        low=Price.from_str("1899.99"),
        close=Price.from_str("1900.00"),
        close_time=start + timedelta(minutes=5),
    )

    def _decide(clock: RealClock | SimulatedClock) -> tuple[str, str]:
        if isinstance(clock, SimulatedClock):
            clock.advance_to(event.close_time)
        bus = EventBus()
        received: list[RunCompleted] = []
        bus.subscribe(RunCompleted, received.append)
        coordinator = UltronCoordinator(
            clock=clock,
            bus=bus,
            dataset_manifest_id=manifest_id,
            instrument=_INSTRUMENT,
            strategy_registry={"fixture-null-effect": NullEffectStrategy()},
            risk_evaluator=AlwaysVetoRiskEvaluator(),
            trade_sink=_NeverCalledTradeSink(),
        )
        coordinator.handle_candle_closed(event)
        assert len(received) == 1
        candidate_row = get_setup_candidate(str(received[0].correlation_id))
        return received[0].outcome, str(candidate_row["direction"])

    real_outcome, real_direction = _decide(RealClock())
    simulated_outcome, simulated_direction = _decide(SimulatedClock())

    assert real_outcome == simulated_outcome == "vetoed"
    assert real_direction == simulated_direction
