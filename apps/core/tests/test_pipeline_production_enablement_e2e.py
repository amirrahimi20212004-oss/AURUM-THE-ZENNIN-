"""Production strategy enablement, and the first candidate to reach the
Risk Engine through the real coordinator.

**Why this file exists.** Before it, no production code path could enable a
strategy at all. `registry.ensure_phase1_empty_configuration_version` was the
only writer of a configuration version anywhere and it writes
`{"enabled_strategies": []}`; `UltronCoordinator` called that function *by
name*, so every run took the `NO_STRATEGIES_ENABLED` branch. Every strategy
evaluation this repository had ever performed got there by monkeypatching
`get_configuration_version_payload` — a test-only hook. `research_runner/
runner.py` states the same thing in production source: "there is no clean
production entry point that reaches FeatureEngine/RegimeEngine today".

`research.backtest`, `paper.broker` and `shadow.runner` all construct a
coordinator and all inherited that dead end, so nothing downstream of the
strategy layer — ranking, validation, risk, paper, shadow, attribution — had
ever seen a real signal.

These tests use `registry.register_configuration_version` and the coordinator's
`configuration_version` argument. **No monkeypatch, no test hook, no direct
strategy invocation.**

Requires a real Postgres with migrations applied.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import cast
from uuid import uuid4

import pytest
from aurum_contracts import (
    CandleClosed,
    CandleId,
    DecimalValue,
    Price,
    RunCompleted,
)

from aurum_core.common.clock import SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.intelligence import (
    DEFAULT_EMA_PERIOD,
    EMA_BURN_IN_MULTIPLE,
    bootstrap_feature_registry,
    get_latest_regime_record,
)
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.pipeline import (
    UltronCoordinator,
    bootstrap_strategy_registry,
    list_eligibility_results,
    list_ranking_results,
    resolve_trend_pullback_parameters,
)
from aurum_core.registry import (
    PHASE1_EMPTY_CONFIGURATION_VERSION,
    ConfigurationVersionConflictError,
    ensure_dataset_snapshot_manifest,
    get_configuration_version_payload,
    register_configuration_version,
)
from aurum_core.risk import AlwaysVetoRiskEvaluator
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from support.verified_candles import prepare_verified_candles


class _NeverCalledTradeSink:
    def handle_approved_candidate(self, **_kwargs: object) -> None:
        raise AssertionError("risk vetoes every candidate in this test")


def test_production_can_register_a_configuration_that_enables_a_strategy() -> None:
    version = f"e2e-cfg-{uuid4().hex[:8]}"
    assert (
        register_configuration_version(
            version=version,
            description="Trend Pullback enabled.",
            enabled_strategies=["trend_pullback"],
        )
        == version
    )
    assert get_configuration_version_payload(version) == {
        "enabled_strategies": ["trend_pullback"]
    }


def test_configuration_versions_are_immutable() -> None:
    """P-06: enabling or disabling a strategy is a new version, never an edit
    of the one a recorded fingerprint already resolves to."""
    version = f"e2e-cfg-{uuid4().hex[:8]}"
    register_configuration_version(
        version=version, description="first", enabled_strategies=["trend_pullback"]
    )
    # identical re-registration is a no-op read
    assert (
        register_configuration_version(
            version=version, description="again", enabled_strategies=["trend_pullback"]
        )
        == version
    )
    with pytest.raises(ConfigurationVersionConflictError, match="Register a new"):
        register_configuration_version(
            version=version, description="changed", enabled_strategies=[]
        )


def test_coordinator_default_is_still_the_empty_phase1_configuration() -> None:
    """Backwards compatibility: a caller that names no version behaves exactly
    as the coordinator did when it hard-coded that call."""
    coordinator = UltronCoordinator(
        clock=SimulatedClock(),
        bus=EventBus(),
        dataset_manifest_id="unused",
        instrument="XAU/USD-DEFAULT-CFG",
        strategy_registry={},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        trade_sink=_NeverCalledTradeSink(),
    )
    assert coordinator._configuration_version is None
    assert get_configuration_version_payload(PHASE1_EMPTY_CONFIGURATION_VERSION) == {
        "enabled_strategies": []
    }


_BASE = Decimal("1900.00")
_SLOPE = Decimal("0.25")  # per hour on the 1h leg


def _corpus(instrument: str, end: datetime) -> datetime:
    """A corpus real enough to satisfy every gate in front of the strategy.

    `ema_close_1h` needs `DEFAULT_EMA_PERIOD * EMA_BURN_IN_MULTIPLE` = 600 1h
    candles, so nothing shorter can tell "not warmed up yet" apart from a real
    rejection. The final four hours carry genuine swing structure, because
    DOC-14 L-01 requires a *confirmed* swing low (`k`=3 candles higher on each
    side) before the impulse — a monotonic ramp has none and L-01 correctly
    rejects it.

    Both timeframes are built from ONE continuous 1m path, so the 1h and 5m
    series cannot disagree (a second ingest with different content for the same
    minutes would be a dataset-identity conflict).
    """
    hours = DEFAULT_EMA_PERIOD * EMA_BURN_IN_MULTIPLE + 8
    h_start, h_end = end - timedelta(hours=hours), end - timedelta(hours=4)
    top = _BASE + _SLOPE * Decimal((h_end - h_start).total_seconds()) / Decimal(3600)

    def price(t: datetime) -> Decimal:
        if t < h_end:
            return _BASE + _SLOPE * Decimal((t - h_start).total_seconds()) / Decimal(
                3600
            )
        m = Decimal(int((t - h_end).total_seconds() // 60))
        if m <= 45:  # decline -> confirmed swing LOW at m=45
            return top - m * Decimal("0.1333")
        if m <= 165:  # impulse  -> confirmed swing HIGH at m=165 (leg 18.0)
            return top - Decimal(6) + (m - 45) * Decimal("0.15")
        if m <= 210:  # pullback -> retraces 7.2 of 18.0 = 40%, inside [r_min, r_max]
            return top + 12 - (m - 165) * Decimal("0.16")
        return top + Decimal("4.8") + (m - 210) * Decimal("0.12")  # resume

    def bars(start: datetime, stop: datetime) -> list[HistoricalBar]:
        out, t, spread = [], start, Decimal("0.05")
        while t < stop:
            p = price(t)
            o, hi, lo, c = (
                f"{p:.2f}",
                f"{p + spread:.2f}",
                f"{p - spread:.2f}",
                f"{p:.2f}",
            )
            out.append(
                HistoricalBar(
                    vendor="fake-test-vendor",
                    instrument=instrument,
                    resolution="1m",
                    open_time=t,
                    open=o,
                    high=hi,
                    low=lo,
                    close=c,
                    volume="100",
                    raw_payload={
                        "open": o,
                        "high": hi,
                        "low": lo,
                        "close": c,
                        "volume": "100",
                    },
                )
            )
            t += timedelta(minutes=1)
        return out

    prepare_verified_candles(
        instrument, h_start, end, target_timeframe="1h", bars=bars(h_start, end)
    )
    prepare_verified_candles(
        instrument, h_end, end, target_timeframe="5m", bars=bars(h_end, end)
    )
    return h_end


def test_first_candidate_reaches_risk_through_the_real_coordinator() -> None:
    """Data -> Features -> Regime -> Eligibility -> Strategy -> Candidate ->
    Validation -> Ranking -> Risk, with no monkeypatch anywhere.

    Slow (~3-4 min): the 600-candle 1h warm-up is what makes the result mean
    something. Nothing cheaper can distinguish a real rejection from WARMUP.
    """
    instrument = f"XAU/USD-E2E-{uuid4().hex[:8]}"
    end = datetime(2026, 8, 1, 0, 0, tzinfo=UTC)
    _corpus(instrument, end)

    bootstrap_feature_registry()
    bootstrap_strategy_registry()
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"e2e-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    config_version = register_configuration_version(
        version=f"e2e-cfg-{uuid4().hex[:8]}",
        description="Trend Pullback enabled for the end-to-end proof.",
        enabled_strategies=["trend_pullback"],
    )

    seen_eligible = False
    candidate_runs = 0
    for back in reversed(range(46)):
        evaluation_time = end - timedelta(minutes=5 * (back + 1))
        clock = SimulatedClock()
        clock.advance_to(evaluation_time)
        bus = EventBus()
        completed: list[RunCompleted] = []
        bus.subscribe(RunCompleted, completed.append)
        coordinator = UltronCoordinator(
            clock=clock,
            bus=bus,
            dataset_manifest_id=manifest_id,
            instrument=instrument,
            strategy_registry={"trend_pullback": TrendPullbackStrategy()},
            risk_evaluator=AlwaysVetoRiskEvaluator(),
            trade_sink=_NeverCalledTradeSink(),
            strategy_parameters={"trend_pullback": resolve_trend_pullback_parameters()},
            configuration_version=config_version,
        )
        no_trade = coordinator.handle_candle_closed(
            CandleClosed(
                candle_id=CandleId(f"e2e-{uuid4().hex[:8]}"),
                timeframe="5m",
                open=Price.from_str("1900.00"),
                high=Price.from_str("1900.01"),
                low=Price.from_str("1899.99"),
                close=Price.from_str("1900.00"),
                close_time=evaluation_time,
            )
        )
        correlation_id = str(completed[0].correlation_id)
        eligibility = [
            r
            for r in list_eligibility_results(correlation_id)
            if r["strategy_id"] == "trend_pullback"
        ]
        if eligibility and eligibility[0]["status"] == "eligible":
            seen_eligible = True
            record = get_latest_regime_record(
                instrument=instrument, evaluation_time=evaluation_time
            )
            assert record is not None and record.regime in ("bull_trend", "bear_trend")
        if no_trade is None:  # a candidate survived all the way to risk
            candidate_runs += 1
            assert list_ranking_results(correlation_id), "ranked candidate expected"
            assert completed[0].outcome == "vetoed"  # AlwaysVetoRiskEvaluator

    assert seen_eligible, "the strategy never became eligible on a warm corpus"
    assert candidate_runs >= 1, (
        "no candidate ever reached the Risk Engine. Every downstream capability "
        "— ranking, validation, risk, paper, shadow, attribution — is "
        "unfalsifiable until one does."
    )


# --- configuration_version must reach the coordinator from every caller -----
#
# `UltronCoordinator` gained `configuration_version` in c52cea4, but its three
# production callers were not updated, so all three silently kept the
# Milestone-1 empty config. Proven by execution before the fix: `run_backtest`
# over a corpus known to yield candidates replayed 48 events and returned
# `trades=()`, while `decisions.no_trade_records` showed
# `{NO_STRATEGIES_ENABLED}` x48 — a clean summary, a valid stream fingerprint,
# and nothing to distinguish it from "the strategy found no setups".
#
# That is the same defect class as F-A1: a fix that was correct at the
# definition and incomplete at the call sites.


def _threads_configuration_version(
    build: Callable[..., object], **kwargs: object
) -> None:
    version = f"cfg-thread-{uuid4().hex[:8]}"
    built = build(configuration_version=version, **kwargs)
    coordinator = cast("UltronCoordinator", getattr(built, "coordinator", built))
    assert coordinator._configuration_version == version
    default = build(**kwargs)
    default_coordinator = cast(
        "UltronCoordinator", getattr(default, "coordinator", default)
    )
    assert default_coordinator._configuration_version is None


def test_paper_coordinator_threads_the_configuration_version() -> None:
    from aurum_core.paper import build_paper_coordinator
    from aurum_core.risk import CostAssumptions, InstrumentMetadata

    now = datetime(2026, 9, 1, tzinfo=UTC)
    _threads_configuration_version(
        build_paper_coordinator,
        session_id=f"paper-{uuid4().hex[:8]}",
        clock=SimulatedClock(),
        instrument="XAU/USD-CFG-THREAD",
        provider="test",
        dataset_manifest_id="unused",
        strategy_registry={},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
        instrument_metadata=InstrumentMetadata(
            instrument="XAU/USD-CFG-THREAD",
            contract_size=DecimalValue.from_str("100"),
            tick_size=DecimalValue.from_str("0.01"),
            min_size=DecimalValue.from_str("0.01"),
            max_size=DecimalValue.from_str("50"),
            size_increment=DecimalValue.from_str("0.01"),
            margin_requirement_rate=DecimalValue.from_str("0.05"),
        ),
        cost_assumptions=CostAssumptions(
            spread=DecimalValue.from_str("0.02"),
            slippage=DecimalValue.from_str("0.01"),
            as_of=now,
        ),
        max_staleness_seconds=60,
    )


def test_shadow_coordinator_threads_the_configuration_version() -> None:
    from aurum_core.shadow import build_shadow_coordinator

    _threads_configuration_version(
        build_shadow_coordinator,
        session_id=f"shadow-{uuid4().hex[:8]}",
        clock=SimulatedClock(),
        instrument="XAU/USD-CFG-THREAD",
        dataset_manifest_id="unused",
        strategy_registry={},
        risk_evaluator=AlwaysVetoRiskEvaluator(),
    )


def _no_trade_reasons_since(marker: datetime) -> set[str]:
    """Reason codes recorded after `marker`. Keyed on `recorded_at`, not a
    surrogate id — `no_trade_records`' primary key is `record_id` (a string),
    so there is no monotonic integer to watermark against."""
    from sqlalchemy import text

    from aurum_core.pipeline.db import get_engine

    with get_engine().connect() as connection:
        rows = connection.execute(
            text(
                "SELECT reason_codes FROM decisions.no_trade_records "
                "WHERE recorded_at > :marker"
            ),
            {"marker": marker},
        ).fetchall()
    return {code for (codes,) in rows for code in codes}


def test_backtest_runs_the_strategy_only_when_a_configuration_enables_it() -> None:
    """The defect at its real call site, both directions.

    Deliberately uses a short corpus: the strategy cannot produce a candidate
    here, and it does not need to. What separates the two runs is *which
    branch the coordinator takes* — `NO_STRATEGIES_ENABLED` (no strategy was
    ever consulted) versus a real DOC-14 rule rejection (it was).
    """
    from aurum_core.research import CostModel, run_backtest

    instrument = f"XAU/USD-BT-CFG-{uuid4().hex[:8]}"
    end = datetime(2026, 9, 2, 0, 0, tzinfo=UTC)
    start = end - timedelta(minutes=5 * 12)
    prepare_verified_candles(instrument, start, end, target_timeframe="5m")
    bootstrap_feature_registry()
    bootstrap_strategy_registry()
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"bt-cfg-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    zero = DecimalValue.from_str("0")
    kwargs = {
        "instrument": instrument,
        "timeframe": "5m",
        "start": start,
        "end": end,
        "dataset_manifest_id": manifest_id,
        "strategy_registry": {"trend_pullback": TrendPullbackStrategy()},
        "risk_evaluator": AlwaysVetoRiskEvaluator(),
        "cost_model": CostModel(spread=zero, slippage=zero),
        "strategy_parameters": {"trend_pullback": resolve_trend_pullback_parameters()},
    }

    def reasons_after(**extra: object) -> set[str]:
        marker = datetime.now(UTC)
        run_backtest(**kwargs, **extra)  # type: ignore[arg-type]
        return _no_trade_reasons_since(marker)

    default_reasons = reasons_after()
    assert (
        "NO_STRATEGIES_ENABLED" in default_reasons
    ), "default must stay on the Milestone-1 empty config (backwards compatible)"

    enabled_reasons = reasons_after(
        configuration_version=register_configuration_version(
            version=f"bt-cfg-{uuid4().hex[:8]}",
            description="trend_pullback enabled",
            enabled_strategies=["trend_pullback"],
        )
    )
    assert (
        "NO_STRATEGIES_ENABLED" not in enabled_reasons
    ), f"the strategy was still never consulted: {sorted(enabled_reasons)}"
    assert (
        "STRATEGY_NO_TRADE" in enabled_reasons
    ), f"expected a real DOC-14 rule rejection, got {sorted(enabled_reasons)}"
