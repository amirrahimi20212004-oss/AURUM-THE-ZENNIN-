"""`paper.broker` tests (docs/29 §2/§3; ADR-0014 Parts A/D): the
simulated broker's order/position/ledger lifecycle, driven both at the
unit level (direct `PaperBroker` construction + hand-built candidates,
for the order-acceptance/cancellation paths) and through a full
`pipeline.UltronCoordinator` run (for fills, exception handling, and
replay determinism — mirrors `test_shadow_runner.py`'s exact structure,
ADR-0013). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import CandleClosed, CandleId, DecimalValue, Price

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.common.clock import SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.marketdata import HistoricalReplayer
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.paper.broker import (
    PaperBroker,
    build_paper_coordinator,
    run_paper_cycle,
)
from aurum_core.paper.events import list_paper_events
from aurum_core.paper.ledger import compute_balances
from aurum_core.paper.positions import list_closed_positions, list_open_positions
from aurum_core.paper.session import (
    PaperSession,
    get_session_status,
    start_paper_session,
)
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.risk import RiskApproval, compute_candidate_params_hash
from aurum_core.risk.account import CostAssumptions, InstrumentMetadata
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from support.fixture_risk import AlwaysApproveRiskEvaluator
from support.fixture_strategies import (
    NullEffectStrategy,
    ensure_fixture_strategy_registered,
)
from support.verified_candles import prepare_verified_candles

_STARTING_BALANCE = Decimal("100000.00")


def _instrument_metadata(instrument: str) -> InstrumentMetadata:
    return InstrumentMetadata(
        instrument=instrument,
        contract_size=DecimalValue.from_str("100"),
        tick_size=DecimalValue.from_str("0.01"),
        min_size=DecimalValue.from_str("0.01"),
        max_size=DecimalValue.from_str("50"),
        size_increment=DecimalValue.from_str("0.01"),
        margin_requirement_rate=DecimalValue.from_str("0.05"),
    )


def _cost_assumptions(at: datetime) -> CostAssumptions:
    return CostAssumptions(
        spread=DecimalValue.from_str("0.30"),
        slippage=DecimalValue.from_str("0.10"),
        as_of=at,
        commission_flat=DecimalValue.from_str("2.00"),
    )


def _generate_bars(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    bars = []
    price = Decimal("1900.00")
    direction = 1
    current = start
    i = 0
    while current < end:
        if i % 8 == 0:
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
        i += 1
    return bars


def _new_session(*, label: str, start: datetime, instrument: str) -> PaperSession:
    return start_paper_session(
        provider="fixture",
        instrument=instrument,
        strategy_versions={f"fixture-{label}": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-fixture-{label}-{uuid4().hex[:8]}",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        starting_balance=DecimalValue.from_str(str(_STARTING_BALANCE)),
        account_currency="USD",
        instrument_metadata_ref=f"instr-ref-{label}-{uuid4().hex[:8]}",
        cost_assumptions_ref=f"cost-ref-{label}-{uuid4().hex[:8]}",
        max_staleness_seconds=600,
        start_time=start,
    )


# ---------------------------------------------------------------------
# Unit-level `PaperBroker` tests — direct construction, hand-built inputs
# ---------------------------------------------------------------------


def _candidate(
    *, strategy_id: str, direction: str, evaluation_time: datetime
) -> SetupCandidate:
    return SetupCandidate(
        strategy_id=strategy_id,
        strategy_version="v1",
        direction=direction,  # type: ignore[arg-type]
        entry_type="market",
        entry_price=DecimalValue.from_decimal(Decimal("1900.00"), scale=4),
        stop_price=DecimalValue.from_decimal(Decimal("1895.00"), scale=4),
        target_price=DecimalValue.from_decimal(Decimal("1910.00"), scale=4),
        entry_valid_until=evaluation_time + timedelta(minutes=30),
        trigger_candle_id="unit-trigger-candle",
        source_candle_ids=("unit-trigger-candle",),
        rule_trace=("UNIT_TEST_FIXTURE",),
        parameters_used=(),
        regime_record_ref=None,
        feature_vector_ref=None,
        evaluation_time=evaluation_time,
    )


def _risk_approval(
    candidate: SetupCandidate, *, evaluation_time: datetime
) -> RiskApproval:
    candidate_params_hash = compute_candidate_params_hash(candidate)
    zero = DecimalValue.from_str("0")
    return RiskApproval(
        candidate_params_hash=candidate_params_hash,
        risk_profile_version="test-fixture-v1",
        approved_size=DecimalValue.from_str("1"),
        approved_r_multiple=DecimalValue.from_str("2.0"),
        evaluated_at=evaluation_time,
        account_state_ref="test-fixture-no-account-state",
        instrument_metadata_ref="test-fixture-no-instrument-metadata",
        cost_assumptions_ref="test-fixture-no-cost-assumptions",
        entry_price=candidate.entry_price,
        stop_price=candidate.stop_price,
        target_price=candidate.target_price,
        stop_distance=DecimalValue.from_decimal(Decimal("5.00"), scale=4),
        risk_fraction=zero,
        cash_risk=zero,
        estimated_execution_cost=zero,
        margin_requirement=zero,
        resulting_total_open_risk=zero,
        calculation_fingerprint=f"test-fixture-fingerprint-{candidate_params_hash}",
    )


def test_broker_rejects_an_order_submitted_during_weekend_closure() -> None:
    instrument = f"XAU/USD-BROKER-UNIT-{uuid4().hex[:8]}"
    saturday = datetime(2026, 1, 10, 12, 0, tzinfo=UTC)
    session = _new_session(label="weekend", start=saturday, instrument=instrument)
    bus = EventBus()
    broker = PaperBroker(
        session_id=session.session_id,
        provider="fixture",
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(saturday),
        max_staleness_seconds=600,
        bus=bus,
    )
    candidate = _candidate(
        strategy_id="strat-a", direction="long", evaluation_time=saturday
    )
    risk_approval = _risk_approval(candidate, evaluation_time=saturday)
    broker.handle_approved_candidate(
        correlation_id="corr-1", candidate=candidate, risk_approval=risk_approval
    )
    events = list_paper_events(session.session_id)
    kinds = [e.kind for e in events]
    assert kinds == ["order_submitted", "order_rejected"]
    rejected_event = events[-1]
    assert rejected_event.payload["reason"] == "MARKET_CLOSED"
    assert list_open_positions(session.session_id) == ()


def test_broker_rejects_an_order_with_a_stale_last_known_price() -> None:
    instrument = f"XAU/USD-BROKER-UNIT-{uuid4().hex[:8]}"
    now = datetime(2026, 1, 8, 12, 0, tzinfo=UTC)
    session = _new_session(label="stale", start=now, instrument=instrument)
    bus = EventBus()
    broker = PaperBroker(
        session_id=session.session_id,
        provider="fixture",
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(now),
        max_staleness_seconds=60,
        bus=bus,
    )
    # Feed a candle far in the past so the broker's "last known close
    # time" is stale relative to the candidate below.
    bus.publish(
        CandleClosed(
            candle_id=CandleId("stale-candle"),
            timeframe="5m",
            open=Price.from_str("1900.00"),
            high=Price.from_str("1900.01"),
            low=Price.from_str("1899.99"),
            close=Price.from_str("1900.00"),
            close_time=now - timedelta(hours=2),
        )
    )
    candidate = _candidate(strategy_id="strat-a", direction="long", evaluation_time=now)
    risk_approval = _risk_approval(candidate, evaluation_time=now)
    broker.handle_approved_candidate(
        correlation_id="corr-1", candidate=candidate, risk_approval=risk_approval
    )
    events = list_paper_events(session.session_id, kind="order_rejected")
    assert len(events) == 1
    assert events[0].payload["reason"] == "STALE_PRICE"


def test_cancel_order_removes_a_still_pending_order() -> None:
    instrument = f"XAU/USD-BROKER-UNIT-{uuid4().hex[:8]}"
    now = datetime(2026, 1, 8, 12, 0, tzinfo=UTC)
    session = _new_session(label="cancel", start=now, instrument=instrument)
    bus = EventBus()
    broker = PaperBroker(
        session_id=session.session_id,
        provider="fixture",
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(now),
        max_staleness_seconds=600,
        bus=bus,
    )
    bus.publish(
        CandleClosed(
            candle_id=CandleId("acceptance-candle"),
            timeframe="5m",
            open=Price.from_str("1900.00"),
            high=Price.from_str("1900.01"),
            low=Price.from_str("1899.99"),
            close=Price.from_str("1900.00"),
            close_time=now,
        )
    )
    candidate = _candidate(strategy_id="strat-a", direction="long", evaluation_time=now)
    risk_approval = _risk_approval(candidate, evaluation_time=now)
    broker.handle_approved_candidate(
        correlation_id="corr-1", candidate=candidate, risk_approval=risk_approval
    )
    assert list_paper_events(session.session_id, kind="order_accepted")

    broker.cancel_order(
        candidate_params_hash=risk_approval.candidate_params_hash,
        reason="test-only cancellation",
        at=now,
    )
    cancelled = list_paper_events(session.session_id, kind="order_cancelled")
    assert len(cancelled) == 1
    assert cancelled[0].payload["reason"] == "test-only cancellation"


def test_cancel_order_is_a_no_op_for_an_unknown_hash() -> None:
    instrument = f"XAU/USD-BROKER-UNIT-{uuid4().hex[:8]}"
    now = datetime(2026, 1, 8, 12, 0, tzinfo=UTC)
    session = _new_session(label="cancel-noop", start=now, instrument=instrument)
    bus = EventBus()
    broker = PaperBroker(
        session_id=session.session_id,
        provider="fixture",
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(now),
        max_staleness_seconds=600,
        bus=bus,
    )
    broker.cancel_order(
        candidate_params_hash="never-submitted-hash", reason="irrelevant", at=now
    )
    assert list_paper_events(session.session_id, kind="order_cancelled") == ()


def test_position_closes_on_its_own_fill_candle() -> None:
    """DOC-11 §4.5 (doc-11-v2, docs/84 §9 F3): paper keeps parity with the
    backtest simulator — a market fill whose own candle reaches the stop
    is stopped out on that candle, not carried to the next one."""
    instrument = f"XAU/USD-BROKER-UNIT-{uuid4().hex[:8]}"
    now = datetime(2026, 1, 8, 12, 0, tzinfo=UTC)
    session = _new_session(label="fill-candle", start=now, instrument=instrument)
    bus = EventBus()
    broker = PaperBroker(
        session_id=session.session_id,
        provider="fixture",
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(now),
        max_staleness_seconds=600,
        bus=bus,
    )
    bus.publish(
        CandleClosed(
            candle_id=CandleId("acceptance-candle"),
            timeframe="5m",
            open=Price.from_str("1900.00"),
            high=Price.from_str("1900.01"),
            low=Price.from_str("1899.99"),
            close=Price.from_str("1900.00"),
            close_time=now,
        )
    )
    candidate = _candidate(strategy_id="strat-a", direction="long", evaluation_time=now)
    broker.handle_approved_candidate(
        correlation_id="corr-1",
        candidate=candidate,
        risk_approval=_risk_approval(candidate, evaluation_time=now),
    )
    bus.publish(
        CandleClosed(
            candle_id=CandleId("fill-and-stop-candle"),
            timeframe="5m",
            open=Price.from_str("1900.00"),
            high=Price.from_str("1901.00"),
            low=Price.from_str("1894.00"),
            close=Price.from_str("1895.50"),
            close_time=now + timedelta(minutes=5),
        )
    )
    assert list_open_positions(session.session_id) == ()
    closed = list_closed_positions(session.session_id)
    assert len(closed) == 1
    assert closed[0].outcome == "CLOSED_STOP"
    assert closed[0].exit_price == Decimal("1894.90")  # stop 1895 less slippage
    assert closed[0].holding_time_seconds == 0


# ---------------------------------------------------------------------
# Full-pipeline integration tests
# ---------------------------------------------------------------------


def _setup_pipeline_run(
    monkeypatch: pytest.MonkeyPatch, *, label: str
) -> tuple[PaperSession, str, str, datetime, datetime]:
    instrument = f"XAU/USD-PAPER-{label}-{uuid4().hex[:8]}"
    strategy_id = f"fixture-null-effect-paper-{label}-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    prepare_verified_candles(
        instrument, start, end, bars=_generate_bars(instrument, start, end)
    )
    ensure_fixture_strategy_registered(strategy_id)
    config_version = f"paper-{label}-config-{uuid4().hex[:8]}"
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": [strategy_id]},
    )
    session = _new_session(label=label, start=start, instrument=instrument)
    return session, instrument, strategy_id, start, end


def test_full_paper_run_fills_orders_and_updates_the_ledger(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session, instrument, strategy_id, start, end = _setup_pipeline_run(
        monkeypatch, label="full"
    )
    clock = SimulatedClock()
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"paper-full-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    bundle = build_paper_coordinator(
        session_id=session.session_id,
        clock=clock,
        instrument=instrument,
        provider="fixture",
        dataset_manifest_id=manifest_id,
        strategy_registry={strategy_id: NullEffectStrategy(strategy_id=strategy_id)},
        risk_evaluator=AlwaysApproveRiskEvaluator(
            risk_profile_version=session.risk_profile_version
        ),
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(start),
        max_staleness_seconds=600,
    )

    def dispatch(event: CandleClosed) -> None:
        run_paper_cycle(
            session_id=session.session_id,
            coordinator=bundle.coordinator,
            broker=bundle.broker,
            starting_balance=_STARTING_BALANCE,
            event=event,
        )

    bundle.bus.subscribe(CandleClosed, dispatch)
    replayer = HistoricalReplayer(clock=clock, bus=bundle.bus)
    replayer.replay(instrument=instrument, timeframe="5m", start=start, end=end)
    bundle.broker.resolve_unresolved_at_end_of_data(
        starting_balance=_STARTING_BALANCE, at=end
    )

    events = list_paper_events(session.session_id)
    kinds = {e.kind for e in events}
    assert "order_submitted" in kinds
    assert "order_accepted" in kinds
    assert "order_filled" in kinds
    assert "position_opened" in kinds
    assert "position_closed" in kinds
    assert "margin_reserved" in kinds
    assert "margin_released" in kinds

    assert list_open_positions(session.session_id) == ()
    closed = list_closed_positions(session.session_id)
    assert len(closed) > 0

    balances = compute_balances(session.session_id, starting_balance=_STARTING_BALANCE)
    assert balances.equity == balances.balance
    assert balances.floating_pnl == Decimal("0")
    assert balances.used_margin == Decimal("0")
    assert get_session_status(session.session_id) == "running"


def test_run_paper_cycle_raises_when_session_is_not_running(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session, instrument, strategy_id, start, _end = _setup_pipeline_run(
        monkeypatch, label="notrunning"
    )
    from aurum_core.paper.session import halt_paper_session

    clock = SimulatedClock()
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"paper-notrunning-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    bundle = build_paper_coordinator(
        session_id=session.session_id,
        clock=clock,
        instrument=instrument,
        provider="fixture",
        dataset_manifest_id=manifest_id,
        strategy_registry={strategy_id: NullEffectStrategy(strategy_id=strategy_id)},
        risk_evaluator=AlwaysApproveRiskEvaluator(),
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(start),
        max_staleness_seconds=600,
    )
    halt_paper_session(
        session_id=session.session_id, reason="pre-halted for test", at=start
    )

    event = CandleClosed(
        candle_id=CandleId("notrunning-candle-1"),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1900.01"),
        low=Price.from_str("1899.99"),
        close=Price.from_str("1900.00"),
        close_time=start + timedelta(minutes=5),
    )
    with pytest.raises(RuntimeError, match="not 'running'"):
        run_paper_cycle(
            session_id=session.session_id,
            coordinator=bundle.coordinator,
            broker=bundle.broker,
            starting_balance=_STARTING_BALANCE,
            event=event,
        )


def test_run_paper_cycle_cancels_pending_orders_and_halts_on_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """docs/29 §2.3/§2.4 — mirrors `shadow.runner.run_shadow_cycle`'s
    exact exception-handling shape: a genuine pipeline exception (never a
    normal reject/expire/veto) is caught, every still-`ACCEPTED` order is
    cancelled, the session is halted, and the exception is re-raised."""

    class _ExplodingStrategy:
        strategy_version = "v1"

        def __init__(self, strategy_id: str) -> None:
            self.strategy_id = strategy_id

        def evaluate(self, context: StrategyContext) -> SetupCandidate | NoTrade:
            raise RuntimeError("simulated strategy failure")

    session, instrument, _strategy_id, start, _end = _setup_pipeline_run(
        monkeypatch, label="exploding"
    )
    exploding_id = f"fixture-exploding-paper-{uuid4().hex[:8]}"
    ensure_fixture_strategy_registered(exploding_id)
    config_version = f"paper-exploding-config-{uuid4().hex[:8]}"
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": [exploding_id]},
    )

    clock = SimulatedClock()
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"paper-exploding-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    bundle = build_paper_coordinator(
        session_id=session.session_id,
        clock=clock,
        instrument=instrument,
        provider="fixture",
        dataset_manifest_id=manifest_id,
        strategy_registry={exploding_id: _ExplodingStrategy(exploding_id)},
        risk_evaluator=AlwaysApproveRiskEvaluator(),
        instrument_metadata=_instrument_metadata(instrument),
        cost_assumptions=_cost_assumptions(start),
        max_staleness_seconds=600,
    )

    event = CandleClosed(
        candle_id=CandleId("exploding-candle-1"),
        timeframe="5m",
        open=Price.from_str("1900.00"),
        high=Price.from_str("1900.01"),
        low=Price.from_str("1899.99"),
        close=Price.from_str("1900.00"),
        close_time=start + timedelta(minutes=5),
    )
    with pytest.raises(RuntimeError, match="simulated strategy failure"):
        run_paper_cycle(
            session_id=session.session_id,
            coordinator=bundle.coordinator,
            broker=bundle.broker,
            starting_balance=_STARTING_BALANCE,
            event=event,
        )

    assert get_session_status(session.session_id) == "halted"


def test_replay_of_identical_inputs_produces_equivalent_decision_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Determinism: two independent paper sessions driven by identical
    market data, strategy, and risk evaluator must record the same
    sequence of event kinds."""
    instrument = f"XAU/USD-PAPER-DETERMINISM-{uuid4().hex[:8]}"
    strategy_id = f"fixture-null-effect-paper-determinism-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    bars = _generate_bars(instrument, start, end)
    prepare_verified_candles(instrument, start, end, bars=bars)
    ensure_fixture_strategy_registered(strategy_id)
    config_version = f"paper-determinism-config-{uuid4().hex[:8]}"
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": [strategy_id]},
    )
    risk_profile_version = f"test-fixture-determinism-{uuid4().hex[:8]}"
    instrument_metadata = _instrument_metadata(instrument)
    cost_assumptions = _cost_assumptions(start)

    def run_once(label: str) -> tuple[str, ...]:
        session = start_paper_session(
            provider="fixture",
            instrument=instrument,
            strategy_versions={strategy_id: "v1"},
            feature_engine_version="fe-v1",
            feature_vector_schema_version="fv-v3",
            risk_profile_version=risk_profile_version,
            system_version="aurum-core-v1",
            application_commit_hash="deadbeef",
            starting_balance=DecimalValue.from_str(str(_STARTING_BALANCE)),
            account_currency="USD",
            instrument_metadata_ref=f"instr-ref-{label}",
            cost_assumptions_ref=f"cost-ref-{label}",
            max_staleness_seconds=600,
            start_time=start,
        )
        clock = SimulatedClock()
        manifest_id = ensure_dataset_snapshot_manifest(
            instrument=instrument,
            content_hash=f"paper-determinism-{label}-{uuid4().hex[:8]}",
            row_count=1,
            created_by="test-suite",
        )
        bundle = build_paper_coordinator(
            session_id=session.session_id,
            clock=clock,
            instrument=instrument,
            provider="fixture",
            dataset_manifest_id=manifest_id,
            strategy_registry={
                strategy_id: NullEffectStrategy(strategy_id=strategy_id)
            },
            risk_evaluator=AlwaysApproveRiskEvaluator(
                risk_profile_version=risk_profile_version
            ),
            instrument_metadata=instrument_metadata,
            cost_assumptions=cost_assumptions,
            max_staleness_seconds=600,
        )

        def dispatch(event: CandleClosed) -> None:
            run_paper_cycle(
                session_id=session.session_id,
                coordinator=bundle.coordinator,
                broker=bundle.broker,
                starting_balance=_STARTING_BALANCE,
                event=event,
            )

        bundle.bus.subscribe(CandleClosed, dispatch)
        replayer = HistoricalReplayer(clock=clock, bus=bundle.bus)
        replayer.replay(instrument=instrument, timeframe="5m", start=start, end=end)
        bundle.broker.resolve_unresolved_at_end_of_data(
            starting_balance=_STARTING_BALANCE, at=end
        )
        events = list_paper_events(session.session_id)
        return tuple(e.kind for e in events)

    first_kinds = run_once("first")
    second_kinds = run_once("second")
    assert first_kinds == second_kinds
    assert len(first_kinds) > 0
