"""research_registry -- the Research Experiment Registry foundation
(Milestone 33, ADR-0035). Owns schema `research_registry`. See
README.md for full status.

**This is the permanent institutional memory of Aurum -- every research
experiment performed by any module is eventually recorded here, whether
it succeeds or fails.** It never performs research, optimisation, AI,
or statistical calculation itself. It imports nothing beyond `common`;
related-entity references and evidence references are stored as opaque
pointers only, never dereferenced.

Deliberately separate from `research.experiments` (a narrow,
hypothesis-gated tracker wired directly into `research.execution`/
`research.hypotheses`/`research.metrics`, Milestone 4) and `registry`
(strategy/config/risk-profile versioning, Milestone 1) -- see ADR-0035
Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research_registry.classification import (
    KNOWN_SOURCE_MODULES,
    validate_confidence,
)
from aurum_core.research_registry.events import (
    EvidenceAttached,
    ExperimentApproved,
    ExperimentArchived,
    ExperimentCompleted,
    ExperimentCreated,
    ExperimentRejected,
    ExperimentReviewed,
    ExperimentStarted,
    ResultRecorded,
)
from aurum_core.research_registry.evidence import (
    KNOWN_EVIDENCE_KINDS,
    EvidenceReference,
    attach_evidence,
)
from aurum_core.research_registry.experiments import create_experiment
from aurum_core.research_registry.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_EXPERIMENT_STATUSES,
    EventKind,
    ExperimentStatus,
    LifecycleError,
    is_valid_experiment_status,
)
from aurum_core.research_registry.monitoring import (
    MonitoringSnapshot,
    approve_experiment,
    archive_experiment,
    complete_experiment,
    reject_experiment,
    review_experiment,
    start_experiment,
)
from aurum_core.research_registry.repository import (
    DuplicateExperimentError,
    DuplicateResultError,
    ExperimentResult,
    ResearchExperiment,
    assemble_experiment,
    assemble_result,
    get_experiment_row,
    get_result_row,
    list_approved,
    list_archived,
    list_by_hypothesis,
    list_by_module,
    list_by_relationship,
    list_by_status,
    list_experiments,
    list_recently_completed,
    list_rejected,
    list_results_by_experiment,
)
from aurum_core.research_registry.results import record_result

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_EXPERIMENT_STATUSES",
    "KNOWN_EVIDENCE_KINDS",
    "KNOWN_SOURCE_MODULES",
    "DuplicateExperimentError",
    "DuplicateResultError",
    "EventKind",
    "EvidenceAttached",
    "EvidenceReference",
    "ExperimentApproved",
    "ExperimentArchived",
    "ExperimentCompleted",
    "ExperimentCreated",
    "ExperimentRejected",
    "ExperimentResult",
    "ExperimentReviewed",
    "ExperimentStarted",
    "ExperimentStatus",
    "LifecycleError",
    "MonitoringSnapshot",
    "ResearchExperiment",
    "ResultRecorded",
    "approve_experiment",
    "archive_experiment",
    "assemble_experiment",
    "assemble_result",
    "attach_evidence",
    "complete_experiment",
    "create_experiment",
    "get_experiment_row",
    "get_result_row",
    "is_valid_experiment_status",
    "list_approved",
    "list_archived",
    "list_by_hypothesis",
    "list_by_module",
    "list_by_relationship",
    "list_by_status",
    "list_experiments",
    "list_recently_completed",
    "list_rejected",
    "list_results_by_experiment",
    "record_result",
    "reject_experiment",
    "review_experiment",
    "start_experiment",
    "validate_confidence",
]
