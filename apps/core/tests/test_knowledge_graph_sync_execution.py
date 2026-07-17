"""`knowledge_graph.sync_execution` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

from aurum_core.edge import record_edge_observation
from aurum_core.knowledge_graph.edges import list_edges_from
from aurum_core.knowledge_graph.nodes import get_latest_node
from aurum_core.knowledge_graph.sync_execution import (
    execution_result_key,
    sync_edge_observations,
    sync_execution_results,
)
from aurum_core.research import (
    create_experiment,
    record_hypothesis_status,
    record_trade,
    register_hypothesis,
)
from aurum_core.research.execution import EXECUTION_MODEL_VERSION, TradeResult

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


def _trade(*, regime_record_ref: str | None = None) -> TradeResult:
    now = datetime.now(UTC)
    return TradeResult(
        correlation_id=f"c-{uuid4().hex[:8]}",
        candidate_params_hash=f"h-{uuid4().hex[:8]}",
        strategy_id="kg-test-strategy",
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


def test_sync_execution_results_records_node_edge_and_regime() -> None:
    experiment_id = _experiment_id()
    trade = _trade(regime_record_ref="regime-ref-1")
    record_trade(experiment_id=experiment_id, trade=trade)

    counts = sync_execution_results(
        experiment_ids=(experiment_id,),
        execution_records_by_experiment={},
        sync_run_id=_sync_run_id(),
        synced_at=_NOW,
    )
    assert counts.nodes >= 2  # execution_result + regime_classification
    assert counts.edges >= 2  # executed_as + classified_as

    key = execution_result_key(experiment_id, trade)
    node = get_latest_node("execution_result", key)
    assert node is not None
    assert node.payload["r_multiple"] == "2"
    assert node.payload["cost_attribution"] is None

    regime_node = get_latest_node("regime_classification", "regime-ref-1")
    assert regime_node is not None

    edges = list_edges_from("execution_result", key)
    assert any(
        e.edge_type == "classified_as" and e.to_node_key == "regime-ref-1"
        for e in edges
    )


def test_sync_edge_observations_self_discovers_and_links_to_experiment() -> None:
    experiment_id = _experiment_id()
    observation = record_edge_observation(
        source_reference=f"kg-test-{uuid4().hex[:8]}",
        strategy_id="kg-test-strategy",
        setup_type="test-setup",
        direction="long",
        session="london",
        entry_time=datetime(2026, 1, 1, 9, 0, tzinfo=UTC),
        r_multiple=Decimal("1.5"),
        experiment_id=experiment_id,
        market_regime="trending",
    )

    counts = sync_edge_observations(sync_run_id=_sync_run_id(), synced_at=_NOW)
    assert counts.nodes > 0

    node = get_latest_node("edge_observation", observation.observation_id)
    assert node is not None
    assert node.payload["experiment_id"] == experiment_id

    experiment_edges = list_edges_from("experiment", experiment_id)
    assert any(
        e.edge_type == "observed_as" and e.to_node_key == observation.observation_id
        for e in experiment_edges
    )

    observation_edges = list_edges_from("edge_observation", observation.observation_id)
    assert any(
        e.edge_type == "classified_as" and e.to_node_key == "trending"
        for e in observation_edges
    )
