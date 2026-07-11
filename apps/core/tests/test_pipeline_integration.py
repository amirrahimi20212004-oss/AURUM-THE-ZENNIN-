"""End-to-end integration test (T-INT) and replay-determinism test
(T-REPLAY): fixture `CandleClosed` -> Ultron Coordinator -> persisted
`NoTradeRecorded` + reproducibility fingerprint, full audit trail,
published events (docs/05 Phase 1 exit: AC-03-6).

Milestone 4: the coordinator now genuinely reads `marketdata.MarketView`
(the data-availability gate) before deciding anything, so these tests
seed real, verified 5m candles at the exact `close_time`s the fixture
`CandleClosed` events use (`support.verified_candles.prepare_verified_candles`)
— the fixture events' own OHLC/candle_id need not match those rows
exactly; the gate only checks that *some* verified candle exists for
the instrument/timeframe/time-range, exactly like `marketdata.MarketView`
itself.

Requires a real Postgres (docs/00 §13) — no mocked database.
"""

from datetime import UTC, datetime

import pytest
from aurum_contracts import CandleClosed, CandleId, NoTradeRecorded, Price, RunCompleted
from sqlalchemy import text

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.audit.db import get_engine as get_audit_engine
from aurum_core.common.clock import RealClock
from aurum_core.common.eventbus import EventBus
from aurum_core.pipeline import (
    UltronCoordinator,
    get_fingerprint,
    get_no_trade_reason_codes,
)
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.risk import AlwaysVetoRiskEvaluator
from support.fixture_candles import (
    FIXTURE_CANDLES,
    fixture_dataset_content_hash,
    to_candle_closed_event,
)
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAUUSD"


class _NeverCalledTradeSink:
    def handle_approved_candidate(self, **_kwargs: object) -> None:
        raise AssertionError(
            "trade_sink must not be called when no candidate is approved"
        )


@pytest.fixture
def bus() -> EventBus:
    return EventBus()


@pytest.fixture
def dataset_manifest_id() -> str:
    prepare_verified_candles(
        _INSTRUMENT,
        datetime(2026, 7, 10, 12, 0, tzinfo=UTC),
        datetime(2026, 7, 10, 12, 10, tzinfo=UTC),
    )
    return ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash=fixture_dataset_content_hash(),
        row_count=len(FIXTURE_CANDLES),
        created_by="test-fixture",
    )


@pytest.fixture
def coordinator(bus: EventBus, dataset_manifest_id: str) -> UltronCoordinator:
    return UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=dataset_manifest_id,
        instrument=_INSTRUMENT,
        strategy_registry={},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
    )


def _audit_event_types_for(correlation_id: str) -> list[str]:
    with get_audit_engine().connect() as connection:
        rows = connection.execute(
            text(
                "SELECT event_type FROM audit.log_entries "
                "WHERE correlation_id = :cid ORDER BY id"
            ),
            {"cid": correlation_id},
        ).fetchall()
    return [row[0] for row in rows]


def test_fixture_candle_produces_persisted_fingerprinted_no_trade(
    coordinator: UltronCoordinator,
) -> None:
    event = to_candle_closed_event(FIXTURE_CANDLES[0])

    no_trade = coordinator.handle_candle_closed(event)

    assert no_trade is not None
    assert no_trade.reason_codes == ("NO_STRATEGIES_ENABLED",)
    assert get_no_trade_reason_codes(no_trade.record_id) == ("NO_STRATEGIES_ENABLED",)

    fingerprint = get_fingerprint(no_trade.correlation_id)
    assert fingerprint.evaluation_time == event.close_time
    assert fingerprint.source_candle_ids == (event.candle_id,)
    assert fingerprint.clock_mode == "real"
    assert fingerprint.correlation_id == no_trade.correlation_id
    # Honest absence, not a fake value — no strategy/risk profile was
    # ever consulted on the NO_STRATEGIES_ENABLED path.
    assert fingerprint.strategy_version is None
    assert fingerprint.risk_profile_version is None
    assert fingerprint.news_calendar_version is None


