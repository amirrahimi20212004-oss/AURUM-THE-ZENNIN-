"""The current operating posture (`docs/70` §4, ADR-0054). `OperatorState`
is deliberately distinct from `OperatorReadinessAssessment` (the
readiness *verdict* alone) -- it bundles that verdict together with a
handful of operational facts (decision-publication status, active alert
counts, the current allocation set's own identity) into the single
"where do things stand right now" object `OperatorSession` wraps.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.operator.operator_intelligence.plan import DailyOperatorPlan
from aurum_core.operator.operator_intelligence.readiness import OperatorReadinessLevel
from aurum_core.operator.operator_intelligence.summary import OperatorDigest


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorState:
    as_of: datetime
    readiness_level: OperatorReadinessLevel
    has_published_decision: bool
    active_critical_alert_count: int
    active_warning_alert_count: int
    current_allocation_set_id: str | None
    current_allocation_set_version: int | None


def build_operator_state(
    facts: OperatorFacts, *, plan: DailyOperatorPlan, digest: OperatorDigest
) -> OperatorState:
    return OperatorState(
        as_of=facts.as_of,
        readiness_level=plan.readiness.level,
        has_published_decision=plan.readiness.decision_published,
        active_critical_alert_count=digest.summary.critical_alert_count,
        active_warning_alert_count=digest.summary.warning_alert_count,
        current_allocation_set_id=(
            facts.allocation_set.allocation_set_id
            if facts.allocation_set is not None
            else None
        ),
        current_allocation_set_version=(
            facts.allocation_set.version if facts.allocation_set is not None else None
        ),
    )
