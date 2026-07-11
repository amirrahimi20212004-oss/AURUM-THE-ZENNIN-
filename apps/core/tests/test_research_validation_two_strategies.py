"""Milestone 6 Part D: runs both Trend Pullback and Failed Breakout
through the real, Milestone-4-built research pipeline
(`pipeline.UltronCoordinator` -> `research.experiments` ->
`research.validation`) honestly. B-06 (regime thresholds) remains open,
so `intelligence.RegimeEngine.classify()` always returns `"uncertain"`
— outside both strategies' `supported_regimes` — meaning every real
coordinator cycle produces `NoTradeRecorded`, never a trade. This is not
a test failure; it is the honest, current state of the system, verified
end-to-end rather than merely asserted. Consequently: zero closed
trades exist for either strategy, so the robustness stage (Monte
Carlo/bootstrap over trade R-multiples) cannot be attempted at all —
`research.robustness`'s own functions correctly refuse an empty input
rather than fabricate a result — and the honest terminal verdict is a
`"reject"` at that stage, not a fabricated `"proceed"`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from aurum_contracts import CandleClosed, CandleId, Price

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.common.clock import RealClock
from aurum_core.common.eventbus import EventBus
from aurum_core.pipeline import UltronCoordinator, list_eligibility_results
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.research import (
    compute_metrics,
    create_experiment,
    record_hypothesis_status,
    register_hypothesis,
    run_validation_pipeline,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION
from aurum_core.risk import AlwaysVetoRiskEvaluator
from aurum_core.strategies.failed_breakout import (
    STRATEGY_ID as FB_STRATEGY_ID,
)
from aurum_core.strategies.failed_breakout import (
    STRATEGY_VERSION as FB_STRATEGY_VERSION,
)
from aurum_core.strategies.failed_breakout import (
    FailedBreakoutStrategy,
)
from aurum_core.strategies.failed_breakout import (
    default_parameter_values as fb_default_parameter_values,
)
from aurum_core.strategies.trend_pullback import (
    STRATEGY_ID as TP_STRATEGY_ID,
)
from aurum_core.strategies.trend_pullback import (
    STRATEGY_VERSION as TP_STRATEGY_VERSION,
)
from aurum_core.strategies.trend_pullback import (
    TrendPullbackStrategy,
)
from aurum_core.strategies.trend_pullback import (
    default_parameter_values as tp_default_parameter_values,
)
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAU/USD-MILESTONE6-VALIDATION"


def _run_real_coordinator_and_count_no_trades(
    *, strategy_id: str, strategy_version: str, cycles: int
) -> int:
    """Drives the *real* `UltronCoordinator` (`RealClock`, real registry
    lookups, real `RegimeEngine`) over `cycles` closed candles for a
    single enabled strategy, returning how many cycles resolved to
    `NoTradeRecorded` — the genuine, observed activity count DOC-15's
    feasibility stage needs, not an assumed one."""
    start = datetime(2026, 1, 5, 15, 0, tzinfo=UTC)
    end = start + timedelta(minutes=5 * cycles)
    instrument = f"{_INSTRUMENT}-{strategy_id}-{uuid4().hex[:8]}"
    prepare_verified_candles(instrument, start, end)
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"m6-validation-{strategy_id}-{uuid4().hex[:8]}",
        row_count=1,
        created_by="test-suite",
    )

    strategy_instance = (
        TrendPullbackStrategy()
        if strategy_id == TP_STRATEGY_ID
        else FailedBreakoutStrategy()
    )
    strategy_params = (
        tp_default_parameter_values()
        if strategy_id == TP_STRATEGY_ID
        else fb_default_parameter_values()
    )

    class _NeverCalledTradeSink:
        def handle_approved_candidate(self, **_kwargs: object) -> None:
            raise AssertionError(
                "B-06 keeps both strategies ineligible; never approved"
            )

    monkeypatch = pytest.MonkeyPatch()
    config_version = f"m6-validation-config-{uuid4().hex[:8]}"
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
    try:
        bus = EventBus()
        coordinator = UltronCoordinator(
            clock=RealClock(),
            bus=bus,
            dataset_manifest_id=manifest_id,
            instrument=instrument,
            strategy_registry={strategy_id: strategy_instance},
            risk_evaluator=AlwaysVetoRiskEvaluator(),
            trade_sink=_NeverCalledTradeSink(),
            strategy_parameters={strategy_id: strategy_params},
        )
        no_trade_count = 0
        eligibility_status: str | None = None
        for i in range(cycles):
            close_time = start + timedelta(minutes=5 * (i + 1))
            event = CandleClosed(
                candle_id=CandleId(f"{instrument}-candle-{i}"),
                timeframe="5m",
                open=Price.from_str("1900.00"),
                high=Price.from_str("1900.01"),
                low=Price.from_str("1899.99"),
                close=Price.from_str("1900.00"),
                close_time=close_time,
            )
            outcome = coordinator.handle_candle_closed(event)
            if outcome is not None:
                no_trade_count += 1
                if eligibility_status is None:
                    rows = list_eligibility_results(str(outcome.correlation_id))
                    matching = [r for r in rows if r["strategy_id"] == strategy_id]
                    if matching:
                        eligibility_status = str(matching[0]["status"])
        # Confirms *why*: rejected at the regime gate (B-06), not some
        # unrelated wiring bug — the honest, specific reason this
        # milestone's task requires distinguishing.
        assert eligibility_status == "ineligible"
        return no_trade_count
    finally:
        monkeypatch.undo()


def _registered_hypothesis(*, statement: str) -> tuple[str, str]:
    hypothesis_id = f"H-M6-{uuid4().hex[:12]}"
    family_id = f"fam-m6-{uuid4().hex[:8]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        statement=statement,
        mechanism_reasoning="See docs/14 §1 / docs/24 §1.",
        source="human",
        registered_by="milestone-6",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )
    return hypothesis_id, family_id


@pytest.mark.parametrize(
    "strategy_id,strategy_version,statement",
    [
        (
            TP_STRATEGY_ID,
            TP_STRATEGY_VERSION,
            "DOC-14 Trend Pullback: pullback entries in an established trend offer structurally-defined risk.",
        ),
        (
            FB_STRATEGY_ID,
            FB_STRATEGY_VERSION,
            "DOC-24 Failed Breakout: a rejected sweep of a reference level offers a structurally-defined reversal entry.",
        ),
    ],
)
def test_real_strategy_runs_honestly_to_insufficient_evidence_or_reject(
    strategy_id: str, strategy_version: str, statement: str
) -> None:
    no_trade_count = _run_real_coordinator_and_count_no_trades(
        strategy_id=strategy_id, strategy_version=strategy_version, cycles=5
    )
    assert no_trade_count == 5  # every real cycle: NoTradeRecorded (B-06)

    hypothesis_id, family_id = _registered_hypothesis(statement=statement)
    experiment = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        strategy_id=strategy_id,
        strategy_version=strategy_version,
        parameter_set_version="v1",
        dataset_manifest_id="m6-validation-manifest",
        manifest_regions_read=("m6-validation-manifest",),
        feature_engine_version="v1",
        feature_vector_schema_version="fv-v2",
        regime_taxonomy_version="v1",
        regime_engine_version="v1",
        execution_model_version=EXECUTION_MODEL_VERSION,
        risk_profile_version="v0-research",
        application_commit_hash="milestone-6",
        random_seed=1,
        partition="in_sample",
        is_frictionless=False,
    )
    metrics = compute_metrics([], no_trade_count=no_trade_count)
    assert metrics.trade_count == 0

    report = run_validation_pipeline(experiment=experiment, metrics=metrics)

    # Feasibility passes — real activity (NoTradeRecorded) was observed,
    # this is not a "nothing happened at all" run.
    feasibility = next(s for s in report.stages if s.stage == "feasibility")
    assert feasibility.verdict == "proceed"

    # Every trade-dependent stage correctly reports insufficient
    # evidence rather than inventing a pass/fail — this is DOC-15's own
    # honest behavior with B-11 unset, exercised for real here.
    in_sample = next(s for s in report.stages if s.stage == "in_sample_exploration")
    assert in_sample.verdict == "insufficient_evidence"

    # Robustness cannot even be attempted — zero closed trades means
    # Monte Carlo/bootstrap over trade R-multiples has no input at all
    # (research.robustness's own functions refuse an empty sequence) —
    # the pipeline correctly stops here with "reject" rather than a
    # fabricated artifact.
    assert report.final_verdict == "reject"
    robustness = next(s for s in report.stages if s.stage == "robustness")
    assert robustness.verdict == "reject"
    assert report.contamination_status == "clean"
