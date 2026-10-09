"""`pipeline.coordinator`'s `required_features` version resolution.

**Why this file exists.** The coordinator hard-coded `version="v1"` when
resolving every entry in a strategy's `required_features`. `ema_close_1h`
went `v1` -> `v2` (`c6bb8f0`), no `v1` row for it has ever been written,
and `FeatureView.feature` matches `definition_version` exactly — so the
lookup could never resolve, on any corpus, at any warm-up depth. Trend
Pullback was therefore permanently and silently ineligible: it simply
produced nothing, which `docs/14` §21 names as the exact symptom to
watch for ("distinguishes 'no setups' from 'silently broken'").

The existing pipeline tests could not catch it. `test_pipeline_
coordinator_multistrategy.py` asserts `"NOT_LIVE_ELIGIBLE" in
reason_codes` under a `RealClock`, and `eligibility.evaluate_eligibility`
returns at that check *before* the feature gate is ever reached; the
fixture strategy used elsewhere declares `required_features=[]`. Both
pass whether or not this defect is present.

Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid4

import pytest
from aurum_contracts import CandleClosed, CandleId, Price, RunCompleted

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.common.clock import SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.intelligence import (
    CURRENT_FEATURE_VERSIONS,
    DEFAULT_EMA_PERIOD,
    EMA_BURN_IN_MULTIPLE,
    FeatureEngine,
    bootstrap_feature_registry,
    build_feature_view,
)
from aurum_core.pipeline import (
    UltronCoordinator,
    bootstrap_strategy_registry,
    list_eligibility_results,
    resolve_trend_pullback_parameters,
)
from aurum_core.pipeline.coordinator import (
    _UNKNOWN_FEATURE_STATUS,
    _resolve_feature_status,
)
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.risk import AlwaysVetoRiskEvaluator
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from support.verified_candles import prepare_verified_candles


class _NeverCalledTradeSink:
    def handle_approved_candidate(self, **_kwargs: object) -> None:
        raise AssertionError("no candidate should be approved in this test")


def _instrument(tag: str) -> str:
    return f"XAU/USD-FVR-{tag}-{uuid4().hex[:8]}"


def test_resolver_reads_every_version_from_the_engine_not_a_literal() -> None:
    """The drift guard: whatever version the engine declares for a
    feature is the version the coordinator must ask for. If a future bump
    moves any feature off its current version and the coordinator is not
    reading `CURRENT_FEATURE_VERSIONS`, this fails."""
    assert CURRENT_FEATURE_VERSIONS["ema_close_1h"] != "v1", (
        "This test is only meaningful while at least one feature sits off "
        "'v1' — that is the case the hard-coded literal got wrong."
    )
    instrument = _instrument("DRIFT")
    start = datetime(2026, 4, 1, 0, 0, tzinfo=UTC)
    prepare_verified_candles(instrument, start, start + timedelta(minutes=30))
    evaluation_time = start + timedelta(minutes=25)
    FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    ).evaluate(dataset_versions="fvr-test")
    view = build_feature_view(evaluation_time=evaluation_time)

    # Every engine-declared feature must resolve to *something* the engine
    # actually wrote — never the "UNAVAILABLE" a wrong version produces.
    for feature_id in CURRENT_FEATURE_VERSIONS:
        status = _resolve_feature_status(
            view, feature_id=feature_id, instrument=instrument
        )
        assert status != "UNAVAILABLE", (
            f"{feature_id!r} resolved to UNAVAILABLE. The coordinator asked for "
            f"a version the engine never wrote — it must read "
            f"CURRENT_FEATURE_VERSIONS[{feature_id!r}] "
            f"(= {CURRENT_FEATURE_VERSIONS[feature_id]!r}), not a literal."
        )


def test_non_v1_feature_resolves_where_a_hardcoded_v1_could_not() -> None:
    """The specific regression. `ema_close_1h` is `v2`; asking for `v1`
    returns nothing at all, which is what made the strategy permanently
    ineligible."""
    instrument = _instrument("EMA")
    start = datetime(2026, 4, 2, 0, 0, tzinfo=UTC)
    prepare_verified_candles(instrument, start, start + timedelta(minutes=30))
    evaluation_time = start + timedelta(minutes=25)
    FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    ).evaluate(dataset_versions="fvr-test")
    view = build_feature_view(evaluation_time=evaluation_time)

    # What the coordinator does now: reads the engine's own version.
    assert (
        _resolve_feature_status(view, feature_id="ema_close_1h", instrument=instrument)
        != "UNAVAILABLE"
    )
    # What it used to do: a literal "v1" — no such row has ever existed.
    assert (
        view.feature(feature_id="ema_close_1h", version="v1", instrument=instrument)
        is None
    ), "a v1 row for ema_close_1h would invalidate this regression's premise"


def test_unknown_feature_id_fails_safe_without_guessing_a_version() -> None:
    """No silent fallback and no magic default: a strategy requiring a
    feature the engine does not define is never treated as satisfiable."""
    instrument = _instrument("UNKNOWN")
    status = _resolve_feature_status(
        build_feature_view(evaluation_time=datetime(2026, 4, 3, tzinfo=UTC)),
        feature_id=f"no-such-feature-{uuid4().hex[:8]}",
        instrument=instrument,
    )
    assert status == _UNKNOWN_FEATURE_STATUS
    assert status != "OK"  # fail-closed: never eligible on an unknown feature


def test_trend_pullback_clears_the_feature_gate_through_the_real_coordinator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """End-to-end, through `UltronCoordinator` on the research path.

    This is the coverage whose absence let the defect ship. It needs a
    genuinely warm corpus — `ema_close_1h` requires `DEFAULT_EMA_PERIOD *
    EMA_BURN_IN_MULTIPLE` = 600 1h candles — because the whole point is to
    distinguish "not warmed up yet" (`WARMUP`, transient) from "asked for
    a version that does not exist" (`UNAVAILABLE`, permanent). A short
    fixture cannot tell those apart: both are non-`"OK"`.

    `SimulatedClock` is required, not incidental: `evaluate_eligibility`
    returns at `NOT_LIVE_ELIGIBLE` before the feature gate whenever
    `clock_mode == "real"` and the strategy is not live-eligible, so the
    research path is the only one that reaches the check at all.
    """
    instrument = _instrument("E2E")
    end = datetime(2026, 5, 1, 0, 0, tzinfo=UTC)
    warmup_hours = DEFAULT_EMA_PERIOD * EMA_BURN_IN_MULTIPLE
    prepare_verified_candles(
        instrument, end - timedelta(hours=warmup_hours + 2), end, target_timeframe="1h"
    )
    prepare_verified_candles(
        instrument, end - timedelta(minutes=5 * 40), end, target_timeframe="5m"
    )
    evaluation_time = end - timedelta(minutes=5)

    bootstrap_feature_registry()
    bootstrap_strategy_registry()
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"fvr-e2e-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )
    config_version = f"fvr-e2e-config-{uuid4().hex[:8]}"
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": ["trend_pullback"]},
    )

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
    )
    coordinator.handle_candle_closed(
        CandleClosed(
            candle_id=CandleId(f"fvr-e2e-{uuid4().hex[:8]}"),
            timeframe="5m",
            open=Price.from_str("1900.00"),
            high=Price.from_str("1900.01"),
            low=Price.from_str("1899.99"),
            close=Price.from_str("1900.00"),
            close_time=evaluation_time,
        )
    )

    assert len(completed) == 1
    row = next(
        r
        for r in list_eligibility_results(str(completed[0].correlation_id))
        if r["strategy_id"] == "trend_pullback"
    )
    reason_codes = cast("tuple[str, ...]", row["reason_codes"])
    assert "REQUIRED_FEATURES_UNAVAILABLE" not in reason_codes, (
        f"the feature gate rejected a fully warmed corpus: {reason_codes}. "
        f"Every required feature resolved to something other than OK — the "
        f"defect this file exists to prevent."
    )
