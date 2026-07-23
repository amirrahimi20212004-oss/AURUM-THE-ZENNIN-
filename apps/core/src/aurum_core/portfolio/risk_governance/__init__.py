"""portfolio.risk_governance -- the Risk & Capital Governance Engine
(Milestone 49, ADR-0051). **Extends** `aurum_core.portfolio` (Milestone
24) -- a second new subpackage alongside `capital_allocation`
(Milestone 48) and the existing flat `portfolio` submodules -- no new
bounded context: same schema `portfolio`, same role `aurum_portfolio`,
same import contract. See the top-level `aurum_core.portfolio` README
for full status.

**This subpackage independently evaluates Allocation Sets against
deterministic portfolio risk policies.** It protects capital and
enforces portfolio governance. It does not perform research, does not
perform analytics, does not allocate capital, and does not execute
trades -- it approves, constrains (with warnings), or rejects an
already-final allocation recommendation.

**Deliberately, structurally distinct from `aurum_core.risk`
(Milestone 10)** -- that is a wholly separate, top-level bounded
context governing *per-trade* position sizing and account protection
(`DeterministicRiskEvaluator`, `RiskApproval`/`RiskVeto`), feeding
`pipeline.UltronCoordinator` live. This subpackage governs
*portfolio-level* allocation recommendations, one `AllocationSet` at a
time, entirely after the fact and entirely independent of any live
trading decision. No import path either direction; named
`risk_governance`, never the bare `risk`, specifically to avoid the
conceptual (not merely lexical) confusion the instruction's own title
("Risk & Capital Governance") would otherwise invite against the
already-existing `aurum_core.risk` module name. See ADR-0051 Context
for the full disclosure.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.portfolio.risk_governance.constraints import (
    ConstraintCheckResult,
    ViolationRecord,
    build_violations,
    evaluate_risk_constraints,
)
from aurum_core.portfolio.risk_governance.decision import determine_governance_decision
from aurum_core.portfolio.risk_governance.events import (
    ConstraintEvaluated,
    RiskApproved,
    RiskApprovedWithWarnings,
    RiskRejected,
    RiskReviewArchived,
    RiskReviewCompleted,
    RiskReviewCreated,
    RiskReviewSuperseded,
    RiskViolationRecorded,
)
from aurum_core.portfolio.risk_governance.facts import (
    AllocationGovernanceContext,
    AllocationSetGovernanceFacts,
    gather_allocation_set_facts,
)
from aurum_core.portfolio.risk_governance.generation import (
    RiskReviewResult,
    register_risk_review,
)
from aurum_core.portfolio.risk_governance.lifecycle import (
    ALL_RISK_GOVERNANCE_OUTCOMES,
    ALL_RISK_REVIEW_EVENT_KINDS,
    ALL_RISK_REVIEW_STATUSES,
    RiskGovernanceOutcome,
    RiskReviewEventKind,
    RiskReviewLifecycleError,
    RiskReviewStatus,
    assert_legal_risk_review_transition,
    is_valid_risk_review_status,
    resolve_risk_review_status,
)
from aurum_core.portfolio.risk_governance.lifecycle_ops import archive_risk_review
from aurum_core.portfolio.risk_governance.monitoring import (
    MostViolatedConstraint,
    PortfolioHealthTrendPoint,
    RiskTrendPoint,
    compute_approval_rate,
    compute_average_governance_score,
    compute_average_leverage,
    compute_average_portfolio_volatility,
    compute_constraint_distribution,
    compute_outcome_distribution,
    compute_portfolio_health_trend,
    compute_rejection_rate,
    compute_review_count,
    compute_risk_trend,
    compute_violation_distribution,
    list_most_violated_constraints,
)
from aurum_core.portfolio.risk_governance.repository import (
    DuplicateRiskConstraintError,
    DuplicateRiskDecisionError,
    DuplicateRiskReviewError,
    DuplicateRiskReviewHistoryError,
    DuplicateRiskViolationError,
    RiskConstraint,
    RiskDecision,
    RiskReview,
    RiskReviewHistory,
    RiskViolation,
    assemble_risk_constraint,
    assemble_risk_decision,
    assemble_risk_review,
    assemble_risk_review_history,
    assemble_risk_violation,
    get_current_risk_review_for_allocation_set,
    get_decision_for_review,
    get_latest_risk_review,
    get_latest_risk_review_for_allocation_set,
    get_risk_review_by_version,
    list_all_risk_reviews,
    list_approved_risk_reviews,
    list_constraints_for_review,
    list_rejected_risk_reviews,
    list_risk_review_history_for_allocation_set,
    list_risk_reviews_by_constraint_type,
    list_risk_reviews_by_outcome,
    list_risk_reviews_by_status,
    list_risk_reviews_for_allocation_set,
    list_violations_for_review,
)
from aurum_core.portfolio.risk_governance.scoring import (
    KNOWN_RISK_ASSESSMENT_DIMENSIONS,
    KNOWN_RISK_CONSTRAINT_TYPES,
    RiskGovernanceParameters,
    compute_base_assessment_scores,
    compute_constraint_compliance_score,
    compute_largest_allocation_weight,
    compute_overall_governance_score,
    default_risk_governance_parameters,
)

__all__ = [
    "ALL_RISK_GOVERNANCE_OUTCOMES",
    "ALL_RISK_REVIEW_EVENT_KINDS",
    "ALL_RISK_REVIEW_STATUSES",
    "KNOWN_RISK_ASSESSMENT_DIMENSIONS",
    "KNOWN_RISK_CONSTRAINT_TYPES",
    "AllocationGovernanceContext",
    "AllocationSetGovernanceFacts",
    "ConstraintCheckResult",
    "ConstraintEvaluated",
    "DuplicateRiskConstraintError",
    "DuplicateRiskDecisionError",
    "DuplicateRiskReviewError",
    "DuplicateRiskReviewHistoryError",
    "DuplicateRiskViolationError",
    "MostViolatedConstraint",
    "PortfolioHealthTrendPoint",
    "RiskApproved",
    "RiskApprovedWithWarnings",
    "RiskConstraint",
    "RiskDecision",
    "RiskGovernanceOutcome",
    "RiskGovernanceParameters",
    "RiskRejected",
    "RiskReview",
    "RiskReviewArchived",
    "RiskReviewCompleted",
    "RiskReviewCreated",
    "RiskReviewEventKind",
    "RiskReviewHistory",
    "RiskReviewLifecycleError",
    "RiskReviewResult",
    "RiskReviewStatus",
    "RiskReviewSuperseded",
    "RiskTrendPoint",
    "RiskViolation",
    "RiskViolationRecorded",
    "ViolationRecord",
    "archive_risk_review",
    "assemble_risk_constraint",
    "assemble_risk_decision",
    "assemble_risk_review",
    "assemble_risk_review_history",
    "assemble_risk_violation",
    "assert_legal_risk_review_transition",
    "build_violations",
    "compute_approval_rate",
    "compute_average_governance_score",
    "compute_average_leverage",
    "compute_average_portfolio_volatility",
    "compute_base_assessment_scores",
    "compute_constraint_compliance_score",
    "compute_constraint_distribution",
    "compute_largest_allocation_weight",
    "compute_outcome_distribution",
    "compute_overall_governance_score",
    "compute_portfolio_health_trend",
    "compute_rejection_rate",
    "compute_review_count",
    "compute_risk_trend",
    "compute_violation_distribution",
    "default_risk_governance_parameters",
    "determine_governance_decision",
    "evaluate_risk_constraints",
    "gather_allocation_set_facts",
    "get_current_risk_review_for_allocation_set",
    "get_decision_for_review",
    "get_latest_risk_review",
    "get_latest_risk_review_for_allocation_set",
    "get_risk_review_by_version",
    "is_valid_risk_review_status",
    "list_all_risk_reviews",
    "list_approved_risk_reviews",
    "list_constraints_for_review",
    "list_most_violated_constraints",
    "list_rejected_risk_reviews",
    "list_risk_review_history_for_allocation_set",
    "list_risk_reviews_by_constraint_type",
    "list_risk_reviews_by_outcome",
    "list_risk_reviews_by_status",
    "list_risk_reviews_for_allocation_set",
    "list_violations_for_review",
    "register_risk_review",
    "resolve_risk_review_status",
]
