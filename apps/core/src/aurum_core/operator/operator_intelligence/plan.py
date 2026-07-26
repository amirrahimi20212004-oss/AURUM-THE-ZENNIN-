"""Daily plan generation (`docs/70` §7, ADR-0054). `DailyOperatorPlan`
bundles only already-approved outputs -- published opportunities, their
priority ranking, readiness assessments, known constraints, and
outstanding warnings. No market prediction anywhere: every field is
read straight from `OperatorFacts`/`OperatorReadinessAssessment`/
`OperatorAlert`, computed once by the caller and passed in here, never
recomputed.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.operator.operator_intelligence.alerts import (
    OperatorAlert,
    detect_operator_alerts,
)
from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.operator.operator_intelligence.opportunities import (
    OpportunityOverview,
    PublishedOpportunityView,
    build_opportunity_overview,
)
from aurum_core.operator.operator_intelligence.readiness import (
    OperatorReadinessAssessment,
    compute_operator_readiness,
)
from aurum_core.portfolio.capital_allocation import AllocationConstraint


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyOperatorPlan:
    as_of: datetime
    published_opportunities: tuple[PublishedOpportunityView, ...]
    opportunity_overview: OpportunityOverview
    readiness: OperatorReadinessAssessment
    known_constraints: tuple[AllocationConstraint, ...]
    outstanding_warnings: tuple[OperatorAlert, ...]


def build_daily_operator_plan(facts: OperatorFacts) -> DailyOperatorPlan:
    """`docs/70` §7. Computes readiness and alerts internally from
    `facts` (a single source of truth for one point in time) -- callers
    that already have a readiness assessment should read
    `plan.readiness` rather than recomputing one, since this function's
    own result is the canonical one for `facts.as_of`."""
    overview = build_opportunity_overview(facts)
    readiness = compute_operator_readiness(facts, as_of=facts.as_of)
    alerts = detect_operator_alerts(facts, readiness)
    warnings = tuple(a for a in alerts if a.severity in ("warning", "critical"))

    return DailyOperatorPlan(
        as_of=facts.as_of,
        published_opportunities=overview.published_opportunities,
        opportunity_overview=overview,
        readiness=readiness,
        known_constraints=facts.allocation_constraints,
        outstanding_warnings=warnings,
    )
