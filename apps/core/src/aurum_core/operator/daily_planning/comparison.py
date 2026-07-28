"""Daily Plan Comparison (`docs/71` §15, ADR-0055). Unlike
`operator_intelligence.timeline`'s own disclosed "status is not a full
historical replay" limitation (ADR-0054 Context, since that module
persists nothing of its own), `compare_daily_plans` diffs two **real,
already-persisted** `DailyPlanVersion`/`WatchlistEntry` snapshots --
every difference reported here is genuinely exact, not a live
recomputation that could have drifted since either plan was generated.
"""

from dataclasses import dataclass

from aurum_core.operator.daily_planning import repository


@dataclass(frozen=True, slots=True, kw_only=True)
class WatchlistPriorityDelta:
    opportunity_id: str
    previous_priority_level: str
    previous_priority_rank: int
    new_priority_level: str
    new_priority_rank: int


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanComparison:
    previous_daily_plan_version_id: str | None
    new_daily_plan_version_id: str
    added_opportunities: tuple[str, ...]
    removed_opportunities: tuple[str, ...]
    priority_changes: tuple[WatchlistPriorityDelta, ...]
    research_confidence_changed: bool
    validation_confidence_changed: bool
    readiness_changed: bool
    portfolio_readiness_changed: bool
    macro_outlook_changed: bool
    narrative: str


def _narrative(
    *,
    added: tuple[str, ...],
    removed: tuple[str, ...],
    priority_changes: tuple[WatchlistPriorityDelta, ...],
    readiness_changed: bool,
    portfolio_readiness_changed: bool,
    macro_outlook_changed: bool,
) -> str:
    parts: list[str] = []
    if added:
        parts.append(f"{len(added)} opportunity(ies) added: {', '.join(added)}.")
    if removed:
        parts.append(f"{len(removed)} opportunity(ies) removed: {', '.join(removed)}.")
    if priority_changes:
        parts.append(f"{len(priority_changes)} priority change(s) recorded.")
    if readiness_changed:
        parts.append("Overall readiness changed since the previous plan.")
    if portfolio_readiness_changed:
        parts.append("Portfolio readiness changed since the previous plan.")
    if macro_outlook_changed:
        parts.append("Market outlook narrative changed since the previous plan.")
    if not parts:
        return "No differences detected relative to the previous plan."
    return " ".join(parts)


def compare_daily_plans(new_daily_plan_version_id: str) -> DailyPlanComparison:
    """`docs/71` §15. Compares `new_daily_plan_version_id` against the
    plan version immediately preceding it (by `version` number,
    `repository.get_previous_daily_plan_version`). If no prior plan
    exists, every currently-watchlisted opportunity is reported as
    added, nothing else changes."""
    new_version = repository.assemble_daily_plan_version(new_daily_plan_version_id)
    new_entries = repository.list_watchlist_entries_for_plan(new_daily_plan_version_id)
    new_ids = {e.opportunity_id for e in new_entries}

    previous_version = repository.get_previous_daily_plan_version(
        new_daily_plan_version_id
    )
    if previous_version is None:
        added = tuple(sorted(new_ids))
        return DailyPlanComparison(
            previous_daily_plan_version_id=None,
            new_daily_plan_version_id=new_daily_plan_version_id,
            added_opportunities=added,
            removed_opportunities=(),
            priority_changes=(),
            research_confidence_changed=False,
            validation_confidence_changed=False,
            readiness_changed=False,
            portfolio_readiness_changed=False,
            macro_outlook_changed=False,
            narrative=(
                "No prior plan exists to compare against; every opportunity "
                "on this plan is new."
                if added
                else "No prior plan exists to compare against; the watchlist "
                "is empty."
            ),
        )

    previous_entries = repository.list_watchlist_entries_for_plan(
        previous_version.daily_plan_version_id
    )
    previous_by_id = {e.opportunity_id: e for e in previous_entries}
    previous_ids = set(previous_by_id.keys())

    added = tuple(sorted(new_ids - previous_ids))
    removed = tuple(sorted(previous_ids - new_ids))

    priority_changes = tuple(
        WatchlistPriorityDelta(
            opportunity_id=entry.opportunity_id,
            previous_priority_level=previous_by_id[entry.opportunity_id].priority_level,
            previous_priority_rank=previous_by_id[entry.opportunity_id].priority_rank,
            new_priority_level=entry.priority_level,
            new_priority_rank=entry.priority_rank,
        )
        for entry in sorted(new_entries, key=lambda e: e.opportunity_id)
        if entry.opportunity_id in previous_by_id
        and (
            previous_by_id[entry.opportunity_id].priority_level != entry.priority_level
            or previous_by_id[entry.opportunity_id].priority_rank != entry.priority_rank
        )
    )

    research_confidence_changed = (
        new_version.research_confidence != previous_version.research_confidence
    )
    validation_confidence_changed = (
        new_version.validation_confidence != previous_version.validation_confidence
    )
    readiness_changed = (
        new_version.overall_readiness != previous_version.overall_readiness
    )
    portfolio_readiness_changed = (
        new_version.portfolio_readiness != previous_version.portfolio_readiness
    )
    macro_outlook_changed = (
        new_version.market_outlook != previous_version.market_outlook
    )

    narrative = _narrative(
        added=added,
        removed=removed,
        priority_changes=priority_changes,
        readiness_changed=readiness_changed,
        portfolio_readiness_changed=portfolio_readiness_changed,
        macro_outlook_changed=macro_outlook_changed,
    )

    return DailyPlanComparison(
        previous_daily_plan_version_id=previous_version.daily_plan_version_id,
        new_daily_plan_version_id=new_daily_plan_version_id,
        added_opportunities=added,
        removed_opportunities=removed,
        priority_changes=priority_changes,
        research_confidence_changed=research_confidence_changed,
        validation_confidence_changed=validation_confidence_changed,
        readiness_changed=readiness_changed,
        portfolio_readiness_changed=portfolio_readiness_changed,
        macro_outlook_changed=macro_outlook_changed,
        narrative=narrative,
    )
