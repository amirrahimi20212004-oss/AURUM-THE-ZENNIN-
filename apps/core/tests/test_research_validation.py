"""`research.validation` — DOC-15 §7 stage pipeline, trial accounting,
holdout gate, contamination detection; and the AC-15-6 dry-run proof
("a deliberately null hypothesis... ends in reject/insufficient
evidence"). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.research import (
    CostModel,
    ResearchMetrics,
    compute_metrics,
    create_experiment,
    record_holdout_unlock,
    record_hypothesis_status,
    register_hypothesis,
    run_backtest,
    run_validation_pipeline,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION
from aurum_core.research.gates import research_validation_gates
from aurum_core.research.robustness import ConfidenceInterval, MonteCarloDrawdownResult
from aurum_core.research.validation import (
    bonferroni_adjusted_confidence_level,
    check_contamination,
    check_holdout,
    check_in_sample,
    check_multiplicity,
    check_out_of_sample,
    check_robustness,
    check_walk_forward,
)
from aurum_core.research.walkforward import generate_walk_forward_windows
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


def _unlock_holdout(
    *, hypothesis_id: str, family_id: str, dataset_manifest_id: str
) -> None:
    record_holdout_unlock(
        family_id=family_id,
        hypothesis_id=hypothesis_id,
        dataset_manifest_id=dataset_manifest_id,
        reviewer_identity="test-suite-reviewer",
        reason="Test fixture authorization for a deterministic holdout-gate test.",
        scope_note=f"Covers only family {family_id!r}, manifest {dataset_manifest_id!r}.",
        authorized_at=datetime(2026, 1, 5, 12, 0, tzinfo=UTC),
    )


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


# --- Milestone 11: real gated-stage verdicts (docs/27) ---------------------


def _metrics(*, closed: int, avg_r: Decimal | None) -> ResearchMetrics:
    r_multiples = tuple(avg_r for _ in range(closed)) if avg_r is not None else ()
    return ResearchMetrics(
        trade_count=closed,
        closed_trade_count=closed,
        win_rate=None,
        average_r=avg_r,
        expectancy=avg_r,
        profit_factor=None,
        max_drawdown_r=Decimal("1"),
        average_holding_bars=None,
        exposure=None,
        max_consecutive_wins=0,
        max_consecutive_losses=0,
        r_multiples=r_multiples,
        average_mae=None,
        average_mfe=None,
        expired_unfilled_count=0,
        unresolved_data_ended_count=0,
        no_trade_count=0,
        risk_veto_count=0,
        sharpe_ratio=None,
        recovery_factor=None,
    )


def test_bonferroni_adjustment_widens_confidence_with_more_trials() -> None:
    base = Decimal("0.95")
    n1 = bonferroni_adjusted_confidence_level(base=base, trial_count=1)
    n20 = bonferroni_adjusted_confidence_level(base=base, trial_count=20)
    assert n1 == base
    assert n20 > n1
    assert n20 < Decimal("1")


def test_check_in_sample_proceeds_when_gates_met() -> None:
    gates = research_validation_gates()
    result = check_in_sample(
        _metrics(closed=gates.min_in_sample_trades, avg_r=Decimal("0.3")), gates=gates
    )
    assert result.verdict == "proceed"


def test_check_in_sample_insufficient_when_gates_not_met() -> None:
    gates = research_validation_gates()
    result = check_in_sample(_metrics(closed=1, avg_r=Decimal("0.3")), gates=gates)
    assert result.verdict == "insufficient_evidence"


def test_check_out_of_sample_proceeds_when_gates_met() -> None:
    gates = research_validation_gates()
    result = check_out_of_sample(
        _metrics(closed=gates.min_out_of_sample_trades, avg_r=Decimal("0.2")),
        gates=gates,
    )
    assert result.verdict == "proceed"


def test_check_walk_forward_proceeds_when_efficiency_above_floor() -> None:
    gates = research_validation_gates()
    windows = generate_walk_forward_windows(
        start=datetime(2026, 1, 1, tzinfo=UTC),
        end=datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=40),
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
    )
    per_window = [_metrics(closed=10, avg_r=Decimal("1")) for _ in windows]
    result = check_walk_forward(
        windows=windows,
        per_window_metrics=per_window,
        gates=gates,
        in_sample_metrics=_metrics(closed=100, avg_r=Decimal("1")),
    )
    assert result.verdict == "proceed"


def test_check_walk_forward_revises_when_efficiency_below_floor() -> None:
    gates = research_validation_gates()
    windows = generate_walk_forward_windows(
        start=datetime(2026, 1, 1, tzinfo=UTC),
        end=datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=40),
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
    )
    per_window = [_metrics(closed=10, avg_r=Decimal("0.1")) for _ in windows]
    result = check_walk_forward(
        windows=windows,
        per_window_metrics=per_window,
        gates=gates,
        in_sample_metrics=_metrics(closed=100, avg_r=Decimal("1")),
    )
    assert result.verdict == "revise"


def test_check_walk_forward_insufficient_without_in_sample_metrics() -> None:
    gates = research_validation_gates()
    windows = generate_walk_forward_windows(
        start=datetime(2026, 1, 1, tzinfo=UTC),
        end=datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=40),
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
    )
    per_window = [_metrics(closed=10, avg_r=Decimal("1")) for _ in windows]
    result = check_walk_forward(
        windows=windows, per_window_metrics=per_window, gates=gates
    )
    assert result.verdict == "insufficient_evidence"


def test_check_robustness_proceeds_within_bounds() -> None:
    gates = research_validation_gates()
    monte_carlo = MonteCarloDrawdownResult(
        original_max_drawdown_r=Decimal("1"),
        resampled_max_drawdowns=(Decimal("1"), Decimal("1.5")),
        worst_case_drawdown_r=Decimal("1.5"),
        seed=1,
        trial_count=2,
    )
    bootstrap_ci = ConfidenceInterval(
        point_estimate=Decimal("0.5"),
        lower=Decimal("0.1"),
        upper=Decimal("0.9"),
        confidence_level=Decimal("0.95"),
        resample_count=100,
        seed=1,
    )
    result = check_robustness(
        perturbation_count=gates.robustness_min_perturbation_trials,
        monte_carlo=monte_carlo,
        bootstrap_ci=bootstrap_ci,
        gates=gates,
        historical_max_drawdown_r=Decimal("1"),
    )
    assert result.verdict == "proceed"


def test_check_robustness_revises_when_drawdown_multiple_exceeded() -> None:
    gates = research_validation_gates()
    monte_carlo = MonteCarloDrawdownResult(
        original_max_drawdown_r=Decimal("1"),
        resampled_max_drawdowns=(Decimal("5"),),
        worst_case_drawdown_r=Decimal("5"),  # 5x historical, exceeds 2x VG-08 bound
        seed=1,
        trial_count=1,
    )
    bootstrap_ci = ConfidenceInterval(
        point_estimate=Decimal("0.5"),
        lower=Decimal("0.1"),
        upper=Decimal("0.9"),
        confidence_level=Decimal("0.95"),
        resample_count=100,
        seed=1,
    )
    result = check_robustness(
        perturbation_count=gates.robustness_min_perturbation_trials,
        monte_carlo=monte_carlo,
        bootstrap_ci=bootstrap_ci,
        gates=gates,
        historical_max_drawdown_r=Decimal("1"),
    )
    assert result.verdict == "revise"


def test_check_robustness_revises_when_bootstrap_ci_does_not_clear_zero() -> None:
    gates = research_validation_gates()
    monte_carlo = MonteCarloDrawdownResult(
        original_max_drawdown_r=Decimal("1"),
        resampled_max_drawdowns=(Decimal("1"),),
        worst_case_drawdown_r=Decimal("1"),
        seed=1,
        trial_count=1,
    )
    bootstrap_ci = ConfidenceInterval(
        point_estimate=Decimal("0.0"),
        lower=Decimal("-0.1"),
        upper=Decimal("0.1"),
        confidence_level=Decimal("0.95"),
        resample_count=100,
        seed=1,
    )
    result = check_robustness(
        perturbation_count=gates.robustness_min_perturbation_trials,
        monte_carlo=monte_carlo,
        bootstrap_ci=bootstrap_ci,
        gates=gates,
    )
    assert result.verdict == "revise"


def test_check_robustness_still_rejects_when_artifacts_missing_even_with_gates() -> (
    None
):
    gates = research_validation_gates()
    result = check_robustness(
        perturbation_count=0, monte_carlo=None, bootstrap_ci=None, gates=gates
    )
    assert result.verdict == "reject"


def test_check_multiplicity_proceeds_within_budget_and_discloses_bonferroni() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="in_sample",
        **_BASE_KWARGS,
    )
    gates = research_validation_gates()
    result = check_multiplicity(family_id, gates=gates)
    assert result.verdict == "proceed"
    assert "Bonferroni" in result.reasons[0]


def test_check_multiplicity_insufficient_when_budget_exceeded() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    gates = research_validation_gates()
    for _ in range(gates.trial_budget_per_family + 1):
        create_experiment(
            hypothesis_id=hypothesis_id,
            family_id=family_id,
            dataset_manifest_id="m1",
            manifest_regions_read=("m1",),
            partition="in_sample",
            **_BASE_KWARGS,
        )
    result = check_multiplicity(family_id, gates=gates)
    assert result.verdict == "insufficient_evidence"
    assert "VG-06" in result.reasons[0]


def test_check_holdout_proceeds_when_gates_met_and_positive() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="holdout",
        **_BASE_KWARGS,
    )
    _unlock_holdout(
        hypothesis_id=hypothesis_id, family_id=family_id, dataset_manifest_id="m1"
    )
    gates = research_validation_gates()
    result = check_holdout(
        family_id,
        gates=gates,
        holdout_metrics=_metrics(closed=gates.holdout_min_trades, avg_r=Decimal("0.5")),
    )
    assert result.verdict == "proceed"


def test_check_holdout_rejects_when_avg_r_not_positive() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="holdout",
        **_BASE_KWARGS,
    )
    _unlock_holdout(
        hypothesis_id=hypothesis_id, family_id=family_id, dataset_manifest_id="m1"
    )
    gates = research_validation_gates()
    result = check_holdout(
        family_id,
        gates=gates,
        holdout_metrics=_metrics(
            closed=gates.holdout_min_trades, avg_r=Decimal("-0.1")
        ),
    )
    assert result.verdict == "reject"


def test_check_holdout_rejects_when_below_minimum_trades() -> None:
    hypothesis_id, family_id = _registered_hypothesis()
    create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="holdout",
        **_BASE_KWARGS,
    )
    _unlock_holdout(
        hypothesis_id=hypothesis_id, family_id=family_id, dataset_manifest_id="m1"
    )
    gates = research_validation_gates()
    result = check_holdout(
        family_id, gates=gates, holdout_metrics=_metrics(closed=1, avg_r=Decimal("2"))
    )
    assert result.verdict == "reject"


def test_run_validation_pipeline_without_gates_preserves_legacy_behaviour() -> None:
    """`gates=None` must reproduce the exact pre-Milestone-11 verdicts —
    every gated stage still reports insufficient_evidence with the
    original B-11-unset reason."""
    hypothesis_id, family_id = _registered_hypothesis()
    experiment = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="in_sample",
        **_BASE_KWARGS,
    )
    metrics = _metrics(closed=500, avg_r=Decimal("1"))
    report = run_validation_pipeline(experiment=experiment, metrics=metrics)
    assert report.final_verdict != "proceed"
    # walk_forward's own structural checks (no windows supplied) fire
    # before it would ever reach the B-11-unset branch — unchanged from
    # pre-Milestone-11 behaviour, so it is deliberately excluded here.
    for stage in report.stages:
        if stage.stage in (
            "in_sample_exploration",
            "out_of_sample",
            "multiplicity_accounting",
            "holdout",
        ):
            assert "B-11 unset" in stage.reasons[0]


def test_run_validation_pipeline_with_gates_can_genuinely_proceed_through_in_sample() -> (
    None
):
    hypothesis_id, family_id = _registered_hypothesis()
    experiment = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        dataset_manifest_id="m1",
        manifest_regions_read=("m1",),
        partition="in_sample",
        **_BASE_KWARGS,
    )
    gates = research_validation_gates()
    metrics = _metrics(closed=gates.min_in_sample_trades, avg_r=Decimal("1"))
    report = run_validation_pipeline(
        experiment=experiment, metrics=metrics, gates=gates
    )
    in_sample_stage = next(
        s for s in report.stages if s.stage == "in_sample_exploration"
    )
    assert in_sample_stage.verdict == "proceed"
