"""`build_daily_briefing` -- the pure assembly entry point (`docs/72`
§4, ADR-0056).

**This function touches no database.** Every input is an
already-complete planning artefact the caller hands in, which is what
makes the whole briefing layer testable without a single DB round-trip
(the reason the overwhelming majority of this milestone's tests are pure
-- ADR-0056 Consequences). `generation.py` is the thin DB-touching
wrapper that reads those artefacts and calls straight through to here;
it adds no logic of its own.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.operator.daily_briefing.audit import (
    BRIEFING_PARAMETERS_VERSION,
    SourceArtefact,
    build_briefing_audit,
    derive_operator_snapshot_id,
)
from aurum_core.operator.daily_briefing.model import DailyBriefing
from aurum_core.operator.daily_briefing.sections import (
    build_briefing_change_summary,
    build_briefing_executive_summary,
    build_briefing_explanation_summary,
    build_briefing_macro_agenda,
    build_briefing_market_overview,
    build_briefing_operator_checklist,
    build_briefing_portfolio_summary,
    build_briefing_priority_opportunities,
    build_briefing_risk_outlook,
    build_briefing_watchlist,
)
from aurum_core.operator.daily_planning.comparison import DailyPlanComparison
from aurum_core.operator.daily_planning.explanation import DailyPlanningExplanation
from aurum_core.operator.daily_planning.snapshot import DailyPlan
from aurum_core.operator.operator_intelligence.snapshot import OperatorSnapshot

_NO_PREVIOUS_PLAN_REFERENCE = "none"


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingInputs:
    """The complete set of already-decided artefacts one briefing is
    built from -- bundled so `generate_daily_briefing` and every pure
    test construct the identical shape."""

    plan: DailyPlan
    comparison: DailyPlanComparison
    explanation: DailyPlanningExplanation
    operator_snapshot: OperatorSnapshot | None = None


def _source_artefacts(
    inputs: BriefingInputs, *, operator_snapshot_id: str
) -> tuple[SourceArtefact, ...]:
    """`docs/72` §5. Every upstream artefact this briefing read, in a
    fixed order: the plan version, the snapshot, the comparison, the
    explanation, then one entry per watchlist row and one per evidence
    reference (both in the order the planning layer already returned
    them -- never re-sorted here)."""
    plan = inputs.plan
    artefacts: list[SourceArtefact] = [
        SourceArtefact(
            kind="daily_plan_version",
            identifier=plan.daily_plan_version.daily_plan_version_id,
            description=(
                f"Daily plan version {plan.daily_plan_version.version} "
                f"({plan.daily_plan_version.status}) for "
                f"{plan.daily_plan_version.plan_date.isoformat()}"
            ),
        ),
        SourceArtefact(
            kind="operator_snapshot",
            identifier=operator_snapshot_id,
            description=(
                "Operator snapshot the plan was assembled against "
                "(derived reference -- the snapshot is schema-less, "
                "ADR-0054)"
            ),
        ),
        SourceArtefact(
            kind="daily_plan_comparison",
            identifier=(
                inputs.comparison.previous_daily_plan_version_id
                or _NO_PREVIOUS_PLAN_REFERENCE
            ),
            description="Previous daily plan version this briefing was diffed against",
        ),
        SourceArtefact(
            kind="daily_plan_explanation",
            identifier=inputs.explanation.target_id,
            description=(
                f"Plan-level explanation ({inputs.explanation.target_type}) "
                f"reproduced in the explanation summary"
            ),
        ),
    ]
    artefacts.extend(
        SourceArtefact(
            kind="watchlist_entry",
            identifier=entry.watchlist_entry_id,
            description=(
                f"Watchlist entry for {entry.opportunity_id} "
                f"(rank #{entry.priority_rank}, {entry.priority_level})"
            ),
        )
        for entry in plan.watchlist.entries
    )
    artefacts.extend(
        SourceArtefact(
            kind="daily_planning_evidence",
            identifier=evidence_id,
            description="Evidence reference recorded against this plan version",
        )
        for evidence_id in inputs.explanation.evidence_ids
    )
    return tuple(artefacts)


def build_daily_briefing(
    inputs: BriefingInputs,
    *,
    generated_at: datetime,
    renderer_version: str,
    briefing_id: str | None = None,
    parameters_version: str = BRIEFING_PARAMETERS_VERSION,
) -> DailyBriefing:
    """`docs/72` §4. Raises `ValueError` for a naive `generated_at`,
    mirroring `gather_daily_planning_facts`'s own `require_utc`
    contract one layer down.

    The snapshot reference is taken from `inputs.operator_snapshot.as_of`
    when a snapshot was supplied, and from `generated_at` otherwise --
    identical by construction in `generate_daily_briefing`, which passes
    the same instant to `build_daily_plan` and to here."""
    require_utc(generated_at, field_name="generated_at")

    snapshot_as_of = (
        inputs.operator_snapshot.as_of
        if inputs.operator_snapshot is not None
        else generated_at
    )
    operator_snapshot_id = derive_operator_snapshot_id(snapshot_as_of)

    audit = build_briefing_audit(
        daily_plan_version_id=inputs.plan.daily_plan_version.daily_plan_version_id,
        operator_snapshot_id=operator_snapshot_id,
        generated_at=generated_at,
        renderer_version=renderer_version,
        source_artefacts=_source_artefacts(
            inputs, operator_snapshot_id=operator_snapshot_id
        ),
        briefing_id=briefing_id,
        parameters_version=parameters_version,
    )

    plan = inputs.plan
    return DailyBriefing(
        audit=audit,
        plan_date=plan.daily_plan_version.plan_date,
        plan_status=plan.daily_plan_version.status,
        plan_version=plan.daily_plan_version.version,
        executive_summary=build_briefing_executive_summary(plan),
        market_overview=build_briefing_market_overview(
            plan, operator_snapshot=inputs.operator_snapshot
        ),
        priority_opportunities=build_briefing_priority_opportunities(plan),
        watchlist=build_briefing_watchlist(plan),
        macro_agenda=build_briefing_macro_agenda(plan),
        risk_outlook=build_briefing_risk_outlook(plan),
        portfolio_summary=build_briefing_portfolio_summary(plan),
        operator_checklist=build_briefing_operator_checklist(plan),
        explanation_summary=build_briefing_explanation_summary(inputs.explanation),
        changes=build_briefing_change_summary(inputs.comparison),
    )
