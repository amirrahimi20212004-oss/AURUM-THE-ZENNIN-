"""`DailyPlan` -- the full aggregate read model (`docs/71` §4, ADR-0055)
every other entry point (`session.py`/`timeline.py`) is built from.
Mirrors `operator_intelligence.snapshot.OperatorSnapshot`'s own
"everything, bundled together" shape one layer up.

`build_daily_plan` reads the **real, already-persisted** `WatchlistEntry`
rows for `daily_plan_version_id` (reproducible -- the same rank/level
every time, `models.py` Context) but recomputes the ephemeral read
models (scenarios/macro agenda/risk outlook/portfolio summary/
checklist/executive summary) fresh against `at`/`evidence` -- mirrors
`operator_intelligence.facts.gather_operator_facts`'s own "evidence
must be re-supplied for historical reconstruction, since it is never
persisted" contract (ADR-0054 Context), now extended one layer up:
`DailyPlanningEvidenceInput.macro_events` is not itself a persisted row
(only a `daily_planning_evidence` reference to one), so reconstructing
today's *macro agenda* narrative for a plan generated yesterday requires
re-supplying the same evidence the caller originally used.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.operator.daily_planning import repository
from aurum_core.operator.daily_planning.facts import (
    DailyPlanningEvidenceInput,
    gather_daily_planning_facts,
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
from aurum_core.operator.daily_planning.scenarios import (
    ScenarioAssessment,
    build_scenario_assessments,
)
from aurum_core.operator.daily_planning.summary import (
    ExecutiveSummary,
    build_executive_summary,
)
from aurum_core.operator.daily_planning.watchlist import (
    Watchlist,
    build_watchlist,
    build_watchlist_entry_drafts,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlan:
    daily_plan_version: repository.DailyPlanVersion
    watchlist: Watchlist
    scenarios: tuple[ScenarioAssessment, ...]
    macro_agenda: MacroAgenda
    risk_outlook: RiskOutlook
    portfolio_summary: PortfolioSummary
    checklist: OperatorChecklist
    executive_summary: ExecutiveSummary


def build_daily_plan(
    daily_plan_version_id: str,
    *,
    at: datetime,
    evidence: DailyPlanningEvidenceInput | None = None,
) -> DailyPlan:
    """`docs/71` §4. Raises `LookupError` (via
    `repository.assemble_daily_plan_version`) if `daily_plan_version_id`
    does not exist."""
    version = repository.assemble_daily_plan_version(daily_plan_version_id)
    entries = repository.list_watchlist_entries_for_plan(daily_plan_version_id)
    watchlist = build_watchlist(entries)

    facts = gather_daily_planning_facts(
        as_of=at, plan_date=version.plan_date, evidence=evidence
    )
    drafts = build_watchlist_entry_drafts(facts)
    scenarios = build_scenario_assessments(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    portfolio_summary = build_portfolio_summary(facts)
    executive_summary = build_executive_summary(
        facts, drafts=drafts, risk_outlook=risk_outlook
    )
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )

    return DailyPlan(
        daily_plan_version=version,
        watchlist=watchlist,
        scenarios=scenarios,
        macro_agenda=macro_agenda,
        risk_outlook=risk_outlook,
        portfolio_summary=portfolio_summary,
        checklist=checklist,
        executive_summary=executive_summary,
    )


def build_current_daily_plan(
    *, at: datetime, evidence: DailyPlanningEvidenceInput | None = None
) -> DailyPlan | None:
    """`docs/71` §4. `None` if no plan has ever been generated
    (`DailyPlanVersion` is a global singleton -- `repository.py`
    Context)."""
    current = repository.get_current_daily_plan_version()
    if current is None:
        return None
    return build_daily_plan(current.daily_plan_version_id, at=at, evidence=evidence)
