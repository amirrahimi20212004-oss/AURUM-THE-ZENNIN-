"""`knowledge_graph.queries` tests -- exercised directly against nodes/
edges recorded via the primitives (`record_node`/`record_edge`), so
each query's own traversal logic is tested independently of any one
`sync_*` module's correctness (covered separately). Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.knowledge_graph.edges import record_edge
from aurum_core.knowledge_graph.nodes import record_node
from aurum_core.knowledge_graph.queries import (
    datasets_for_experiment,
    evidence_for_promotion,
    failed_experiments,
    features_for_strategy,
    hypothesis_for_edge_observation,
    rank_hypotheses_by_edge_quality,
    regime_performance_for_strategy,
    strategies_sharing_feature,
)

_NOW = datetime.now(UTC)


def _key(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _run() -> str:
    return f"kg-test-run-{uuid4().hex[:12]}"


def test_features_for_strategy_traverses_promotion_and_informed_by() -> None:
    strategy_id = _key("strat")
    version_key = f"{strategy_id}:v1"
    hypothesis_id = _key("hyp")
    feature_id = _key("feat")

    record_node(
        node_type="strategy_version",
        node_key=version_key,
        payload={"strategy_id": strategy_id, "strategy_version": "v1"},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    record_edge(
        edge_type="promoted_from",
        from_node_type="strategy_version",
        from_node_key=version_key,
        to_node_type="hypothesis",
        to_node_key=hypothesis_id,
        payload={},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    record_edge(
        edge_type="informed_by",
        from_node_type="hypothesis",
        from_node_key=hypothesis_id,
        to_node_type="feature",
        to_node_key=feature_id,
        payload={},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )

    assert features_for_strategy(strategy_id) == (feature_id,)


def test_features_for_strategy_empty_when_never_promoted() -> None:
    assert features_for_strategy(_key("strat-none")) == ()


def test_hypothesis_for_edge_observation_reads_payload_field() -> None:
    observation_id = _key("obs")
    hypothesis_id = _key("hyp")
    record_node(
        node_type="edge_observation",
        node_key=observation_id,
        payload={"hypothesis_id": hypothesis_id},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    assert hypothesis_for_edge_observation(observation_id) == hypothesis_id


def test_hypothesis_for_edge_observation_none_for_unknown() -> None:
    assert hypothesis_for_edge_observation(_key("obs-none")) is None


def test_evidence_for_promotion_reads_promoted_from_edge() -> None:
    strategy_id = _key("strat")
    hypothesis_id = _key("hyp")
    record_edge(
        edge_type="promoted_from",
        from_node_type="strategy_version",
        from_node_key=f"{strategy_id}:v1",
        to_node_type="hypothesis",
        to_node_key=hypothesis_id,
        payload={"decision": "PROMOTION_RECOMMENDED", "reasons": ["strong evidence"]},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    evidence = evidence_for_promotion(strategy_id, "v1")
    assert evidence is not None
    assert evidence.hypothesis_id == hypothesis_id
    assert evidence.decision == "PROMOTION_RECOMMENDED"
    assert evidence.reasons == ("strong evidence",)


def test_evidence_for_promotion_none_when_never_promoted() -> None:
    assert evidence_for_promotion(_key("strat-none"), "v1") is None


def test_strategies_sharing_feature_finds_both_strategies() -> None:
    feature_id = _key("feat")
    hyp_a, hyp_b = _key("hyp"), _key("hyp")
    strat_a, strat_b = _key("strat"), _key("strat")

    for hypothesis_id in (hyp_a, hyp_b):
        record_edge(
            edge_type="informed_by",
            from_node_type="hypothesis",
            from_node_key=hypothesis_id,
            to_node_type="feature",
            to_node_key=feature_id,
            payload={},
            source_module="test",
            source_ref="test",
            sync_run_id=_run(),
            synced_at=_NOW,
        )
    for strategy_id, hypothesis_id in ((strat_a, hyp_a), (strat_b, hyp_b)):
        record_node(
            node_type="strategy_version",
            node_key=f"{strategy_id}:v1",
            payload={"strategy_id": strategy_id},
            source_module="test",
            source_ref="test",
            sync_run_id=_run(),
            synced_at=_NOW,
        )
        record_edge(
            edge_type="promoted_from",
            from_node_type="strategy_version",
            from_node_key=f"{strategy_id}:v1",
            to_node_type="hypothesis",
            to_node_key=hypothesis_id,
            payload={},
            source_module="test",
            source_ref="test",
            sync_run_id=_run(),
            synced_at=_NOW,
        )

    result = strategies_sharing_feature(feature_id)
    assert set(result) == {strat_a, strat_b}


def test_regime_performance_for_strategy_sums_r_multiple_by_regime() -> None:
    strategy_id = _key("strat")
    regime = _key("regime")
    for r_multiple in (Decimal("1.0"), Decimal("2.0")):
        observation_id = _key("obs")
        record_node(
            node_type="edge_observation",
            node_key=observation_id,
            payload={"strategy_id": strategy_id, "r_multiple": str(r_multiple)},
            source_module="test",
            source_ref="test",
            sync_run_id=_run(),
            synced_at=_NOW,
        )
        record_edge(
            edge_type="classified_as",
            from_node_type="edge_observation",
            from_node_key=observation_id,
            to_node_type="regime_classification",
            to_node_key=regime,
            payload={},
            source_module="test",
            source_ref="test",
            sync_run_id=_run(),
            synced_at=_NOW,
        )

    totals = regime_performance_for_strategy(strategy_id)
    assert totals[regime] == Decimal("3.0")


def test_datasets_for_experiment_reads_sourced_from_edges() -> None:
    experiment_id = _key("exp")
    dataset_id = _key("dataset")
    record_edge(
        edge_type="sourced_from",
        from_node_type="experiment",
        from_node_key=experiment_id,
        to_node_type="dataset",
        to_node_key=dataset_id,
        payload={},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    assert datasets_for_experiment(experiment_id) == (dataset_id,)


def test_failed_experiments_reads_failed_because_of_edges() -> None:
    experiment_id = _key("exp")
    record_edge(
        edge_type="failed_because_of",
        from_node_type="experiment",
        from_node_key=experiment_id,
        to_node_type="validation_result",
        to_node_key=_key("report"),
        payload={},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    assert experiment_id in failed_experiments()


def test_rank_hypotheses_by_edge_quality_orders_descending() -> None:
    hyp_high, hyp_low = _key("hyp"), _key("hyp")
    record_node(
        node_type="edge_observation",
        node_key=_key("obs"),
        payload={"hypothesis_id": hyp_high, "r_multiple": "5.0"},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    record_node(
        node_type="edge_observation",
        node_key=_key("obs"),
        payload={"hypothesis_id": hyp_low, "r_multiple": "0.5"},
        source_module="test",
        source_ref="test",
        sync_run_id=_run(),
        synced_at=_NOW,
    )
    ranked = dict(rank_hypotheses_by_edge_quality(limit=1000))
    assert ranked[hyp_high] == Decimal("5.0")
    assert ranked[hyp_low] == Decimal("0.5")
    ranked_ids = [item[0] for item in rank_hypotheses_by_edge_quality(limit=1000)]
    assert ranked_ids.index(hyp_high) < ranked_ids.index(hyp_low)
