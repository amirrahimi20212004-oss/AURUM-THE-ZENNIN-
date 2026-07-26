"""Condensed operator roll-ups (`docs/70` §4, ADR-0054). `OperatorSummary`
is the single-line headline; `OperatorDigest` is the full periodic
briefing bundling the summary, the daily plan, and every alert. Both are
pure recombinations of already-computed facts -- no new I/O, no new
scoring.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.operator.operator_intelligence.alerts import (
    OperatorAlert,
    detect_operator_alerts,
)
from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.operator.operator_intelligence.plan import DailyOperatorPlan
from aurum_core.operator.operator_intelligence.readiness import OperatorReadinessLevel


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorSummary:
    as_of: datetime
    readiness_level: OperatorReadinessLevel
    published_opportunity_count: int
    critical_alert_count: int
    warning_alert_count: int
    headline: str


def build_operator_summary(
    facts: OperatorFacts, *, plan: DailyOperatorPlan, alerts: tuple[OperatorAlert, ...]
) -> OperatorSummary:
    critical_count = sum(1 for a in alerts if a.severity == "critical")
    warning_count = sum(1 for a in alerts if a.severity == "warning")
    headline = (
        f"{plan.readiness.level}: {len(plan.published_opportunities)} published "
        f"opportunity(ies), {critical_count} critical alert(s), "
        f"{warning_count} warning(s)."
    )
    return OperatorSummary(
        as_of=facts.as_of,
        readiness_level=plan.readiness.level,
        published_opportunity_count=len(plan.published_opportunities),
        critical_alert_count=critical_count,
        warning_alert_count=warning_count,
        headline=headline,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorDigest:
    as_of: datetime
    summary: OperatorSummary
    plan: DailyOperatorPlan
    alerts: tuple[OperatorAlert, ...]


def build_operator_digest(
    facts: OperatorFacts, *, plan: DailyOperatorPlan
) -> OperatorDigest:
    """`docs/70` §4. The full periodic briefing -- everything an
    operator needs for one point in time, in one object."""
    alerts = detect_operator_alerts(facts, plan.readiness)
    summary = build_operator_summary(facts, plan=plan, alerts=alerts)
    return OperatorDigest(as_of=facts.as_of, summary=summary, plan=plan, alerts=alerts)
