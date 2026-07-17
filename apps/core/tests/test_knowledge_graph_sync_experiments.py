"""`knowledge_graph.sync_experiments` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from aurum_core.knowledge_graph.edges import list_edges_from
from aurum_core.knowledge_graph.nodes import get_latest_node
from aurum_core.knowledge_graph.sync_experiments import sync_experiments
from aurum_core.research import (
    create_experiment,
    record_hypothesis_status,
    register_hypothesis,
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


def _experiment_id() -> str:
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
    return experiment.experiment_id


def test_sync_experiments_records_node_and_tested_by_and_sourced_from() -> None:
    experiment_id = _experiment_id()
    counts = sync_experiments(
        experiment_ids=(experiment_id,), sync_run_id=_sync_run_id(), synced_at=_NOW
    )
    assert counts.nodes == 1
    assert counts.edges == 2

    node = get_latest_node("experiment", experiment_id)
    assert node is not None
    assert node.payload["strategy_id"] == "kg-test-strategy"

    hypothesis_id = node.payload["hypothesis_id"]
    edges = list_edges_from("hypothesis", hypothesis_id)
    assert any(
        e.edge_type == "tested_by" and e.to_node_key == experiment_id for e in edges
    )

    experiment_edges = list_edges_from("experiment", experiment_id)
    assert any(
        e.edge_type == "sourced_from" and e.to_node_key == "kg-test-manifest"
        for e in experiment_edges
    )


def test_sync_experiments_skips_unknown_experiment_id() -> None:
    counts = sync_experiments(
        experiment_ids=(f"unknown-{uuid4().hex[:12]}",),
        sync_run_id=_sync_run_id(),
        synced_at=_NOW,
    )
    assert counts.nodes == 0
    assert counts.edges == 0
