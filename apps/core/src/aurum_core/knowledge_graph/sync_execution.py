"""Execution and edge-observation sync (`docs/43` §5/§6, KG-NODE-10/11/
13, KG-EDGE-10/11/12). `ExecutionResult` sources from `research.trades`
(never `execution_analysis`, which persists nothing, and never `paper`,
not a named integration point -- ADR-0027 Consequences item 3).
`EdgeObservation` self-discovers via `edge.list_edge_observations()`
(unfiltered, the one source with genuine full-listing). `RegimeClassification`
is a denormalised reference node built from `regime_record_ref`/
`market_regime` string fields already present on both -- never an
`intelligence` import.
"""

from datetime import datetime

from aurum_core.edge import EdgeObservation, list_edge_observations
from aurum_core.execution_analysis import (
    TradeExecutionRecord,
    compute_execution_attribution,
)
from aurum_core.knowledge_graph.edges import record_edge
from aurum_core.knowledge_graph.nodes import record_node
from aurum_core.knowledge_graph.scope import SyncCounts
from aurum_core.research import TradeResult, list_trades_for_experiment


def execution_result_key(experiment_id: str, trade: TradeResult) -> str:
    return f"{experiment_id}:{trade.correlation_id}:{trade.candidate_params_hash}"


def _record_regime_classification(
    *,
    regime_key: str | None,
    market_regime: str | None,
    sync_run_id: str,
    synced_at: datetime,
) -> tuple[str | None, int]:
    key = regime_key or market_regime
    if not key:
        return None, 0
    record_node(
        node_type="regime_classification",
        node_key=key,
        payload={"regime_record_ref": regime_key, "market_regime": market_regime},
        source_module="edge|research",
        source_ref="regime_record_ref/market_regime denormalised field",
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    return key, 1


def sync_execution_results(
    *,
    experiment_ids: tuple[str, ...],
    execution_records_by_experiment: dict[str, tuple[TradeExecutionRecord, ...]],
    sync_run_id: str,
    synced_at: datetime,
) -> SyncCounts:
    nodes = 0
    edges = 0
    for experiment_id in experiment_ids:
        records = execution_records_by_experiment.get(experiment_id, ())
        for index, trade in enumerate(list_trades_for_experiment(experiment_id)):
            key = execution_result_key(experiment_id, trade)
            attribution = None
            if index < len(records):
                attribution = compute_execution_attribution(records[index])
            record_node(
                node_type="execution_result",
                node_key=key,
                payload={
                    "experiment_id": experiment_id,
                    "strategy_id": trade.strategy_id,
                    "strategy_version": trade.strategy_version,
                    "direction": trade.direction,
                    "outcome": trade.outcome,
                    "r_multiple": (
                        str(trade.r_multiple) if trade.r_multiple is not None else None
                    ),
                    "regime_record_ref": trade.regime_record_ref,
                    "cost_attribution": (
                        {
                            "gross_r": str(attribution.gross_r),
                            "net_r": str(attribution.net_r),
                        }
                        if attribution is not None
                        else None
                    ),
                },
                source_module="research",
                source_ref=f"research.list_trades_for_experiment({experiment_id!r})",
                sync_run_id=sync_run_id,
                synced_at=synced_at,
            )
            nodes += 1

            record_edge(
                edge_type="executed_as",
                from_node_type="experiment",
                from_node_key=experiment_id,
                to_node_type="execution_result",
                to_node_key=key,
                payload={"outcome": trade.outcome},
                source_module="research",
                source_ref=f"research.TradeResult in experiment {experiment_id!r}",
                sync_run_id=sync_run_id,
                synced_at=synced_at,
            )
            edges += 1

            regime_key, regime_nodes = _record_regime_classification(
                regime_key=trade.regime_record_ref,
                market_regime=None,
                sync_run_id=sync_run_id,
                synced_at=synced_at,
            )
            nodes += regime_nodes
            if regime_key is not None:
                record_edge(
                    edge_type="classified_as",
                    from_node_type="execution_result",
                    from_node_key=key,
                    to_node_type="regime_classification",
                    to_node_key=regime_key,
                    payload={},
                    source_module="research",
                    source_ref="TradeResult.regime_record_ref",
                    sync_run_id=sync_run_id,
                    synced_at=synced_at,
                )
                edges += 1
    return SyncCounts(nodes=nodes, edges=edges)


def sync_edge_observations(*, sync_run_id: str, synced_at: datetime) -> SyncCounts:
    """`edge.list_edge_observations()` unfiltered -- self-discovers
    every observation this platform has ever recorded. `observed_as`
    links an `ExecutionResult` to an `EdgeObservation` at **experiment
    granularity only** -- neither persisted schema shares a more precise
    per-trade key (`docs/43` §8 disclosed limitation)."""
    total = SyncCounts()
    for observation in list_edge_observations():
        total = total + _record_edge_observation(
            observation, sync_run_id=sync_run_id, synced_at=synced_at
        )
    return total


def _record_edge_observation(
    observation: EdgeObservation, *, sync_run_id: str, synced_at: datetime
) -> SyncCounts:
    record_node(
        node_type="edge_observation",
        node_key=observation.observation_id,
        payload={
            "observation_id": observation.observation_id,
            "strategy_id": observation.strategy_id,
            "hypothesis_id": observation.hypothesis_id,
            "experiment_id": observation.experiment_id,
            "challenger_id": observation.challenger_id,
            "outcome": observation.outcome,
            "r_multiple": (
                str(observation.r_multiple)
                if observation.r_multiple is not None
                else None
            ),
            "market_regime": observation.market_regime,
            "regime_record_ref": observation.regime_record_ref,
            "dataset_manifest_id": observation.dataset_manifest_id,
        },
        source_module="edge",
        source_ref=f"edge.list_edge_observations() observation_id={observation.observation_id!r}",
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    nodes = 1
    edges = 0

    if observation.experiment_id:
        record_edge(
            edge_type="observed_as",
            from_node_type="experiment",
            from_node_key=observation.experiment_id,
            to_node_type="edge_observation",
            to_node_key=observation.observation_id,
            payload={"granularity": "experiment-level match, not per-trade"},
            source_module="edge",
            source_ref="EdgeObservation.experiment_id",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 1

    regime_key, regime_nodes = _record_regime_classification(
        regime_key=observation.regime_record_ref,
        market_regime=observation.market_regime,
        sync_run_id=sync_run_id,
        synced_at=synced_at,
    )
    nodes += regime_nodes
    if regime_key is not None:
        record_edge(
            edge_type="classified_as",
            from_node_type="edge_observation",
            from_node_key=observation.observation_id,
            to_node_type="regime_classification",
            to_node_key=regime_key,
            payload={},
            source_module="edge",
            source_ref="EdgeObservation.regime_record_ref/market_regime",
            sync_run_id=sync_run_id,
            synced_at=synced_at,
        )
        edges += 1
    return SyncCounts(nodes=nodes, edges=edges)
