"""knowledge_graph -- a deterministic, read-only intelligence projection
over facts already owned and persisted by other modules (Milestone 25,
ADR-0027). Owns schema `knowledge_graph`. See README.md for full status.

**This is not a database that replaces any existing module. It is not
a second source of truth.** It never owns business logic, never
computes a market feature, never re-derives a validation verdict, never
modifies research, and never modifies a portfolio decision. Every node
and edge is a copy of, or a reference to, a fact `research`, `discovery`,
`feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`,
or `marketdata` already computed and persisted. Sync is explicit and
caller-triggered only -- there is no continuous worker, no AI, no ML.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.knowledge_graph.edges import (
    GraphEdge,
    list_edges_by_type,
    list_edges_from,
    list_edges_to,
)
from aurum_core.knowledge_graph.nodes import (
    GraphNode,
    get_latest_node,
    list_latest_nodes_by_type,
)
from aurum_core.knowledge_graph.queries import (
    PromotionEvidence,
    datasets_for_experiment,
    evidence_for_promotion,
    failed_experiments,
    features_for_strategy,
    hypothesis_for_edge_observation,
    rank_hypotheses_by_edge_quality,
    regime_performance_for_strategy,
    strategies_sharing_feature,
)
from aurum_core.knowledge_graph.scope import SyncCounts, SyncScope
from aurum_core.knowledge_graph.sync import SyncRunResult, run_sync
from aurum_core.knowledge_graph.vocabulary import (
    ALL_EDGE_TYPES,
    ALL_NODE_TYPES,
    EdgeType,
    NodeType,
    is_valid_edge_type,
    is_valid_node_type,
)

__all__ = [
    "ALL_EDGE_TYPES",
    "ALL_NODE_TYPES",
    "EdgeType",
    "GraphEdge",
    "GraphNode",
    "NodeType",
    "PromotionEvidence",
    "SyncCounts",
    "SyncRunResult",
    "SyncScope",
    "datasets_for_experiment",
    "evidence_for_promotion",
    "failed_experiments",
    "features_for_strategy",
    "get_latest_node",
    "hypothesis_for_edge_observation",
    "is_valid_edge_type",
    "is_valid_node_type",
    "list_edges_by_type",
    "list_edges_from",
    "list_edges_to",
    "list_latest_nodes_by_type",
    "rank_hypotheses_by_edge_quality",
    "regime_performance_for_strategy",
    "run_sync",
    "strategies_sharing_feature",
]
