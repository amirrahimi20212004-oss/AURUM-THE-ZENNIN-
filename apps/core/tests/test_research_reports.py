"""`research.reports` — machine-readable + human-readable reports (task
scope item 10), generated only from persisted tracker records. Requires
a real Postgres with migrations applied.
"""

from typing import Any
from uuid import uuid4

from aurum_core.research import (
    ExperimentRecord,
    compute_metrics,
    create_experiment,
    generate_report,
    get_report,
    record_hypothesis_status,
    register_hypothesis,
    render_markdown,
    run_validation_pipeline,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION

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
