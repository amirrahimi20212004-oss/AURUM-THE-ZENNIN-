"""hypothesis_engine -- the Hypothesis Engine foundation (Milestone 28,
ADR-0030). Owns schema `hypothesis_engine`. See README.md for full
status.

**This creates, manages, and tracks structured research hypotheses --
it never generates a trading signal, executes a trade, or uses AI/ML/
LLMs.** It imports nothing beyond `common`; evidence references
(including `related_relationships`) are stored as opaque pointers
only, never dereferenced against `relationship_discovery`/
`knowledge_graph`.

Named `hypothesis_engine`, not the bare `hypotheses`, to avoid
collision with the pre-existing `aurum_core.research.hypotheses`
(Milestone 1/3, DOC-15 §4) -- see ADR-0030 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.hypothesis_engine.events import (
    HypothesisAccepted,
    HypothesisArchived,
    HypothesisConfirmed,
    HypothesisCreated,
    HypothesisRejected,
    HypothesisValidationStarted,
)
from aurum_core.hypothesis_engine.evidence import (
    ALL_EVIDENCE_KINDS,
    EvidenceKind,
    EvidenceReference,
    associate_evidence,
)
from aurum_core.hypothesis_engine.hypotheses import assign_priority, create_hypothesis
from aurum_core.hypothesis_engine.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_HYPOTHESIS_STATUSES,
    ALL_ORIGINS,
    KNOWN_RESEARCH_DOMAINS,
    EventKind,
    HypothesisStatus,
    LifecycleError,
    Origin,
    is_valid_hypothesis_status,
    is_valid_origin,
)
from aurum_core.hypothesis_engine.monitoring import (
    MonitoringSnapshot,
    accept_hypothesis,
    archive_hypothesis,
    confirm_hypothesis,
    reject_hypothesis,
    revalidate_hypothesis,
    start_validation,
    summarize_monitoring,
)
from aurum_core.hypothesis_engine.priorities import (
    PriorityFactors,
    PriorityWeights,
    compute_effective_priority,
)
from aurum_core.hypothesis_engine.repository import (
    DuplicateHypothesisError,
    Hypothesis,
    assemble_hypothesis,
    get_hypothesis_row,
    list_by_domain,
    list_by_priority,
    list_by_related_asset,
    list_by_relationship,
    list_by_status,
    list_hypotheses,
)

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_EVIDENCE_KINDS",
    "ALL_HYPOTHESIS_STATUSES",
    "ALL_ORIGINS",
    "KNOWN_RESEARCH_DOMAINS",
    "DuplicateHypothesisError",
    "EventKind",
    "EvidenceKind",
    "EvidenceReference",
    "Hypothesis",
    "HypothesisAccepted",
    "HypothesisArchived",
    "HypothesisConfirmed",
    "HypothesisCreated",
    "HypothesisRejected",
    "HypothesisStatus",
    "HypothesisValidationStarted",
    "LifecycleError",
    "MonitoringSnapshot",
    "Origin",
    "PriorityFactors",
    "PriorityWeights",
    "accept_hypothesis",
    "archive_hypothesis",
    "assemble_hypothesis",
    "assign_priority",
    "associate_evidence",
    "compute_effective_priority",
    "confirm_hypothesis",
    "create_hypothesis",
    "get_hypothesis_row",
    "is_valid_hypothesis_status",
    "is_valid_origin",
    "list_by_domain",
    "list_by_priority",
    "list_by_related_asset",
    "list_by_relationship",
    "list_by_status",
    "list_hypotheses",
    "reject_hypothesis",
    "revalidate_hypothesis",
    "start_validation",
    "summarize_monitoring",
]
