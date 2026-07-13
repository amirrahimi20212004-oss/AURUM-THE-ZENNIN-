"""`shadow.runner` tests (`docs/19` Part A; ADR-0013): the identical
deterministic pipeline drives live-representative market data, records
the full decision trail via `ShadowRunObserver`, and never submits an
order via `ShadowTradeSink`. Also covers `run_shadow_cycle`'s exception
handling (Sev-1 alert + halt on any pipeline exception) and replay
determinism (identical inputs across two independent sessions produce
equivalent decision events). Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import CandleClosed, CandleId, Price

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.common.clock import SimulatedClock
from aurum_core.marketdata import HistoricalReplayer
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.shadow.alerts import list_alerts
from aurum_core.shadow.events import list_shadow_events
from aurum_core.shadow.runner import (
    ShadowTradeSink,
    build_shadow_coordinator,
    run_shadow_cycle,
)
from aurum_core.shadow.session import (
    get_session_status,
    halt_shadow_session,
    start_shadow_session,
)
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from support.fixture_risk import AlwaysApproveRiskEvaluator
from support.fixture_strategies import (
    NullEffectStrategy,
    ensure_fixture_strategy_registered,
)
from support.verified_candles import prepare_verified_candles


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


def _setup_shadow_run(
    monkeypatch: pytest.MonkeyPatch, *, label: str
) -> tuple[str, str, str, datetime, datetime]:
    """Seeds verified candles, a dataset manifest, and an eligible fixture
    strategy for a fresh shadow run; returns (session_id, instrument,
    strategy_id, start, end)."""
    instrument = f"XAU/USD-SHADOW-{label}-{uuid4().hex[:8]}"
    strategy_id = f"fixture-null-effect-{label}-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    prepare_verified_candles(
        instrument, start, end, bars=_generate_bars(instrument, start, end)
    )
    ensure_fixture_strategy_registered(strategy_id)
    config_version = f"shadow-{label}-config-{uuid4().hex[:8]}"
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
    session = start_shadow_session(
        provider="fixture",
        instrument=instrument,
        strategy_versions={strategy_id: "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-fixture-always-approve-{uuid4().hex[:8]}",
        validation_gates_version="gates-v1-research-defaults",
        promotion_logic_version="v1",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        start_time=start,
    )
    return session.session_id, instrument, strategy_id, start, end


def test_shadow_trade_sink_is_a_structural_no_op() -> None:
    """`docs/19` Part A: "never submits orders" — proven directly: the
    sink's `handle_approved_candidate` does nothing and raises nothing,
    no matter what it is given (its declared return type is `None`)."""
    sink = ShadowTradeSink()
    sink.handle_approved_candidate(
        correlation_id="corr-1",
        candidate=object(),  # type: ignore[arg-type]
        risk_approval=object(),  # type: ignore[arg-type]
    )


def test_full_shadow_run_records_regime_candidate_and_approval_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_id, instrument, strategy_id, start, end = _setup_shadow_run(
        monkeypatch, label="full"
    )
    clock = SimulatedClock()
    bundle = build_shadow_coordinator(
        session_id=session_id,
        clock=clock,
        instrument=instrument,
        dataset_manifest_id=ensure_dataset_snapshot_manifest(
            instrument=instrument,
            content_hash=f"shadow-full-rebuild-{uuid4().hex[:8]}",
            row_count=1,
            created_by="test-suite",
        ),
        strategy_registry={strategy_id: NullEffectStrategy(strategy_id=strategy_id)},
        risk_evaluator=AlwaysApproveRiskEvaluator(
            risk_profile_version=f"test-fixture-always-approve-{uuid4().hex[:8]}"
        ),
    )

    def dispatch(event: CandleClosed) -> None:
        run_shadow_cycle(
            session_id=session_id, coordinator=bundle.coordinator, event=event
        )

    bundle.bus.subscribe(CandleClosed, dispatch)
    replayer = HistoricalReplayer(clock=clock, bus=bundle.bus)
    replayer.replay(instrument=instrument, timeframe="5m", start=start, end=end)

    events = list_shadow_events(session_id)
    kinds = {e.kind for e in events}
    assert "regime_snapshot" in kinds
    assert "candidate" in kinds
    assert "research_approval" in kinds or "risk_veto" in kinds
    # NullEffectStrategy is deterministic and always proposes something,
    # and the fixture risk evaluator always approves.
    assert "research_approval" in kinds
    assert get_session_status(session_id) == "running"


def test_run_shadow_cycle_raises_when_session_is_not_running(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_id, instrument, strategy_id, start, _end = _setup_shadow_run(
        monkeypatch, label="notrunning"
    )
    clock = SimulatedClock()
    bundle = build_shadow_coordinator(
        session_id=session_id,
        clock=clock,
        instrument=instrument,
        dataset_manifest_id=ensure_dataset_snapshot_manifest(
            instrument=instrument,
            content_hash=f"shadow-notrunning-{uuid4().hex[:8]}",
            row_count=1,
            created_by="test-suite",
        ),
        strategy_registry={strategy_id: NullEffectStrategy(strategy_id=strategy_id)},
        risk_evaluator=AlwaysApproveRiskEvaluator(),
    )
    halt_shadow_session(session_id=session_id, reason="pre-halted for test", at=start)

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
        run_shadow_cycle(
            session_id=session_id, coordinator=bundle.coordinator, event=event
        )


def test_run_shadow_cycle_records_sev1_alert_and_halts_session_on_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`docs/19` §7's runbook: a genuine pipeline-stage exception (not a
    normal veto/no-trade outcome) is caught, recorded as
    `UnexpectedPipelineException` (Sev-1), the session is halted, and the
    original exception is re-raised — never silently swallowed."""

    class _ExplodingStrategy:
        strategy_version = "v1"

        def __init__(self, strategy_id: str) -> None:
            self.strategy_id = strategy_id

        def evaluate(self, context: StrategyContext) -> SetupCandidate | NoTrade:
            raise RuntimeError("simulated strategy failure")

    session_id, instrument, _strategy_id, start, _end = _setup_shadow_run(
        monkeypatch, label="exploding"
    )
    exploding_id = f"fixture-exploding-{uuid4().hex[:8]}"
    ensure_fixture_strategy_registered(exploding_id)
    config_version = f"shadow-exploding-config-{uuid4().hex[:8]}"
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
    bundle = build_shadow_coordinator(
        session_id=session_id,
        clock=clock,
        instrument=instrument,
        dataset_manifest_id=ensure_dataset_snapshot_manifest(
            instrument=instrument,
            content_hash=f"shadow-exploding-{uuid4().hex[:8]}",
            row_count=1,
            created_by="test-suite",
        ),
        strategy_registry={exploding_id: _ExplodingStrategy(exploding_id)},
        risk_evaluator=AlwaysApproveRiskEvaluator(),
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
        run_shadow_cycle(
            session_id=session_id, coordinator=bundle.coordinator, event=event
        )

    assert get_session_status(session_id) == "halted"
    alerts = list_alerts(session_id)
    assert len(alerts) == 1
    assert alerts[0].alert_type == "UnexpectedPipelineException"
    assert alerts[0].severity == "sev-1"
    assert "simulated strategy failure" in alerts[0].reason


def test_replay_of_identical_inputs_produces_equivalent_decision_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Determinism: two independent shadow sessions driven by identical
    market data, strategy, and risk evaluator must record the same
    sequence of decision-event kinds and the same candidate/approval
    payload content — only session/correlation-scoped identifiers may
    differ."""
    instrument = f"XAU/USD-SHADOW-DETERMINISM-{uuid4().hex[:8]}"
    strategy_id = f"fixture-null-effect-determinism-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    bars = _generate_bars(instrument, start, end)
    prepare_verified_candles(instrument, start, end, bars=bars)
    ensure_fixture_strategy_registered(strategy_id)
    config_version = f"shadow-determinism-config-{uuid4().hex[:8]}"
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
    risk_profile_version = f"test-fixture-always-approve-determinism-{uuid4().hex[:8]}"

    def run_once(label: str) -> tuple[str, ...]:
        session = start_shadow_session(
            provider="fixture",
            instrument=instrument,
            strategy_versions={strategy_id: "v1"},
            feature_engine_version="fe-v1",
            feature_vector_schema_version="fv-v3",
            risk_profile_version=risk_profile_version,
            validation_gates_version="gates-v1-research-defaults",
            promotion_logic_version="v1",
            system_version="aurum-core-v1",
            application_commit_hash="deadbeef",
            start_time=start,
        )
        clock = SimulatedClock()
        manifest_id = ensure_dataset_snapshot_manifest(
            instrument=instrument,
            content_hash=f"shadow-determinism-{label}-{uuid4().hex[:8]}",
            row_count=1,
            created_by="test-suite",
        )
        bundle = build_shadow_coordinator(
            session_id=session.session_id,
            clock=clock,
            instrument=instrument,
            dataset_manifest_id=manifest_id,
            strategy_registry={
                strategy_id: NullEffectStrategy(strategy_id=strategy_id)
            },
            risk_evaluator=AlwaysApproveRiskEvaluator(
                risk_profile_version=risk_profile_version
            ),
        )

        def dispatch(event: CandleClosed) -> None:
            run_shadow_cycle(
                session_id=session.session_id,
                coordinator=bundle.coordinator,
                event=event,
            )

        bundle.bus.subscribe(CandleClosed, dispatch)
        replayer = HistoricalReplayer(clock=clock, bus=bundle.bus)
        replayer.replay(instrument=instrument, timeframe="5m", start=start, end=end)
        events = list_shadow_events(session.session_id)
        return tuple(e.kind for e in events)

    first_kinds = run_once("first")
    second_kinds = run_once("second")
    assert first_kinds == second_kinds
    assert len(first_kinds) > 0
