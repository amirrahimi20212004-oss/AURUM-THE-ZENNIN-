"""decision_engine -- the Decision Engine foundation (Milestone 38,
ADR-0040). Owns schema `decision_engine`. See README.md for full
status.

**This module transforms already-validated research into deterministic,
explainable investment decisions -- the final stage of Aurum's research
pipeline before any future execution or order-management system.** It
performs no trading execution, order routing, portfolio optimisation,
statistical calculations, machine learning, or AI inference. It imports
nothing beyond `common`.

Deliberately separate from `pipeline`'s own `decisions` schema
(Milestone 1, per-candle/per-run bookkeeping),
`research.promotion.recommend_promotion` (Milestone 11, an unpersisted
four-outcome synthesis), `challenger`'s binary promotion verdict
(Milestone 14, computed via real backtest execution), and
`portfolio_intelligence.PortfolioRecommendation` (Milestone 37, scoped
to one portfolio's own lifecycle) -- see ADR-0040 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.decision_engine.classification import KNOWN_SOURCE_MODULES
from aurum_core.decision_engine.decisions import create_decision
from aurum_core.decision_engine.events import (
    DecisionApproved,
    DecisionArchived,
    DecisionCreated,
    DecisionEvaluationStarted,
    DecisionRejected,
    EvidenceAttached,
    RecommendationAccepted,
    RecommendationDeclined,
    RecommendationGenerated,
    RecommendationReviewed,
)
from aurum_core.decision_engine.evidence import attach_evidence
from aurum_core.decision_engine.lifecycle import (
    ALL_DECISION_STATUSES,
    ALL_EVENT_KINDS,
    ALL_EVIDENCE_STATUSES,
    ALL_RECOMMENDATION_STATUSES,
    DecisionStatus,
    EventKind,
    EvidenceStatus,
    LifecycleError,
    RecommendationStatus,
    is_valid_decision_status,
    is_valid_evidence_status,
    is_valid_recommendation_status,
)
from aurum_core.decision_engine.monitoring import (
    MonitoringSnapshot,
    accept_recommendation,
    approve_decision,
    archive_decision,
    begin_evaluation,
    decline_recommendation,
    reject_decision,
    review_recommendation,
    summarize_monitoring,
)
from aurum_core.decision_engine.recommendations import generate_recommendation
from aurum_core.decision_engine.repository import (
    Decision,
    DecisionEvidence,
    DecisionRecommendation,
    DuplicateDecisionError,
    DuplicateEvidenceError,
    DuplicateRecommendationError,
    assemble_decision,
    assemble_evidence,
    assemble_recommendation,
    get_decision_row,
    get_evidence_row,
    get_recommendation_row,
    list_active_decisions,
    list_approved_decisions,
    list_archived_decisions,
    list_decisions,
    list_decisions_by_priority,
    list_decisions_by_status,
    list_evidence_by_decision,
    list_evidence_by_source_module,
    list_recommendations_awaiting_review,
    list_recommendations_by_decision,
    list_rejected_decisions,
)

__all__ = [
    "ALL_DECISION_STATUSES",
    "ALL_EVENT_KINDS",
    "ALL_EVIDENCE_STATUSES",
    "ALL_RECOMMENDATION_STATUSES",
    "KNOWN_SOURCE_MODULES",
    "Decision",
    "DecisionApproved",
    "DecisionArchived",
    "DecisionCreated",
    "DecisionEvaluationStarted",
    "DecisionEvidence",
    "DecisionRecommendation",
    "DecisionRejected",
    "DecisionStatus",
    "DuplicateDecisionError",
    "DuplicateEvidenceError",
    "DuplicateRecommendationError",
    "EventKind",
    "EvidenceAttached",
    "EvidenceStatus",
    "LifecycleError",
    "MonitoringSnapshot",
    "RecommendationAccepted",
    "RecommendationDeclined",
    "RecommendationGenerated",
    "RecommendationReviewed",
    "RecommendationStatus",
    "accept_recommendation",
    "approve_decision",
    "archive_decision",
    "assemble_decision",
    "assemble_evidence",
    "assemble_recommendation",
    "attach_evidence",
    "begin_evaluation",
    "create_decision",
    "decline_recommendation",
    "generate_recommendation",
    "get_decision_row",
    "get_evidence_row",
    "get_recommendation_row",
    "is_valid_decision_status",
    "is_valid_evidence_status",
    "is_valid_recommendation_status",
    "list_active_decisions",
    "list_approved_decisions",
    "list_archived_decisions",
    "list_decisions",
    "list_decisions_by_priority",
    "list_decisions_by_status",
    "list_evidence_by_decision",
    "list_evidence_by_source_module",
    "list_recommendations_awaiting_review",
    "list_recommendations_by_decision",
    "list_rejected_decisions",
    "reject_decision",
    "review_recommendation",
    "summarize_monitoring",
]
