"""Experiment sync (`docs/43` §5/§6, KG-NODE-07, KG-EDGE-01/09).
`experiment_ids` is caller-supplied (`SyncScope`) -- `research` exposes
no "list every experiment" function.
"""

from datetime import datetime

from aurum_core.knowledge_graph.edges import record_edge
from aurum_core.knowledge_graph.nodes import record_node
from aurum_core.knowledge_graph.scope import SyncCounts
from aurum_core.research import get_experiment


def sync_experiments(
    *, experiment_ids: tuple[str, ...], sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    nodes = 0
    edges = 0
    for experiment_id in experiment_ids:
        try:
            experiment = get_experiment(experiment_id)
        except LookupError:
            continue
        record_node(
            node_type="experiment",
            node_key=experiment_id,
            payload={
                "experiment_id": experiment.experiment_id,
                "hypothesis_id": experiment.hypothesis_id,
                "family_id": experiment.family_id,
                "strategy_id": experiment.strategy_id,
                "strategy_version": experiment.strategy_version,
                "dataset_manifest_id": experiment.dataset_manifest_id,
                "feature_engine_version": experiment.feature_engine_version,
                "regime_taxonomy_version": experiment.regime_taxonomy_version,
                "regime_engine_version": experiment.regime_engine_version,
                "random_seed": experiment.random_seed,
                "trial_number": experiment.trial_number,
                "outcome_status": experiment.outcome_status,
            },
            source_module="research",
            source_ref=f"research.get_experiment({experiment_id!r})",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        nodes += 1

        record_edge(
            edge_type="tested_by",
            from_node_type="hypothesis",
            from_node_key=experiment.hypothesis_id,
            to_node_type="experiment",
            to_node_key=experiment_id,
            payload={
                "family_id": experiment.family_id,
                "trial_number": experiment.trial_number,
            },
            source_module="research",
            source_ref=f"research.ExperimentRecord({experiment_id!r}).hypothesis_id",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        record_edge(
            edge_type="sourced_from",
            from_node_type="experiment",
            from_node_key=experiment_id,
            to_node_type="dataset",
            to_node_key=experiment.dataset_manifest_id,
            payload={},
            source_module="research",
            source_ref=f"research.ExperimentRecord({experiment_id!r}).dataset_manifest_id",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 2
    return SyncCounts(nodes=nodes, edges=edges)
