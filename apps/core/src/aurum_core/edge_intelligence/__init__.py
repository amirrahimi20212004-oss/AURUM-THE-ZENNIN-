"""Edge Intelligence Engine (Milestone 55, ADR-0057, `docs/73`).

Discovers, measures, monitors, validates, evolves and retires
quantitative investment edges through deterministic, explainable and
fully auditable workflows.

**Read-only.** It consumes the Milestone 44 edge registry
(`research.edge_lifecycle`), the Milestone 16/17 observation and metric
engine (`edge`), and portfolio analytics. It never executes trades,
never mutates portfolio state, and never performs presentation.

**Deterministic.** No randomness, no UUID4, no clock reads during
calculations, no hidden mutable state, no nondeterministic ordering --
each enforced by AST-level regression tests, not only by convention.

See `README.md` for module status, `docs/73` for the full
specification, and ADR-0057 for why this module is not
`aurum_core.intelligence.edge` and why decay detection produces evidence
rather than decisions.
"""

from aurum_core.edge_intelligence.attribution import (
    ATTRIBUTION_CONDITIONS,
    ConditionAttribution,
    ConditionEffect,
    EdgeAttribution,
    attribute_condition,
    attribute_edge,
)
from aurum_core.edge_intelligence.decay import (
    ALL_DECAY_SIGNAL_KINDS,
    DecayReport,
    DecaySignal,
    DecaySignalKind,
    detect_confidence_degradation,
    detect_decay,
    detect_feature_drift,
    detect_regime_shift,
    detect_rolling_performance_deterioration,
    detect_significance_loss,
    summarise_win_rate_change,
    whole_sample_expectancy,
)
from aurum_core.edge_intelligence.engine import (
    EdgeAnalysis,
    EdgeAnalysisInputs,
    analyse_edge,
    analyse_edges,
    average_confidence,
    gather_edge_analysis_inputs,
    summarise_recommendations,
    total_resolved_observations,
)
from aurum_core.edge_intelligence.explanation import EdgeExplanation, explain_edge
from aurum_core.edge_intelligence.graph import (
    ALL_NODE_TYPES,
    ALL_RELATION_TYPES,
    EdgeKnowledgeGraph,
    GraphNode,
    GraphRelation,
    NodeType,
    RelationType,
    UnknownNodeReferenceError,
    UnknownNodeTypeError,
    UnknownRelationTypeError,
    add_node,
    add_relation,
    build_edge_graph,
    connect,
    make_node,
    neighbours,
    nodes_of_type,
)
from aurum_core.edge_intelligence.health import (
    ALL_EDGE_HEALTH_STATES,
    EdgeHealthAssessment,
    EdgeHealthState,
    HealthCondition,
    assess_edge_health,
)
from aurum_core.edge_intelligence.identifiers import (
    derive_assessment_id,
    derive_edge_id,
    derive_identifier,
    derive_measurement_id,
    derive_node_id,
    derive_recommendation_id,
)
from aurum_core.edge_intelligence.measurement import (
    EdgeMeasurement,
    compute_volatility,
    measure_edge,
)
from aurum_core.edge_intelligence.recommendations import (
    ALL_LIFECYCLE_ACTIONS,
    LifecycleAction,
    LifecycleRecommendation,
    recommend_lifecycle_action,
)
from aurum_core.edge_intelligence.registry import (
    EdgeDefinition,
    build_edge_definition,
    build_edge_definitions,
    filter_by_status,
)
from aurum_core.edge_intelligence.statuses import (
    ALL_EDGE_INTELLIGENCE_STATUSES,
    EdgeIntelligenceStatus,
    UnknownEdgeStatusError,
    is_valid_edge_intelligence_status,
    map_lifecycle_status,
    mapped_lifecycle_statuses,
)

__all__ = [
    "ALL_DECAY_SIGNAL_KINDS",
    "ALL_EDGE_HEALTH_STATES",
    "ALL_EDGE_INTELLIGENCE_STATUSES",
    "ALL_LIFECYCLE_ACTIONS",
    "ALL_NODE_TYPES",
    "ALL_RELATION_TYPES",
    "ATTRIBUTION_CONDITIONS",
    "ConditionAttribution",
    "ConditionEffect",
    "DecayReport",
    "DecaySignal",
    "DecaySignalKind",
    "EdgeAnalysis",
    "EdgeAnalysisInputs",
    "EdgeAttribution",
    "EdgeDefinition",
    "EdgeExplanation",
    "EdgeHealthAssessment",
    "EdgeHealthState",
    "EdgeIntelligenceStatus",
    "EdgeKnowledgeGraph",
    "EdgeMeasurement",
    "GraphNode",
    "GraphRelation",
    "HealthCondition",
    "LifecycleAction",
    "LifecycleRecommendation",
    "NodeType",
    "RelationType",
    "UnknownEdgeStatusError",
    "UnknownNodeReferenceError",
    "UnknownNodeTypeError",
    "UnknownRelationTypeError",
    "add_node",
    "add_relation",
    "analyse_edge",
    "analyse_edges",
    "assess_edge_health",
    "attribute_condition",
    "attribute_edge",
    "average_confidence",
    "build_edge_definition",
    "build_edge_definitions",
    "build_edge_graph",
    "compute_volatility",
    "connect",
    "derive_assessment_id",
    "derive_edge_id",
    "derive_identifier",
    "derive_measurement_id",
    "derive_node_id",
    "derive_recommendation_id",
    "detect_confidence_degradation",
    "detect_decay",
    "detect_feature_drift",
    "detect_regime_shift",
    "detect_rolling_performance_deterioration",
    "detect_significance_loss",
    "explain_edge",
    "filter_by_status",
    "gather_edge_analysis_inputs",
    "is_valid_edge_intelligence_status",
    "make_node",
    "map_lifecycle_status",
    "mapped_lifecycle_statuses",
    "measure_edge",
    "neighbours",
    "nodes_of_type",
    "recommend_lifecycle_action",
    "summarise_recommendations",
    "summarise_win_rate_change",
    "total_resolved_observations",
    "whole_sample_expectancy",
]
