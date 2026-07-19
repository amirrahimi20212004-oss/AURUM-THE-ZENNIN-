"""research.edge_lifecycle -- the Edge Lifecycle Manager (Milestone 44,
ADR-0046). **Extends** the existing `research` schema/role (Milestone 3
onward) -- no new bounded context. See the top-level `aurum_core.research`
README for full status.

**This subpackage governs the complete lifecycle of research edges**:
recording, monitoring, evaluating, promoting, retiring, and preserving
the history of validated statistical relationships (Correlation,
Cointegration, Lead/Lag, Regime-specific, and future analysis types). It
does not discover new edges, does not execute trades, does not size
positions, and does not perform portfolio optimisation. Health scoring
is a deterministic, configurable-weight combination of caller-supplied
and internally-derived sub-scores -- no ML, no Bayesian updating, no
reinforcement learning, no HMM anywhere in this module.

Deliberately separate from `aurum_core.edge` (Milestone 16/17) -- a
severe naming collision this milestone discloses at length (ADR-0046
Context): `aurum_core.edge` already imports `research`, so `research`
importing it back would be a genuine circular import. `EdgeEvidence
.analysis_reference` is therefore an opaque, never-dereferenced string,
not a validated cross-module reference.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research.edge_lifecycle.edges import register_edge
from aurum_core.research.edge_lifecycle.events import (
    EdgeActivated,
    EdgeEvidenceAdded,
    EdgeHealthUpdated,
    EdgeMonitoringStarted,
    EdgeRegistered,
    EdgeRetired,
    EdgeReviewStarted,
    EdgeValidated,
    EdgeWeakeningDetected,
)
from aurum_core.research.edge_lifecycle.evidence import (
    KNOWN_ANALYSIS_TYPES,
    add_edge_evidence,
)
from aurum_core.research.edge_lifecycle.health import (
    EdgeLifecycleParameters,
    compute_age_in_days,
    compute_durability,
    compute_health_score,
    compute_historical_persistence,
    compute_validation_success,
    record_health_evaluation,
)
from aurum_core.research.edge_lifecycle.lifecycle import (
    ALL_EDGE_EVENT_KINDS,
    ALL_EDGE_STATUSES,
    EdgeEventKind,
    EdgeLifecycleError,
    EdgeStatus,
    is_valid_edge_status,
)
from aurum_core.research.edge_lifecycle.monitoring import (
    HealthScoreDistribution,
    compute_average_edge_lifetime,
    compute_average_evidence_count,
    compute_health_score_distribution,
    compute_validation_frequency,
    list_highest_confidence_edges,
    list_longest_surviving_edges,
    list_recently_promoted_edges,
    list_recently_retired_edges,
    list_weakest_edges,
    retire_edge,
)
from aurum_core.research.edge_lifecycle.repository import (
    DuplicateEdgeError,
    DuplicateEdgeEvidenceError,
    DuplicateEdgeHealthError,
    Edge,
    EdgeEvidence,
    EdgeHealth,
    EdgeLifecycleEvent,
    assemble_edge,
    assemble_edge_evidence,
    assemble_edge_health,
    get_edge_evidence_row,
    get_edge_health_row,
    get_edge_row,
    get_latest_edge_health,
    list_active_edges,
    list_all_edges,
    list_candidate_edges,
    list_edge_evidence,
    list_edge_health_history,
    list_edge_lifecycle_events,
    list_edges_by_analysis_reference,
    list_edges_by_confidence,
    list_edges_by_regime,
    list_edges_by_status,
    list_retired_edges,
    list_weakening_edges,
)

__all__ = [
    "ALL_EDGE_EVENT_KINDS",
    "ALL_EDGE_STATUSES",
    "KNOWN_ANALYSIS_TYPES",
    "DuplicateEdgeError",
    "DuplicateEdgeEvidenceError",
    "DuplicateEdgeHealthError",
    "Edge",
    "EdgeActivated",
    "EdgeEventKind",
    "EdgeEvidence",
    "EdgeEvidenceAdded",
    "EdgeHealth",
    "EdgeHealthUpdated",
    "EdgeLifecycleError",
    "EdgeLifecycleEvent",
    "EdgeLifecycleParameters",
    "EdgeMonitoringStarted",
    "EdgeRegistered",
    "EdgeRetired",
    "EdgeReviewStarted",
    "EdgeStatus",
    "EdgeValidated",
    "EdgeWeakeningDetected",
    "HealthScoreDistribution",
    "add_edge_evidence",
    "assemble_edge",
    "assemble_edge_evidence",
    "assemble_edge_health",
    "compute_age_in_days",
    "compute_average_edge_lifetime",
    "compute_average_evidence_count",
    "compute_durability",
    "compute_health_score",
    "compute_health_score_distribution",
    "compute_historical_persistence",
    "compute_validation_frequency",
    "compute_validation_success",
    "get_edge_evidence_row",
    "get_edge_health_row",
    "get_edge_row",
    "get_latest_edge_health",
    "is_valid_edge_status",
    "list_active_edges",
    "list_all_edges",
    "list_candidate_edges",
    "list_edge_evidence",
    "list_edge_health_history",
    "list_edge_lifecycle_events",
    "list_edges_by_analysis_reference",
    "list_edges_by_confidence",
    "list_edges_by_regime",
    "list_edges_by_status",
    "list_highest_confidence_edges",
    "list_longest_surviving_edges",
    "list_recently_promoted_edges",
    "list_recently_retired_edges",
    "list_retired_edges",
    "list_weakening_edges",
    "list_weakest_edges",
    "record_health_evaluation",
    "register_edge",
    "retire_edge",
]
