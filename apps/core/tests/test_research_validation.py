"""`research.validation` — DOC-15 §7 stage pipeline, trial accounting,
holdout gate, contamination detection; and the AC-15-6 dry-run proof
("a deliberately null hypothesis... ends in reject/insufficient
evidence"). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.research import (
    CostModel,
    compute_metrics,
    create_experiment,
    record_hypothesis_status,
    register_hypothesis,
    run_backtest,
    run_validation_pipeline,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION
from aurum_core.research.validation import (
    check_contamination,
    check_holdout,
    check_multiplicity,
)
from support.fixture_risk import AlwaysApproveRiskEvaluator
from support.fixture_strategies import (
    NullEffectStrategy,
    OverfitStrategy,
    ensure_fixture_strategy_registered,
)
from support.marketdata_fake_adapter import generate_1m_bars
from support.verified_candles import prepare_verified_candles

_INSTRUMENT = "XAU/USD-VALIDATION-TEST"

_BASE_KWARGS: dict[str, Any] = {
    "strategy_id": "fixture-null-effect",
    "strategy_version": "v1",
    "parameter_set_version": "v1",
    "feature_engine_version": "v1",
    "feature_vector_schema_version": "fv-v1",
    "regime_taxonomy_version": "v1",
    "regime_engine_version": "v1",
    "execution_model_version": EXECUTION_MODEL_VERSION,
    "risk_profile_version": "test-v1",
    "application_commit_hash": "deadbeef",
    "random_seed": 1,
    "is_frictionless": False,
}


def _registered_hypothesis() -> tuple[str, str]:
    hypothesis_id = f"H-TEST-{uuid4().hex[:12]}"
    family_id = f"fam-{uuid4().hex[:8]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        statement="Test.",
        mechanism_reasoning="Test.",
        source="human",
        registered_by="test-suite",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )
    return hypothesis_id, family_id


def test_frictionless_run_cannot_advance_past_feasibility() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    experiment = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="in_sample",
        **{**_BASE_KWARGS, "is_frictionless": True},
    )
    metrics = compute_metrics([])
    report = run_validation_pipeline(experiment=experiment, metrics=metrics)
    assert report.final_verdict == "insufficient_evidence"
    assert report.stages[0].stage == "cost_realism"
    assert "FRICTIONLESS_RUN_CANNOT_ADVANCE" in report.stages[0].reasons[0]


def test_multiplicity_reports_true_trial_count() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    for _ in range(3):
        create_experiment(
            hypothesis_id=hypothesis_id,
            family_id=family_id,
            dataset_manifest_id="m1",
            manifest_regions_read=("m1",),
            partition="in_sample",
            **_BASE_KWARGS,
        )
    result = check_multiplicity(family_id)
    assert f"N={3}" in result.reasons[0]


def test_holdout_gate_insufficient_before_any_unlock() -> None:
    _, family_id = _registered_hypothesis()
    result = check_holdout(family_id)
    assert result.verdict == "insufficient_evidence"


def test_holdout_gate_rejects_a_second_unlock() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    for _ in range(2):
        create_experiment(
            hypothesis_id=hypothesis_id,
            family_id=family_id,
            dataset_manifest_id="m1",
            manifest_regions_read=("m1",),
            partition="holdout",
            **_BASE_KWARGS,
        )
    result = check_holdout(family_id)
    assert result.verdict == "reject"
    assert "docs/15 §5.4" in result.reasons[0]


def test_contamination_clean_when_no_holdout_touched() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="in_sample",
        **_BASE_KWARGS,
    )
    assert check_contamination(family_id) == "clean"


def test_contamination_detected_when_non_holdout_trial_reads_holdout_manifest() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="holdout-manifest",
        manifest_regions_read=("holdout-manifest",),
        partition="holdout",
        **_BASE_KWARGS,
    )
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="in-sample-manifest",
        manifest_regions_read=(
            "holdout-manifest",
        ),  # contamination: read the holdout region early
        partition="in_sample",
        **_BASE_KWARGS,
    )
    assert check_contamination(family_id) == "contaminated"


def test_null_effect_dry_run_never_reaches_proceed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-15-6: 'A dry-run of the full lifecycle on a deliberately null
    hypothesis (known no-effect fixture) ends in reject/insufficient
    evidence — the framework must be demonstrated capable of saying no
    before it is trusted to say yes.'"""
    start = datetime(2026, 1, 7, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    prepare_verified_candles(
        _INSTRUMENT, start, end, bars=generate_1m_bars(_INSTRUMENT, start, end)
    )
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash="ac-15-6-null-effect",
        row_count=1,
        created_by="test-suite",
    )
    ensure_fixture_strategy_registered("fixture-null-effect")
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: "ac-15-6-config",
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": ["fixture-null-effect"]},
    )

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
    metrics = compute_metrics(summary.trades)

    hypothesis_id, family_id = _registered_hypothesis()
    experiment = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id=manifest_id,
        manifest_regions_read=(manifest_id,),
        partition="in_sample",
        **_BASE_KWARGS,
    )
    report = run_validation_pipeline(experiment=experiment, metrics=metrics)
    # "insufficient_evidence"/"reject" both satisfy AC-15-6; "proceed" is
    # excluded by construction (B-11 unset) — the `in` check below is the
    # complete proof, so no separate `!= "proceed"` assertion is needed.
    assert report.final_verdict in ("insufficient_evidence", "reject")


def test_overfit_strategy_cannot_read_into_holdout_region(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """task scope item 11: 'Prove final holdout or robustness gates
    reject them.' The overfit fixture 'memorizes' timestamps inside a
    declared holdout region; the holdout gate refuses to run there at
    all, regardless of what the strategy would have done."""
    from aurum_core.research import HoldoutViolationError

    start = datetime(2026, 1, 7, 2, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    holdout_start = start + timedelta(minutes=20)
    prepare_verified_candles(
        _INSTRUMENT, start, end, bars=generate_1m_bars(_INSTRUMENT, start, end)
    )
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=_INSTRUMENT,
        content_hash="overfit-holdout-test",
        row_count=1,
        created_by="test-suite",
        holdout_start=holdout_start,
    )
    ensure_fixture_strategy_registered("fixture-overfit")
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: "overfit-config",
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": ["fixture-overfit"]},
    )
    memorized = frozenset({start + timedelta(minutes=25)})  # inside the holdout region

    with pytest.raises(HoldoutViolationError):
        run_backtest(
            instrument=_INSTRUMENT,
            timeframe="5m",
            start=start,
            end=end,
            dataset_manifest_id=manifest_id,
            strategy_registry={
                "fixture-overfit": OverfitStrategy(memorized_timestamps=memorized)
            },
            risk_evaluator=AlwaysApproveRiskEvaluator(),
            cost_model=CostModel(
                spread=DecimalValue.from_str("0"), slippage=DecimalValue.from_str("0")
            ),
        )
