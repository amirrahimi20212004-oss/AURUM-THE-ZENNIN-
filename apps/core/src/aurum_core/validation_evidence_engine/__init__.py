"""validation_evidence_engine -- the Validation & Evidence Engine
foundation (Milestone 29, ADR-0031). Owns schema
`validation_evidence_engine`. See README.md for full status.

**This evaluates research hypotheses using objective statistical
validation and produces evidence grades -- it never generates a
trading signal, executes a trade, or uses AI/ML/optimisation.** It
imports nothing beyond `common`; `related_hypothesis_id` is stored as
an opaque pointer only, never dereferenced against `hypothesis_engine`.

Named `validation_evidence_engine`, not the bare `validation`, to
avoid collision with the pre-existing `aurum_core.research.validation`
(Milestone 4/11, DOC-15 §7) -- see ADR-0031 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.validation_evidence_engine.events import (
    EvidenceGradeAssigned,
    ValidationArchived,
    ValidationFailed,
    ValidationPassed,
    ValidationRejected,
    ValidationStarted,
)
from aurum_core.validation_evidence_engine.grading import (
    GradingThresholds,
    compute_evidence_grade,
)
from aurum_core.validation_evidence_engine.interfaces import (
    CrossValidator,
    OutOfSampleValidator,
    RobustnessValidator,
    StabilityValidator,
    StatisticalValidator,
    ValidationOutcome,
    WalkForwardValidator,
)
from aurum_core.validation_evidence_engine.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_EVIDENCE_GRADES,
    ALL_VALIDATION_STATUSES,
    ALL_VALIDATION_TYPES,
    EventKind,
    EvidenceGrade,
    LifecycleError,
    ValidationStatus,
    ValidationType,
    is_valid_evidence_grade,
    is_valid_validation_type,
)
from aurum_core.validation_evidence_engine.monitoring import (
    MonitoringSnapshot,
    archive_validation,
    assign_evidence_grade,
    fail_validation,
    pass_validation,
    reject_validation,
    start_validation,
    summarize_monitoring,
)
from aurum_core.validation_evidence_engine.repository import (
    DuplicateValidationError,
    Validation,
    assemble_validation,
    get_validation_row,
    list_by_evidence_grade,
    list_by_hypothesis,
    list_by_status,
    list_by_validation_type,
    list_validations,
)
from aurum_core.validation_evidence_engine.validation import create_validation

__all__ = [
    "ALL_EVENT_KINDS",
    "ALL_EVIDENCE_GRADES",
    "ALL_VALIDATION_STATUSES",
    "ALL_VALIDATION_TYPES",
    "CrossValidator",
    "DuplicateValidationError",
    "EventKind",
    "EvidenceGrade",
    "EvidenceGradeAssigned",
    "GradingThresholds",
    "LifecycleError",
    "MonitoringSnapshot",
    "OutOfSampleValidator",
    "RobustnessValidator",
    "StabilityValidator",
    "StatisticalValidator",
    "Validation",
    "ValidationArchived",
    "ValidationFailed",
    "ValidationOutcome",
    "ValidationPassed",
    "ValidationRejected",
    "ValidationStarted",
    "ValidationStatus",
    "ValidationType",
    "WalkForwardValidator",
    "archive_validation",
    "assemble_validation",
    "assign_evidence_grade",
    "compute_evidence_grade",
    "create_validation",
    "fail_validation",
    "get_validation_row",
    "is_valid_evidence_grade",
    "is_valid_validation_type",
    "list_by_evidence_grade",
    "list_by_hypothesis",
    "list_by_status",
    "list_by_validation_type",
    "list_validations",
    "pass_validation",
    "reject_validation",
    "start_validation",
    "summarize_monitoring",
]
