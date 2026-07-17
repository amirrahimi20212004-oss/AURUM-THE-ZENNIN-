"""relationship_discovery -- the Relationship Discovery Engine
foundation (Milestone 27, ADR-0029). Owns schema
`relationship_discovery`. See README.md for full status.

**This discovers, validates, monitors, and scores statistically
significant relationships between financial instruments -- it never
generates a trading signal, executes a trade, or uses AI/ML.** It
imports nothing beyond `common`; all price/return series are
caller-supplied, never fetched from `marketdata`.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.relationship_discovery.discovery import (
    DiscoveryOutcome,
    discover_relationship,
)
from aurum_core.relationship_discovery.events import (
    RelationshipActivated,
    RelationshipDecayed,
    RelationshipDiscovered,
    RelationshipRetired,
    RelationshipValidated,
    RelationshipWeakened,
)
from aurum_core.relationship_discovery.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_RELATIONSHIP_STATUSES,
    ALL_RELATIONSHIP_TYPES,
    EventKind,
    LifecycleError,
    RelationshipStatus,
    RelationshipType,
    is_valid_relationship_status,
    is_valid_relationship_type,
)
from aurum_core.relationship_discovery.monitoring import (
    MonitoringSnapshot,
    StabilityParameters,
    activate_relationship,
    evaluate_stability,
    retire_relationship,
    revalidate_relationship,
    summarize_monitoring,
)
from aurum_core.relationship_discovery.repository import (
    DuplicateRelationshipError,
    Relationship,
    assemble_relationship,
    get_relationship_row,
    list_active_relationships,
    list_by_asset,
    list_by_relationship_type,
    list_relationships,
    list_weakening_relationships,
)
from aurum_core.relationship_discovery.scoring import (
    compute_confidence_score,
    compute_stability_score,
    compute_strength_score,
)
from aurum_core.relationship_discovery.statistics import (
    CointegrationTest,
    CointegrationTestResult,
    HalfLifeEstimator,
    SpreadStatistics,
    lagged_correlation,
    mean,
    pearson_correlation,
    rolling_correlation,
    spearman_correlation,
    spread_statistics,
    stdev,
    zscore,
    zscore_series,
)
from aurum_core.relationship_discovery.validation import (
    ValidationParameters,
    ValidationResult,
    validate_relationship_candidate,
)

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_RELATIONSHIP_STATUSES",
    "ALL_RELATIONSHIP_TYPES",
    "CointegrationTest",
    "CointegrationTestResult",
    "DiscoveryOutcome",
    "DuplicateRelationshipError",
    "EventKind",
    "HalfLifeEstimator",
    "LifecycleError",
    "MonitoringSnapshot",
    "Relationship",
    "RelationshipActivated",
    "RelationshipDecayed",
    "RelationshipDiscovered",
    "RelationshipRetired",
    "RelationshipStatus",
    "RelationshipType",
    "RelationshipValidated",
    "RelationshipWeakened",
    "SpreadStatistics",
    "StabilityParameters",
    "ValidationParameters",
    "ValidationResult",
    "activate_relationship",
    "assemble_relationship",
    "compute_confidence_score",
    "compute_stability_score",
    "compute_strength_score",
    "discover_relationship",
    "evaluate_stability",
    "get_relationship_row",
    "is_valid_relationship_status",
    "is_valid_relationship_type",
    "lagged_correlation",
    "list_active_relationships",
    "list_by_asset",
    "list_by_relationship_type",
    "list_relationships",
    "list_weakening_relationships",
    "mean",
    "pearson_correlation",
    "retire_relationship",
    "revalidate_relationship",
    "rolling_correlation",
    "spearman_correlation",
    "spread_statistics",
    "stdev",
    "summarize_monitoring",
    "validate_relationship_candidate",
    "zscore",
    "zscore_series",
]
