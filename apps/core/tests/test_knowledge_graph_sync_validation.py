"""`knowledge_graph.sync_validation` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from aurum_core.discovery import register_research_unit
from aurum_core.knowledge_graph.edges import list_edges_from
from aurum_core.knowledge_graph.nodes import get_latest_node
from aurum_core.knowledge_graph.sync_validation import (
    sync_evidence_reports,
    sync_validation_results,
)
from aurum_core.research import (
    compute_metrics,
    create_experiment,
    generate_report,
    record_hypothesis_status,
    register_hypothesis,
    run_validation_pipeline,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION

_NOW = datetime.now(UTC)

_BASE_KWARGS: dict[str, Any] = {
    "strategy_id": "kg-test-strategy",
    "strategy_version": "v1",
    "parameter_set_version": "v1",
    "dataset_manifest_id": "kg-test-manifest",
    "manifest_regions_read": ("kg-test-manifest",),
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


def _sync_run_id() -> str:
    return f"kg-test-run-{uuid4().hex[:12]}"


def test_sync_validation_results_records_verdict_edge() -> None:
    hypothesis_id = f"kg-test-hyp-{uuid4().hex[:12]}"
    family_id = f"kg-test-fam-{uuid4().hex[:8]}"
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
    experiment = create_experiment(
        hypothesis_id=hypothesis_id,
        family_id=family_id,
        partition="in_sample",
        **_BASE_KWARGS,
    )
    metrics = compute_metrics([])
    validation_report = run_validation_pipeline(experiment=experiment, metrics=metrics)
    report = generate_report(experiment=experiment, validation_report=validation_report)

    counts = sync_validation_results(
        report_ids=(report.report_id,), sync_run_id=_sync_run_id(), synced_at=_NOW
    )
    assert counts.nodes == 1
    assert counts.edges == 1

    node = get_latest_node("validation_result", report.report_id)
    assert node is not None
    assert node.payload["verdict"] == report.verdict

    edges = list_edges_from("experiment", experiment.experiment_id)
    matching = [e for e in edges if e.to_node_key == report.report_id]
    assert len(matching) == 1
    assert matching[0].edge_type in ("validated_by", "failed_because_of")


def test_sync_evidence_reports_requires_a_recorded_promotion_recommendation() -> None:
    unit_id = f"kg-test-hyp-{uuid4().hex[:12]}"
    register_research_unit(
        unit_id=unit_id,
        title="Test",
        description="Test.",
        creator="test-suite",
        hypothesis_type="trend_continuation",
        expected_behaviour="Test.",
        required_features=("atr",),
        target_instrument_class="forex",
        supported_timeframes=("H1",),
        expected_holding_horizon="1 day",
    )
    # No promotion_recommendation_issued event exists yet -- nothing to sync.
    counts = sync_evidence_reports(
        hypothesis_ids=(unit_id,), sync_run_id=_sync_run_id(), synced_at=_NOW
    )
    assert counts.nodes == 0
