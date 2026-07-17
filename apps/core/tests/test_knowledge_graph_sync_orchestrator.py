"""`knowledge_graph.sync.run_sync` orchestrator tests. Requires a real
Postgres with migrations applied.
"""

from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import select

from aurum_core.knowledge_graph.db import session_scope
from aurum_core.knowledge_graph.models import KgSyncRunRow
from aurum_core.knowledge_graph.scope import SyncScope
from aurum_core.knowledge_graph.sync import run_sync
from aurum_core.research import (
    create_experiment,
    record_hypothesis_status,
    register_hypothesis,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION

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


def test_run_sync_rejects_empty_triggered_by() -> None:
    with pytest.raises(ValueError, match="triggered_by"):
        run_sync(SyncScope(), triggered_by="  ")


def test_run_sync_records_a_sync_run_row_with_real_counts() -> None:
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

    scope = SyncScope(
        hypothesis_ids=(hypothesis_id,), experiment_ids=(experiment.experiment_id,)
    )
    result = run_sync(scope, triggered_by="test-suite")

    assert result.node_count > 0
    assert result.edge_count > 0
    assert "research" in result.sources_synced

    with session_scope() as session:
        row = session.execute(
            select(KgSyncRunRow).where(KgSyncRunRow.sync_run_id == result.sync_run_id)
        ).scalar_one()
    assert row.triggered_by == "test-suite"
    assert row.node_count == result.node_count
    assert row.edge_count == result.edge_count
    assert row.completed_at >= row.started_at


def test_run_sync_with_empty_scope_still_syncs_self_discovering_sources() -> None:
    """`feature_mining`/`discovery`/`edge`/`portfolio` self-discover --
    even an entirely empty `SyncScope` yields at least the feature
    catalogue."""
    result = run_sync(SyncScope(), triggered_by="test-suite")
    assert result.node_count > 0
