"""operator.operator_intelligence -- the Operator Intelligence Framework
(Milestone 52, ADR-0054). A **new top-level package**, `aurum_core
.operator` -- but deliberately **not** a new bounded context: this
subpackage owns no Postgres schema, no role, no migration, mirroring
`probability`/`execution_analysis`/`feature_mining`'s own "schema-less
analytical layer" precedent rather than the schema-bearing precedent
every other brand-new top-level module in this arc has used
(`research_scheduler`/`hypothesis_engine`/`validation_evidence_engine`/
.../`decision_engine`, each of which *did* gain its own new schema).
Every entity here is a computed, frozen, reproducible value object,
never a persisted row.

**This subpackage is the operator-facing aggregation layer** that
consumes already-approved outputs from Research (`edge_lifecycle`,
`opportunity_ranking`), Validation (`validation_science`), Portfolio
(`capital_allocation`), Risk (`risk_governance`), and Decision
Authorization (`decision_authorization`) -- through each one's own
public interface only, never a mutator.

**Core Principle: Operator Intelligence never creates market opinions.**
It only aggregates, explains, prioritises, and monitors opinions that
have already passed the five governance layers above. It never
generates a trade idea, never overrides a risk/validation/allocation/
decision-authorization outcome -- it may only consume published outputs
and present them in operator-ready form. See ADR-0054 Context for the
full disclosure, including the deliberate naming/architecture
decisions this milestone required.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.operator.operator_intelligence.alerts import (
    ALL_OPERATOR_ALERT_SEVERITIES,
    KNOWN_OPERATOR_ALERT_TYPES,
    OperatorAlert,
    OperatorAlertSeverity,
    detect_operator_alerts,
)
from aurum_core.operator.operator_intelligence.explanation import (
    KNOWN_OPERATOR_EXPLANATION_TARGET_TYPES,
    OperatorExplanation,
    explain_decision,
    explain_opportunity,
)
from aurum_core.operator.operator_intelligence.facts import (
    OperatorEvidenceInput,
    OperatorFacts,
    gather_operator_facts,
)
from aurum_core.operator.operator_intelligence.opportunities import (
    OpportunityOverview,
    PublishedOpportunityView,
    build_opportunity_overview,
    build_published_opportunity_view,
    build_published_opportunity_views,
)
from aurum_core.operator.operator_intelligence.plan import (
    DailyOperatorPlan,
    build_daily_operator_plan,
)
from aurum_core.operator.operator_intelligence.readiness import (
    ALL_OPERATOR_READINESS_LEVELS,
    MarketReadinessView,
    OperatorReadinessAssessment,
    OperatorReadinessLevel,
    PortfolioReadinessView,
    ResearchReadinessView,
    RiskReadinessView,
    ValidationReadinessView,
    compute_market_readiness,
    compute_operator_readiness,
    compute_portfolio_readiness,
    compute_research_readiness,
    compute_risk_readiness,
    compute_validation_readiness,
)
from aurum_core.operator.operator_intelligence.session import (
    OperatorSession,
    open_operator_session,
)
from aurum_core.operator.operator_intelligence.snapshot import (
    OperatorSnapshot,
    build_operator_snapshot,
)
from aurum_core.operator.operator_intelligence.state import (
    OperatorState,
    build_operator_state,
)
from aurum_core.operator.operator_intelligence.summary import (
    OperatorDigest,
    OperatorSummary,
    build_operator_digest,
    build_operator_summary,
)
from aurum_core.operator.operator_intelligence.timeline import (
    OperatorTimeline,
    reconstruct_operator_snapshot_for_date,
    reconstruct_operator_timeline,
)

__all__ = [
    "ALL_OPERATOR_ALERT_SEVERITIES",
    "ALL_OPERATOR_READINESS_LEVELS",
    "KNOWN_OPERATOR_ALERT_TYPES",
    "KNOWN_OPERATOR_EXPLANATION_TARGET_TYPES",
    "DailyOperatorPlan",
    "MarketReadinessView",
    "OperatorAlert",
    "OperatorAlertSeverity",
    "OperatorDigest",
    "OperatorEvidenceInput",
    "OperatorExplanation",
    "OperatorFacts",
    "OperatorReadinessAssessment",
    "OperatorReadinessLevel",
    "OperatorSession",
    "OperatorSnapshot",
    "OperatorState",
    "OperatorSummary",
    "OperatorTimeline",
    "OpportunityOverview",
    "PortfolioReadinessView",
    "PublishedOpportunityView",
    "ResearchReadinessView",
    "RiskReadinessView",
    "ValidationReadinessView",
    "build_daily_operator_plan",
    "build_operator_digest",
    "build_operator_snapshot",
    "build_operator_state",
    "build_operator_summary",
    "build_opportunity_overview",
    "build_published_opportunity_view",
    "build_published_opportunity_views",
    "compute_market_readiness",
    "compute_operator_readiness",
    "compute_portfolio_readiness",
    "compute_research_readiness",
    "compute_risk_readiness",
    "compute_validation_readiness",
    "detect_operator_alerts",
    "explain_decision",
    "explain_opportunity",
    "gather_operator_facts",
    "open_operator_session",
    "reconstruct_operator_snapshot_for_date",
    "reconstruct_operator_timeline",
]
