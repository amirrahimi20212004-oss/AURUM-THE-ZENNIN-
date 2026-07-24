"""portfolio.decision_authorization -- the Decision Engine (Milestone
50, ADR-0052). **Extends** `aurum_core.portfolio` (Milestone 24) -- a
third new subpackage alongside `capital_allocation` (Milestone 48) and
`risk_governance` (Milestone 49) -- no new bounded context: same schema
`portfolio`, same role `aurum_portfolio`, same import contract. See the
top-level `aurum_core.portfolio` README for full status.

**This subpackage evaluates whether a portfolio recommendation is
eligible for adoption**, given Research, Portfolio Construction, and
Risk Governance outputs. It represents the deterministic integration
point between those three -- "Research proposes. Allocation
recommends. Risk governs. Decision authorizes." It never performs
research, never performs analytics, never allocates capital, and never
performs risk evaluation -- it consumes already-governed outputs and
produces a final, immutable portfolio decision.

**Deliberately, structurally distinct from `aurum_core.decision_engine`
(Milestone 38)** -- that is a wholly separate, top-level, `common`-only
bounded context (its own `Decision`/`DecisionEvidence`/
`DecisionRecommendation` entities, its own six-state
`created`/`evaluating`/`recommended`/`approved`/`rejected`/`archived`
lifecycle, its own `decision_engine` schema/`aurum_decision_engine`
role) with no integration into `portfolio`/`capital_allocation`/
`risk_governance` at all -- built two milestones before either existed.
This subpackage's own `Decision` entity is a different shape in every
load-bearing respect: it references exactly one `AllocationSet` and one
`RiskReview`, has its own seven-state lifecycle with a genuine
`evaluated -> {approved, rejected}` branch and a distinct `published`
status, and is the deterministic gate a future Execution component is
described as consuming. No import path either direction; named
`decision_authorization`, never the bare `decision`/`decision_engine`,
specifically to avoid the conceptual (not merely lexical) confusion the
instruction's own title ("Decision Engine") would otherwise invite
against the already-existing `aurum_core.decision_engine` module name.
See ADR-0052 Context for the full disclosure.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.portfolio.decision_authorization.conditions import (
    KNOWN_DECISION_CONDITION_TYPES,
    DecisionConditionResult,
    evaluate_decision_conditions,
)
from aurum_core.portfolio.decision_authorization.decision import (
    determine_decision_outcome,
)
from aurum_core.portfolio.decision_authorization.events import (
    DecisionApproved,
    DecisionApprovedWithConditions,
    DecisionArchived,
    DecisionCreated,
    DecisionEvaluated,
    DecisionPublished,
    DecisionRejected,
    DecisionSuperseded,
)
from aurum_core.portfolio.decision_authorization.facts import (
    DecisionAllocationContext,
    DecisionFacts,
    gather_decision_facts,
)
from aurum_core.portfolio.decision_authorization.generation import (
    DecisionResult,
    register_decision,
)
from aurum_core.portfolio.decision_authorization.lifecycle import (
    ALL_DECISION_EVENT_KINDS,
    ALL_DECISION_OUTCOMES,
    ALL_DECISION_STATUSES,
    DecisionEventKind,
    DecisionLifecycleError,
    DecisionOutcome,
    DecisionStatus,
    assert_legal_decision_transition,
    is_valid_decision_status,
    resolve_decision_status,
)
from aurum_core.portfolio.decision_authorization.lifecycle_ops import (
    archive_decision,
    publish_decision,
)
from aurum_core.portfolio.decision_authorization.monitoring import (
    DecisionTrendPoint,
    PublicationHistoryPoint,
    compute_approval_rate,
    compute_average_decision_score,
    compute_conditional_approval_rate,
    compute_decision_confidence_distribution,
    compute_decision_count,
    compute_decision_trend,
    compute_governance_completion,
    compute_outcome_distribution,
    compute_portfolio_readiness,
    compute_publication_history,
    compute_rejection_rate,
)
from aurum_core.portfolio.decision_authorization.reasons import (
    KNOWN_DECISION_REASON_TYPES,
    DecisionReasonRecord,
    build_decision_reasons,
)
from aurum_core.portfolio.decision_authorization.repository import (
    Decision,
    DecisionAudit,
    DecisionHistory,
    DecisionReason,
    DecisionSnapshot,
    DuplicateDecisionAuditError,
    DuplicateDecisionError,
    DuplicateDecisionHistoryError,
    DuplicateDecisionReasonError,
    DuplicateDecisionSnapshotError,
    assemble_decision,
    assemble_decision_audit,
    assemble_decision_history,
    assemble_decision_reason,
    assemble_decision_snapshot,
    get_audit_for_decision,
    get_current_decision_for_allocation_set,
    get_decision_by_version,
    get_latest_decision,
    get_latest_decision_for_allocation_set,
    get_snapshot_for_decision,
    list_all_decisions,
    list_decision_history_for_allocation_set,
    list_decisions_by_outcome,
    list_decisions_by_status,
    list_decisions_for_allocation_set,
    list_published_decisions,
    list_reasons_for_decision,
    list_rejected_decisions,
)
from aurum_core.portfolio.decision_authorization.scoring import (
    KNOWN_DECISION_ASSESSMENT_DIMENSIONS,
    DecisionParameters,
    compute_allocation_completeness,
    compute_base_assessment_scores,
    compute_decision_confidence,
    compute_governance_readiness,
    compute_overall_decision_score,
    compute_research_completeness,
    compute_weighted_allocation_score,
    default_decision_parameters,
    extract_reused_risk_assessments,
)

__all__ = [
    "ALL_DECISION_EVENT_KINDS",
    "ALL_DECISION_OUTCOMES",
    "ALL_DECISION_STATUSES",
    "KNOWN_DECISION_ASSESSMENT_DIMENSIONS",
    "KNOWN_DECISION_CONDITION_TYPES",
    "KNOWN_DECISION_REASON_TYPES",
    "Decision",
    "DecisionAllocationContext",
    "DecisionApproved",
    "DecisionApprovedWithConditions",
    "DecisionArchived",
    "DecisionAudit",
    "DecisionConditionResult",
    "DecisionCreated",
    "DecisionEvaluated",
    "DecisionEventKind",
    "DecisionFacts",
    "DecisionHistory",
    "DecisionLifecycleError",
    "DecisionOutcome",
    "DecisionParameters",
    "DecisionPublished",
    "DecisionReason",
    "DecisionReasonRecord",
    "DecisionRejected",
    "DecisionResult",
    "DecisionSnapshot",
    "DecisionStatus",
    "DecisionSuperseded",
    "DecisionTrendPoint",
    "DuplicateDecisionAuditError",
    "DuplicateDecisionError",
    "DuplicateDecisionHistoryError",
    "DuplicateDecisionReasonError",
    "DuplicateDecisionSnapshotError",
    "PublicationHistoryPoint",
    "archive_decision",
    "assemble_decision",
    "assemble_decision_audit",
    "assemble_decision_history",
    "assemble_decision_reason",
    "assemble_decision_snapshot",
    "assert_legal_decision_transition",
    "build_decision_reasons",
    "compute_allocation_completeness",
    "compute_approval_rate",
    "compute_average_decision_score",
    "compute_base_assessment_scores",
    "compute_conditional_approval_rate",
    "compute_decision_confidence",
    "compute_decision_confidence_distribution",
    "compute_decision_count",
    "compute_decision_trend",
    "compute_governance_completion",
    "compute_governance_readiness",
    "compute_outcome_distribution",
    "compute_overall_decision_score",
    "compute_portfolio_readiness",
    "compute_publication_history",
    "compute_rejection_rate",
    "compute_research_completeness",
    "compute_weighted_allocation_score",
    "default_decision_parameters",
    "determine_decision_outcome",
    "evaluate_decision_conditions",
    "extract_reused_risk_assessments",
    "gather_decision_facts",
    "get_audit_for_decision",
    "get_current_decision_for_allocation_set",
    "get_decision_by_version",
    "get_latest_decision",
    "get_latest_decision_for_allocation_set",
    "get_snapshot_for_decision",
    "is_valid_decision_status",
    "list_all_decisions",
    "list_decision_history_for_allocation_set",
    "list_decisions_by_outcome",
    "list_decisions_by_status",
    "list_decisions_for_allocation_set",
    "list_published_decisions",
    "list_reasons_for_decision",
    "list_rejected_decisions",
    "publish_decision",
    "register_decision",
    "resolve_decision_status",
]