def test_run_publishes_no_trade_and_run_completed_events(
    bus: EventBus, coordinator: UltronCoordinator
) -> None:
    received_no_trade: list[NoTradeRecorded] = []
    received_run_completed: list[RunCompleted] = []
    bus.subscribe(NoTradeRecorded, received_no_trade.append)
    bus.subscribe(RunCompleted, received_run_completed.append)

    event = to_candle_closed_event(FIXTURE_CANDLES[0])
    result = coordinator.handle_candle_closed(event)

    assert received_no_trade == [result]
    assert len(received_run_completed) == 1
    assert received_run_completed[0].outcome == "no_trade"
    assert result is not None
    assert received_run_completed[0].correlation_id == result.correlation_id
    # fingerprint_ref and correlation_id are distinct opaque NewTypes
    # (ADR-0006/ADR-0008) that happen to share the same underlying string
    # value here (the fingerprint's PK is the correlation_id) — compare
    # as plain str since mypy strict correctly treats the NewTypes as
    # non-comparable to each other.
    assert str(received_run_completed[0].fingerprint_ref) == str(result.correlation_id)


def test_audit_trail_is_complete_for_a_run(coordinator: UltronCoordinator) -> None:
    event = to_candle_closed_event(FIXTURE_CANDLES[1])

    no_trade = coordinator.handle_candle_closed(event)

    assert no_trade is not None
    assert _audit_event_types_for(no_trade.correlation_id) == [
        "RunOpened",
        "HealthGatesEvaluated",
        "NoTradeRecorded",
        "RunClosed",
    ]


def test_replay_produces_identical_decision_relevant_fingerprint_fields(
    coordinator: UltronCoordinator,
) -> None:
    """T-REPLAY: running the same fixture candle as two independent runs
    must agree on every decision-relevant field — proving the decision
    itself is deterministic given the same inputs, even though each run
    mints its own correlation_id/record_id (an audit identity, not a
    decision input)."""
    event = to_candle_closed_event(FIXTURE_CANDLES[0])

    first = coordinator.handle_candle_closed(event)
    second = coordinator.handle_candle_closed(event)

    assert first is not None
    assert second is not None
    assert first.reason_codes == second.reason_codes

    fp1 = get_fingerprint(first.correlation_id)
    fp2 = get_fingerprint(second.correlation_id)
    assert fp1.evaluation_time == fp2.evaluation_time
    assert fp1.source_candle_ids == fp2.source_candle_ids
    assert fp1.clock_mode == fp2.clock_mode
    assert fp1.configuration_version == fp2.configuration_version
    assert fp1.dataset_versions == fp2.dataset_versions
    assert fp1.application_commit_hash == fp2.application_commit_hash
    assert fp1.strategy_version == fp2.strategy_version is None


def test_data_unavailable_gate_produces_distinct_no_trade_reason(
    bus: EventBus, dataset_manifest_id: str
) -> None:
    """The data-availability gate (Milestone 4) fires distinctly from
    `NO_STRATEGIES_ENABLED` when no verified candle exists at all for
    the event's instrument/timeframe/close_time."""
    coordinator = UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=dataset_manifest_id,
        instrument=_INSTRUMENT,
        strategy_registry={},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
    )
    event = CandleClosed(
        candle_id=CandleId("fixture-no-data-test"),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1900.00"),
        low=Price.from_str("1900.00"),
        close=Price.from_str("1900.00"),
        close_time=datetime(
            2019, 1, 1, 0, 0, tzinfo=UTC
        ),  # far outside any seeded data
    )

    no_trade = coordinator.handle_candle_closed(event)

    assert no_trade is not None
    assert no_trade.reason_codes == ("DATA_UNAVAILABLE",)


def test_enabled_strategy_not_in_registry_fails_explicitly(
    monkeypatch: pytest.MonkeyPatch, bus: EventBus, dataset_manifest_id: str
) -> None:
    """docs/05 Phase 1 exit: "unimplemented paths fail explicitly." An
    enabled strategy_id with no matching entry in the injected
    `strategy_registry` is a configuration error and must raise loudly,
    never silently skip the strategy."""
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: "poisoned-nonempty-config",
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _version: {"enabled_strategies": ["not-a-real-strategy"]},
    )
    coordinator = UltronCoordinator(
        clock=RealClock(),
        bus=bus,
        dataset_manifest_id=dataset_manifest_id,
        instrument=_INSTRUMENT,
        strategy_registry={},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
    )
    event = to_candle_closed_event(FIXTURE_CANDLES[0])

    with pytest.raises(KeyError, match="not-a-real-strategy"):
        coordinator.handle_candle_closed(event)
