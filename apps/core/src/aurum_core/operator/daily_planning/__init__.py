"""operator.daily_planning -- the Daily Planning Engine (Milestone 53,
ADR-0055). A new, genuinely persisted subpackage under `aurum_core
.operator` (schema `operator`, role `aurum_operator`, migration `0054`)
-- `operator_intelligence` (Milestone 52) remains schema-less; this
subpackage is the first to need its own tables.

**This bounded context is READ ONLY.** It consumes already-approved
outputs from Research (`edge_lifecycle`, `opportunity_ranking`),
Validation (`validation_science`), Risk (`risk_governance`), Portfolio
(`capital_allocation`), Decision Authorisation (`decision_authorization`)
-- reached almost entirely through one already-computed
`operator_intelligence.OperatorSnapshot`, never re-derived -- plus
`operator_intelligence` itself. It may not modify any upstream system.

**It transforms validated evidence into a clear, operator-ready daily
plan.** It does not generate research, does not validate research, and
does not activate trades. `priority.py`'s own Opportunity Prioritisation
Engine is rule-based and reproducible, never weighted scoring -- see
`priority.py`'s own module docstring for the full disclosure. See
ADR-0055 Context for every other deliberate naming/architecture
decision this milestone required.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.operator.daily_planning.comparison import (
    DailyPlanComparison,
    WatchlistPriorityDelta,
    compare_daily_plans,
)
from aurum_core.operator.daily_planning.explanation import (
    KNOWN_DAILY_PLANNING_EXPLANATION_TARGET_TYPES,
    DailyPlanningExplanation,
    explain_daily_plan,
    explain_watchlist_entry,
)
from aurum_core.operator.daily_planning.facts import (
    KNOWN_MACRO_EVENT_TYPES,
    MACRO_EVENT_IMPORTANCE_LEVELS,
    DailyPlanningEvidenceInput,
    DailyPlanningFacts,
    MacroEvent,
    gather_daily_planning_facts,
)
from aurum_core.operator.daily_planning.generation import (
    DailyPlanGenerationResult,
    generate_daily_plan,
)
from aurum_core.operator.daily_planning.lifecycle import (
    ALL_DAILY_PLAN_EVENT_KINDS,
    ALL_DAILY_PLAN_STATUSES,
    DailyPlanLifecycleError,
    DailyPlanStatus,
    assert_legal_daily_plan_transition,
    is_valid_daily_plan_status,
    resolve_daily_plan_status,
)
from aurum_core.operator.daily_planning.lifecycle_ops import (
    acknowledge_daily_plan,
    archive_daily_plan,
    publish_daily_plan,
    supersede_daily_plan,
)
from aurum_core.operator.daily_planning.monitoring import (
    ReadinessDistribution,
    compute_average_research_confidence,
    compute_average_validation_confidence,
    compute_plan_status_distribution,
    compute_readiness_distribution,
)
from aurum_core.operator.daily_planning.priority import (
    ALL_PRIORITY_LEVELS,
    PriorityAssessment,
    PriorityLevel,
    compute_priority_assessment,
    compute_priority_assessments,
)
from aurum_core.operator.daily_planning.read_models import (
    MacroAgenda,
    OperatorChecklist,
    PortfolioSummary,
    RiskOutlook,
    build_macro_agenda,
    build_operator_checklist,
    build_portfolio_summary,
    build_risk_outlook,
)
from aurum_core.operator.daily_planning.repository import (
    DailyPlanningEvidence,
    DailyPlanVersion,
    WatchlistEntry,
    assemble_daily_plan_version,
    assemble_watchlist_entry,
    get_current_daily_plan_version,
    get_previous_daily_plan_version,
    list_all_daily_plan_versions,
    list_daily_plan_versions_by_date,
    list_evidence_for_plan,
    list_watchlist_entries_for_plan,
)
from aurum_core.operator.daily_planning.scenarios import (
    ALL_SCENARIO_LIKELIHOODS,
    ALL_SCENARIO_TYPES,
    ScenarioAssessment,
    ScenarioLikelihood,
    ScenarioType,
    build_scenario_assessments,
)
from aurum_core.operator.daily_planning.session import (
    DailyPlanningSession,
    open_daily_planning_session,
)
from aurum_core.operator.daily_planning.snapshot import (
    DailyPlan,
    build_current_daily_plan,
    build_daily_plan,
)
from aurum_core.operator.daily_planning.summary import (
    DailyPlanningSummary,
    ExecutiveSummary,
    build_daily_planning_summary,
    build_executive_summary,
)
from aurum_core.operator.daily_planning.timeline import (
    DailyPlanningEvent,
    DailyPlanningTimeline,
    list_daily_plan_history_for_date_range,
    reconstruct_daily_planning_timeline,
)
from aurum_core.operator.daily_planning.watchlist import (
    Watchlist,
    WatchlistEntryDraft,
    build_watchlist,
    build_watchlist_entry_drafts,
)

__all__ = [
    "ALL_DAILY_PLAN_EVENT_KINDS",
    "ALL_DAILY_PLAN_STATUSES",
    "ALL_PRIORITY_LEVELS",
    "ALL_SCENARIO_LIKELIHOODS",
    "ALL_SCENARIO_TYPES",
    "KNOWN_DAILY_PLANNING_EXPLANATION_TARGET_TYPES",
    "KNOWN_MACRO_EVENT_TYPES",
    "MACRO_EVENT_IMPORTANCE_LEVELS",
    "DailyPlan",
    "DailyPlanComparison",
    "DailyPlanGenerationResult",
    "DailyPlanLifecycleError",
    "DailyPlanStatus",
    "DailyPlanVersion",
    "DailyPlanningEvent",
    "DailyPlanningEvidence",
    "DailyPlanningEvidenceInput",
    "DailyPlanningExplanation",
    "DailyPlanningFacts",
    "DailyPlanningSession",
    "DailyPlanningSummary",
    "DailyPlanningTimeline",
    "ExecutiveSummary",
    "MacroAgenda",
    "MacroEvent",
    "OperatorChecklist",
    "PortfolioSummary",
    "PriorityAssessment",
    "PriorityLevel",
    "ReadinessDistribution",
    "RiskOutlook",
    "ScenarioAssessment",
    "ScenarioLikelihood",
    "ScenarioType",
    "Watchlist",
    "WatchlistEntry",
    "WatchlistEntryDraft",
    "WatchlistPriorityDelta",
    "acknowledge_daily_plan",
    "archive_daily_plan",
    "assemble_daily_plan_version",
    "assemble_watchlist_entry",
    "assert_legal_daily_plan_transition",
    "build_current_daily_plan",
    "build_daily_plan",
    "build_daily_planning_summary",
    "build_executive_summary",
    "build_macro_agenda",
    "build_operator_checklist",
    "build_portfolio_summary",
    "build_risk_outlook",
    "build_scenario_assessments",
    "build_watchlist",
    "build_watchlist_entry_drafts",
    "compare_daily_plans",
    "compute_average_research_confidence",
    "compute_average_validation_confidence",
    "compute_plan_status_distribution",
    "compute_priority_assessment",
    "compute_priority_assessments",
    "compute_readiness_distribution",
    "explain_daily_plan",
    "explain_watchlist_entry",
    "gather_daily_planning_facts",
    "generate_daily_plan",
    "get_current_daily_plan_version",
    "get_previous_daily_plan_version",
    "is_valid_daily_plan_status",
    "list_all_daily_plan_versions",
    "list_daily_plan_history_for_date_range",
    "list_daily_plan_versions_by_date",
    "list_evidence_for_plan",
    "list_watchlist_entries_for_plan",
    "open_daily_planning_session",
    "publish_daily_plan",
    "reconstruct_daily_planning_timeline",
    "resolve_daily_plan_status",
    "supersede_daily_plan",
]
