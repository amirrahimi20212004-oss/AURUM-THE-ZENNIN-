"""alpha_discovery -- the Alpha Discovery Engine foundation (Milestone
35, ADR-0037). Owns schema `alpha_discovery`. See README.md for full
status.

**This manages the lifecycle of candidate alpha signals discovered
from research.** It never performs statistical discovery, machine
learning, optimisation, or trading itself. It imports nothing beyond
`common`; every origin/evidence/assessment reference is stored as an
opaque pointer only, never dereferenced.

Fulfils a future-consumer promise `market_universe`/`research_registry`
/`strategy_evolution` each already made. Deliberately separate from
`discovery` (Milestone 20, self-titled "Alpha Laboratory," which runs
real statistics this module does not) -- see ADR-0037 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.alpha_discovery.assessments import record_assessment
from aurum_core.alpha_discovery.candidates import register_alpha_candidate
from aurum_core.alpha_discovery.classification import validate_confidence
from aurum_core.alpha_discovery.events import (
    AlphaApproved,
    AlphaArchived,
    AlphaDiscovered,
    AlphaRejected,
    AlphaReviewed,
    AlphaSubmitted,
    AlphaValidated,
    AssessmentRecorded,
    EvidenceAttached,
)
from aurum_core.alpha_discovery.evidence import KNOWN_EVIDENCE_TYPES, attach_evidence
from aurum_core.alpha_discovery.lifecycle import (
    ALL_ALPHA_STATUSES,
    ALL_EVENT_KINDS,
    AlphaStatus,
    EventKind,
    LifecycleError,
    is_valid_alpha_status,
)
from aurum_core.alpha_discovery.monitoring import (
    MonitoringSnapshot,
    approve_alpha,
    archive_alpha,
    reject_alpha,
    review_alpha,
    submit_for_review,
    validate_alpha,
)
from aurum_core.alpha_discovery.repository import (
    AlphaAssessment,
    AlphaCandidate,
    AlphaEvidence,
    DuplicateAlphaCandidateError,
    DuplicateAssessmentError,
    DuplicateEvidenceError,
    assemble_assessment,
    assemble_candidate,
    assemble_evidence,
    get_assessment_row,
    get_candidate_row,
    get_evidence_row,
    list_approved,
    list_archived,
    list_assessments_by_candidate,
    list_awaiting_review,
    list_by_hypothesis,
    list_by_relationship,
    list_by_status,
    list_by_strategy,
    list_candidates,
    list_evidence_by_candidate,
    list_recently_validated,
    list_rejected,
)

__all__ = [
    "ALL_ALPHA_STATUSES",
    "ALL_EVENT_KINDS",
    "KNOWN_EVIDENCE_TYPES",
    "AlphaApproved",
    "AlphaArchived",
    "AlphaAssessment",
    "AlphaCandidate",
    "AlphaDiscovered",
    "AlphaEvidence",
    "AlphaRejected",
    "AlphaReviewed",
    "AlphaStatus",
    "AlphaSubmitted",
    "AlphaValidated",
    "AssessmentRecorded",
    "DuplicateAlphaCandidateError",
    "DuplicateAssessmentError",
    "DuplicateEvidenceError",
    "EventKind",
    "EvidenceAttached",
    "LifecycleError",
    "MonitoringSnapshot",
    "approve_alpha",
    "archive_alpha",
    "assemble_assessment",
    "assemble_candidate",
    "assemble_evidence",
    "attach_evidence",
    "get_assessment_row",
    "get_candidate_row",
    "get_evidence_row",
    "is_valid_alpha_status",
    "list_approved",
    "list_archived",
    "list_assessments_by_candidate",
    "list_awaiting_review",
    "list_by_hypothesis",
    "list_by_relationship",
    "list_by_status",
    "list_by_strategy",
    "list_candidates",
    "list_evidence_by_candidate",
    "list_recently_validated",
    "list_rejected",
    "record_assessment",
    "register_alpha_candidate",
    "reject_alpha",
    "review_alpha",
    "submit_for_review",
    "validate_alpha",
    "validate_confidence",
]
