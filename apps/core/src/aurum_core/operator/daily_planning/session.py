"""The top-level orchestration entry point (`docs/71` §4/§14, ADR-0055).
`open_daily_planning_session` bundles a full `DailyPlan` snapshot
together with a per-opportunity and a plan-level
`DailyPlanningExplanation`, all read from the identical, already-
persisted `daily_plan_version_id`. Mirrors
`operator_intelligence.session.open_operator_session`'s own shape one
layer down.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.operator.daily_planning.explanation import (
    DailyPlanningExplanation,
    explain_daily_plan,
    explain_watchlist_entry,
)
from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.snapshot import DailyPlan, build_daily_plan


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningSession:
    session_id: str
    operator_id: str | None
    opened_at: datetime
    daily_plan: DailyPlan
    watchlist_explanations: dict[str, DailyPlanningExplanation]
    plan_explanation: DailyPlanningExplanation


def open_daily_planning_session(
    daily_plan_version_id: str,
    *,
    at: datetime,
    operator_id: str | None = None,
    evidence: DailyPlanningEvidenceInput | None = None,
    session_id: str | None = None,
) -> DailyPlanningSession:
    """`docs/71` §4/§14. Raises `LookupError` if `daily_plan_version_id`
    does not exist (via `snapshot.build_daily_plan`)."""
    require_utc(at, field_name="at")
    daily_plan = build_daily_plan(daily_plan_version_id, at=at, evidence=evidence)
    watchlist_explanations = {
        entry.opportunity_id: explain_watchlist_entry(
            daily_plan_version_id, opportunity_id=entry.opportunity_id
        )
        for entry in daily_plan.watchlist.entries
    }
    plan_explanation = explain_daily_plan(daily_plan_version_id)
    resolved_session_id = session_id or new_id()

    return DailyPlanningSession(
        session_id=resolved_session_id,
        operator_id=operator_id,
        opened_at=at,
        daily_plan=daily_plan,
        watchlist_explanations=watchlist_explanations,
        plan_explanation=plan_explanation,
    )
