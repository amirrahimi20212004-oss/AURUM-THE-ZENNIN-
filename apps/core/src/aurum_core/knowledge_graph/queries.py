"""Read-only query layer (`docs/43` §7). Every function here traverses
already-synced `kg_nodes`/`kg_edges` rows and, where aggregation is
needed, performs a plain sum/average/group-by over fields the source
module already computed -- **never** a re-derivation of a Sharpe/Kelly/
robustness score those source modules already own (P-11: no duplicated
calculations). Nothing here writes anything.
"""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.knowledge_graph.edges import (
    list_edges_by_type,
    list_edges_from,
    list_edges_to,
)
from aurum_core.knowledge_graph.nodes import get_latest_node, list_latest_nodes_by_type


def features_for_strategy(strategy_id: str) -> tuple[str, ...]:
    """`docs/43` §7: "Which features contributed to this strategy?" --
    StrategyVersion -(promoted_from)-> Hypothesis -(informed_by)-> Feature,
    over every StrategyVersion this `strategy_id` has ever had."""
    feature_ids: set[str] = set()
    for version_node in list_latest_nodes_by_type("strategy_version"):
        if version_node.payload.get("strategy_id") != strategy_id:
            continue
        for promoted_edge in list_edges_from("strategy_version", version_node.node_key):
            if promoted_edge.edge_type != "promoted_from":
                continue
            for informed_edge in list_edges_from(
                promoted_edge.to_node_type, promoted_edge.to_node_key
            ):
                if informed_edge.edge_type == "informed_by":
                    feature_ids.add(informed_edge.to_node_key)
    return tuple(sorted(feature_ids))


def hypothesis_for_edge_observation(observation_id: str) -> str | None:
    """`docs/43` §7: "Which hypotheses produced this edge?" -- a direct
    payload field, no traversal needed."""
    node = get_latest_node("edge_observation", observation_id)
    if node is None:
        return None
    hypothesis_id = node.payload.get("hypothesis_id")
    return hypothesis_id if isinstance(hypothesis_id, str) and hypothesis_id else None


@dataclass(frozen=True, slots=True, kw_only=True)
class PromotionEvidence:
    strategy_version_key: str
    hypothesis_id: str
    decision: str | None
    reasons: tuple[str, ...]


def evidence_for_promotion(
    strategy_id: str, strategy_version: str
) -> PromotionEvidence | None:
    """`docs/43` §7: "Which evidence caused promotion?" """
    key = f"{strategy_id}:{strategy_version}"
    for edge in list_edges_from("strategy_version", key):
        if edge.edge_type != "promoted_from":
            continue
        return PromotionEvidence(
            strategy_version_key=key,
            hypothesis_id=edge.to_node_key,
            decision=edge.payload.get("decision"),
            reasons=tuple(edge.payload.get("reasons", [])),
        )
    return None


def strategies_sharing_feature(feature_id: str) -> tuple[str, ...]:
    """`docs/43` §7: "Which strategies share similar features?" -- every
    strategy whose current champion's promoting hypothesis declares
    `feature_id` as a required feature."""
    hypothesis_ids = {
        edge.from_node_key
        for edge in list_edges_to("feature", feature_id)
        if edge.edge_type == "informed_by"
    }
    strategy_ids: set[str] = set()
    for hypothesis_id in hypothesis_ids:
        for edge in list_edges_to("hypothesis", hypothesis_id):
            if edge.edge_type != "promoted_from":
                continue
            version_node = get_latest_node("strategy_version", edge.from_node_key)
            if version_node is not None:
                strategy_id = version_node.payload.get("strategy_id")
                if isinstance(strategy_id, str):
                    strategy_ids.add(strategy_id)
    return tuple(sorted(strategy_ids))


def regime_performance_for_strategy(strategy_id: str) -> dict[str, Decimal]:
    """`docs/43` §7: "Which regimes benefit each strategy?" -- sums
    `r_multiple` from every `edge_observation` node for this strategy,
    grouped by its `classified_as` regime."""
    totals: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    for observation_node in list_latest_nodes_by_type("edge_observation"):
        if observation_node.payload.get("strategy_id") != strategy_id:
            continue
        r_multiple_raw = observation_node.payload.get("r_multiple")
        if r_multiple_raw is None:
            continue
        for edge in list_edges_from("edge_observation", observation_node.node_key):
            if edge.edge_type == "classified_as":
                totals[edge.to_node_key] += Decimal(r_multiple_raw)
    return dict(totals)


def datasets_for_experiment(experiment_id: str) -> tuple[str, ...]:
    """`docs/43` §7: "Which datasets were used?" """
    return tuple(
        edge.to_node_key
        for edge in list_edges_from("experiment", experiment_id)
        if edge.edge_type == "sourced_from"
    )


def failed_experiments() -> tuple[str, ...]:
    """`docs/43` §7: "Which experiments failed?" """
    return tuple(
        sorted({edge.from_node_key for edge in list_edges_by_type("failed_because_of")})
    )


def rank_hypotheses_by_edge_quality(
    *, limit: int = 10
) -> tuple[tuple[str, Decimal], ...]:
    """`docs/43` §7: "Which research produced the highest long-term
    value?" -- ranks hypotheses by the sum of `r_multiple` across every
    `edge_observation` referencing them. A plain aggregation over
    already-recorded numbers, never a new scoring formula."""
    totals: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    for observation_node in list_latest_nodes_by_type("edge_observation"):
        hypothesis_id = observation_node.payload.get("hypothesis_id")
        r_multiple_raw = observation_node.payload.get("r_multiple")
        if not hypothesis_id or r_multiple_raw is None:
            continue
        totals[hypothesis_id] += Decimal(r_multiple_raw)
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    return tuple(ranked[:limit])
