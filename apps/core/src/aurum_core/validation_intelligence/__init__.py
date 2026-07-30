"""Validation Intelligence Engine (Milestone 57, ADR-0059, `docs/75`).

Determines whether a hypothesis produced by `hypothesis_generation`
represents a genuine statistical edge, through deterministic statistical
validation, walk-forward testing, robustness testing, and sensitivity
analysis -- then publishes evidence keyed to the canonical edge
identifier `edge_intelligence` would independently derive for the same
edge.

**Read-only.** It never executes trades, never mutates portfolio state,
never automatically approves a hypothesis, and never performs
presentation. It writes nothing and persists nothing.

**Reuses, rather than duplicates.** Nearly every statistical computation
is the already-shipped Milestone 51 `research.validation_science`
implementation (fourteen metrics, seven bias detectors, seven robustness
dimensions, five overfitting/sensitivity metrics, and the exact
three-branch decision logic), plus `research.robustness`/`research
.walkforward`'s seeded, deterministic tools. It also fulfils the six
`Protocol` interfaces Milestone 29's `validation_evidence_engine` defined
with zero concrete implementations, explicitly deferred to a future
milestone.

See `README.md` for module status, `docs/75` for the full specification,
and ADR-0059 for the full reuse map and why "publish to Edge
Intelligence" means a keyed, immutable artefact rather than a write.
"""

from aurum_core.validation_intelligence.decision import ValidationDecision, decide
from aurum_core.validation_intelligence.engine import (
    ValidationInputs,
    ValidationResult,
    average_score,
    summarise,
    validate_hypotheses,
    validate_hypothesis,
)
from aurum_core.validation_intelligence.evidence import (
    EvidenceBundle,
    build_validation_evidence,
)
from aurum_core.validation_intelligence.explanation import (
    ALL_CONFIDENCE_LABELS,
    ConfidenceLabel,
    ValidationExplanation,
    confidence_label,
    explain_validation,
    render_explanation_lines,
)
from aurum_core.validation_intelligence.identifiers import (
    derive_publication_id,
    derive_report_id,
    derive_validation_id,
    fingerprint_observations,
)
from aurum_core.validation_intelligence.lifecycle import (
    ALL_VALIDATION_STAGES,
    VALIDATION_STAGE_ORDER,
    ValidationStage,
    is_valid_validation_stage,
    stage_index,
)
from aurum_core.validation_intelligence.protocols import (
    CrossValidatorImpl,
    OutOfSampleValidatorImpl,
    RobustnessValidatorImpl,
    StabilityValidatorImpl,
    StatisticalValidatorImpl,
    WalkForwardValidatorImpl,
)
from aurum_core.validation_intelligence.publishing import (
    PublishedValidationEvidence,
    derive_edge_type,
    dominant_regime,
    publish_validation_evidence,
)
from aurum_core.validation_intelligence.reports import (
    ValidationReport,
    ValidationSummary,
    build_validation_report,
)
from aurum_core.validation_intelligence.robustness import (
    RobustnessTestResult,
    run_robustness_testing,
)
from aurum_core.validation_intelligence.sensitivity import (
    ALL_SENSITIVITY_CLASSES,
    SensitivityAnalysisResult,
    SensitivityClass,
    classify_sensitivity,
    run_sensitivity_analysis,
)
from aurum_core.validation_intelligence.statistical import (
    DEFAULT_MINIMUM_SAMPLE_SIZE,
    SampleSizeCheck,
    StatisticalValidationResult,
    check_sample_size,
    run_statistical_validation,
)
from aurum_core.validation_intelligence.walkforward import (
    WalkForwardValidationResult,
    run_walk_forward_validation,
)

__all__ = [
    "ALL_CONFIDENCE_LABELS",
    "ALL_SENSITIVITY_CLASSES",
    "ALL_VALIDATION_STAGES",
    "DEFAULT_MINIMUM_SAMPLE_SIZE",
    "VALIDATION_STAGE_ORDER",
    "ConfidenceLabel",
    "CrossValidatorImpl",
    "EvidenceBundle",
    "OutOfSampleValidatorImpl",
    "PublishedValidationEvidence",
    "RobustnessTestResult",
    "RobustnessValidatorImpl",
    "SampleSizeCheck",
    "SensitivityAnalysisResult",
    "SensitivityClass",
    "StabilityValidatorImpl",
    "StatisticalValidationResult",
    "StatisticalValidatorImpl",
    "ValidationDecision",
    "ValidationExplanation",
    "ValidationInputs",
    "ValidationReport",
    "ValidationResult",
    "ValidationStage",
    "ValidationSummary",
    "WalkForwardValidationResult",
    "WalkForwardValidatorImpl",
    "average_score",
    "build_validation_evidence",
    "build_validation_report",
    "check_sample_size",
    "classify_sensitivity",
    "confidence_label",
    "decide",
    "derive_edge_type",
    "derive_publication_id",
    "derive_report_id",
    "derive_validation_id",
    "dominant_regime",
    "explain_validation",
    "fingerprint_observations",
    "is_valid_validation_stage",
    "publish_validation_evidence",
    "render_explanation_lines",
    "run_robustness_testing",
    "run_sensitivity_analysis",
    "run_statistical_validation",
    "run_walk_forward_validation",
    "stage_index",
    "summarise",
    "validate_hypotheses",
    "validate_hypothesis",
]
