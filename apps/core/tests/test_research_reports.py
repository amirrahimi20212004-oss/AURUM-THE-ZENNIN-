"""`research.reports` — machine-readable + human-readable reports (task
scope item 10), generated only from persisted tracker records. Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

from aurum_core.research import (
    ExperimentRecord,
    compute_metrics,
    create_experiment,
    generate_family_validation_report,
    generate_report,
    get_report,
    record_hypothesis_status,
    record_trade,
    register_hypothesis,
    render_markdown,
    run_validation_pipeline,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION, TradeResult

_BASE_KWARGS: dict[str, Any] = {
    "strategy_id": "fixture-null-effect",
    "strategy_version": "v1",
    "parameter_set_version": "v1",
    "dataset_manifest_id": "test-manifest",
    "manifest_regions_read": ("test-manifest",),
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


def _experiment() -> ExperimentRecord:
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
    return create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        partition="in_sample",
        **_BASE_KWARGS,
    )


def test_generate_report_persists_and_round_trips() -> None:
    experiment = _experiment()
    metrics = compute_metrics([])
    validation_report = run_validation_pipeline(experiment=experiment, metrics=metrics)

    report = generate_report(experiment=experiment, validation_report=validation_report)
    fetched = get_report(report.report_id)

    assert fetched.report_id == report.report_id
    assert fetched.experiment_id == experiment.experiment_id
    assert fetched.verdict == validation_report.final_verdict
    assert fetched.contamination_status == validation_report.contamination_status


def test_render_markdown_states_verdict_and_never_implies_profit() -> None:
    experiment = _experiment()
    metrics = compute_metrics([])
    validation_report = run_validation_pipeline(experiment=experiment, metrics=metrics)
    report = generate_report(experiment=experiment, validation_report=validation_report)

    markdown = render_markdown(report)
    assert report.verdict.upper() in markdown
    assert (
        "profit" not in markdown.lower()
        or "not a profitability claim" in markdown.lower()
    )


def test_report_reasons_and_failed_checks_reflect_the_validation_stages() -> None:
    experiment = _experiment()
    metrics = compute_metrics([])
    validation_report = run_validation_pipeline(experiment=experiment, metrics=metrics)
    report = generate_report(experiment=experiment, validation_report=validation_report)

    assert len(report.reasons) == sum(
        len(stage.reasons) for stage in validation_report.stages
    )
    expected_failed = {
        s.stage for s in validation_report.stages if s.verdict in ("reject", "revise")
    }
    assert set(report.failed_checks) == expected_failed


# --- Milestone 11 Part D: FamilyValidationReport ---------------------------


def _trade(
    *, strategy_id: str = "fixture-null-effect", regime_record_ref: str | None = None
) -> TradeResult:
    now = datetime.now(UTC)
    return TradeResult(
        correlation_id=f"c-{uuid4().hex[:8]}",
        candidate_params_hash=f"h-{uuid4().hex[:8]}",
        strategy_id=strategy_id,
        strategy_version="v1",
        regime_record_ref=regime_record_ref,
        direction="long",
        outcome="CLOSED_TARGET",
        entry_fill_price=Decimal("1900"),
        exit_price=Decimal("1910"),
        entry_time=now,
        exit_time=now,
        r_multiple=Decimal("2"),
        mae=Decimal("0"),
        mfe=Decimal("2"),
        is_frictionless=False,
        source_candle_ids=("c1",),
    )


def test_generate_family_validation_report_aggregates_across_experiments() -> None:
    experiment = _experiment()
    record_trade(experiment_id=experiment.experiment_id, trade=_trade(strategy_id="a"))
    record_trade(experiment_id=experiment.experiment_id, trade=_trade(strategy_id="b"))

    metrics = compute_metrics([_trade(), _trade()])
    validation_report = run_validation_pipeline(experiment=experiment, metrics=metrics)

    family_report = generate_family_validation_report(
        family_id=experiment.family_id,
        hypothesis_id=experiment.hypothesis_id,
        validation_report=validation_report,
    )

    assert family_report.family_id == experiment.family_id
    assert experiment.experiment_id in family_report.metrics_documents_by_experiment
    assert set(family_report.strategy_breakdown.keys()) == {"a", "b"}
    assert family_report.candidate_counts["trades"] == 2
    assert family_report.parameter_set_versions == (experiment.parameter_set_version,)
    assert family_report.risk_profile_versions == (experiment.risk_profile_version,)
    assert family_report.dataset_manifest_ids == (experiment.dataset_manifest_id,)
    assert family_report.promotion is not None


def test_generate_family_validation_report_resolves_regime_labels_via_injected_callback() -> (
    None
):
    experiment = _experiment()
    record_trade(
        experiment_id=experiment.experiment_id,
        trade=_trade(regime_record_ref="ref-1"),
    )

    metrics = compute_metrics([])
    validation_report = run_validation_pipeline(experiment=experiment, metrics=metrics)

    resolved_calls: list[str] = []

    def _resolve(ref: str) -> str | None:
        resolved_calls.append(ref)
        return "bull_trend" if ref == "ref-1" else None

    family_report = generate_family_validation_report(
        family_id=experiment.family_id,
        hypothesis_id=experiment.hypothesis_id,
        validation_report=validation_report,
        resolve_regime=_resolve,
    )

    assert resolved_calls == ["ref-1"]
    assert "bull_trend" in family_report.regime_breakdown


def test_generate_family_validation_report_candidate_counts_honest_without_risk_metrics() -> (
    None
):
    experiment = _experiment()
    metrics = compute_metrics([])
    validation_report = run_validation_pipeline(experiment=experiment, metrics=metrics)

    family_report = generate_family_validation_report(
        family_id=experiment.family_id,
        hypothesis_id=experiment.hypothesis_id,
        validation_report=validation_report,
    )
    assert family_report.veto_counts_by_reason == {}
    assert "risk_evaluations" not in family_report.candidate_counts


def test_family_report_refuses_to_pool_mixed_execution_model_versions() -> None:
    """docs/84 §9 F3: once `doc-11-v2` exists, a family holding a
    `doc-11-v1` trial must not have its trades silently pooled with v2."""
    import pytest

    from aurum_core.research import (
        LEGACY_EXECUTION_MODEL_VERSION,
        MixedExecutionModelError,
    )

    experiment = _experiment()
    legacy = create_experiment(
        hypothesis_id=experiment.hypothesis_id,
        family_id=experiment.family_id,
        partition="out_of_sample",
        **{**_BASE_KWARGS, "execution_model_version": LEGACY_EXECUTION_MODEL_VERSION},
    )
    assert legacy.execution_model_version != experiment.execution_model_version
    validation_report = run_validation_pipeline(
        experiment=experiment, metrics=compute_metrics([])
    )
    with pytest.raises(MixedExecutionModelError, match="mixes execution-model"):
        generate_family_validation_report(
            family_id=experiment.family_id,
            hypothesis_id=experiment.hypothesis_id,
            validation_report=validation_report,
        )
