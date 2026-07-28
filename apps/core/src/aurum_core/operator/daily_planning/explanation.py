"""The Explanation Layer (`docs/71` §14, ADR-0055). Six fixed questions
-- Why is this opportunity prioritised? Why not? Why is today's plan
different from yesterday? What evidence changed? What should I monitor
first? What would invalidate today's plan? -- each answered by a
deterministic Python f-string template over already-computed facts,
never a language model, mirroring `operator_intelligence.explanation`'s
own four-question precedent one layer down (ADR-0054 Context), widened
by two questions this milestone's own instruction adds. "Why is today's
plan different from yesterday?"/"What evidence changed?" both reuse
`comparison.compare_daily_plans` directly -- never a bespoke diff,
mirroring `operator_intelligence.explanation.explain_opportunity`'s own
"what changed" reuse of `capital_allocation.list_allocation_history_for_opportunity`
precedent.
"""

from dataclasses import dataclass

from aurum_core.operator.daily_planning import repository
from aurum_core.operator.daily_planning.comparison import compare_daily_plans

KNOWN_DAILY_PLANNING_EXPLANATION_TARGET_TYPES: frozenset[str] = frozenset(
    {"opportunity", "daily_plan"}
)


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningExplanation:
    target_type: str
    target_id: str
    why: str
    why_not: str | None
    what_changed_from_yesterday: str
    what_evidence_changed: str
    what_to_monitor_first: str | None
    what_would_invalidate: str
    evidence_ids: tuple[str, ...]


def explain_watchlist_entry(
    daily_plan_version_id: str, *, opportunity_id: str
) -> DailyPlanningExplanation:
    """`docs/71` §14. Raises `LookupError` if `opportunity_id` is not
    among `daily_plan_version_id`'s own watchlist entries."""
    entries = repository.list_watchlist_entries_for_plan(daily_plan_version_id)
    entry = next((e for e in entries if e.opportunity_id == opportunity_id), None)
    if entry is None:
        raise LookupError(
            f"no watchlist entry for opportunity {opportunity_id!r} in plan "
            f"version {daily_plan_version_id!r}"
        )

    why = (
        f"Priority {entry.priority_level} (rank #{entry.priority_rank}) -- "
        f"{entry.activation_conditions}"
    )
    why_not: str | None = None
    if entry.priority_level in ("low", "watch"):
        why_not = (
            f"Priority is only {entry.priority_level!r}: "
            f"{entry.activation_conditions}"
        )

    comparison = compare_daily_plans(daily_plan_version_id)
    delta = next(
        (d for d in comparison.priority_changes if d.opportunity_id == opportunity_id),
        None,
    )
    if delta is not None:
        what_changed_from_yesterday = (
            f"Priority moved from {delta.previous_priority_level} "
            f"(rank #{delta.previous_priority_rank}) to "
            f"{delta.new_priority_level} (rank #{delta.new_priority_rank})."
        )
    elif opportunity_id in comparison.added_opportunities:
        what_changed_from_yesterday = "Newly added to today's watchlist."
    else:
        what_changed_from_yesterday = "No priority change since the previous plan."

    evidence = repository.list_evidence_for_plan(daily_plan_version_id)
    own_evidence = tuple(
        e.daily_planning_evidence_id
        for e in evidence
        if e.reference_id in (entry.opportunity_id, entry.edge_id)
        or e.claim == entry.activation_conditions
        or e.claim == entry.invalidation_conditions
    )
    what_evidence_changed = (
        f"{len(own_evidence)} evidence reference(s) recorded for this entry "
        f"in the current plan version."
    )

    return DailyPlanningExplanation(
        target_type="opportunity",
        target_id=opportunity_id,
        why=why,
        why_not=why_not,
        what_changed_from_yesterday=what_changed_from_yesterday,
        what_evidence_changed=what_evidence_changed,
        what_to_monitor_first=None,
        what_would_invalidate=entry.invalidation_conditions,
        evidence_ids=own_evidence,
    )


def explain_daily_plan(daily_plan_version_id: str) -> DailyPlanningExplanation:
    """`docs/71` §14. Plan-level explanation -- `what_to_monitor_first`
    is populated here (the top-ranked watchlist entry), unlike the
    per-opportunity explanation above."""
    version = repository.assemble_daily_plan_version(daily_plan_version_id)
    entries = repository.list_watchlist_entries_for_plan(daily_plan_version_id)
    comparison = compare_daily_plans(daily_plan_version_id)
    evidence = repository.list_evidence_for_plan(daily_plan_version_id)

    why = (
        f"Overall readiness {version.overall_readiness}: {len(entries)} "
        f"watchlist entr{'y' if len(entries) == 1 else 'ies'}, "
        f"portfolio readiness {version.portfolio_readiness}."
    )
    why_not: str | None = None
    if version.overall_readiness in ("limited", "not_ready"):
        why_not = f"Overall readiness is only {version.overall_readiness!r}."

    what_to_monitor_first = (
        f"{entries[0].opportunity_id} ({entries[0].priority_level}, "
        f"rank #{entries[0].priority_rank})"
        if entries
        else None
    )

    what_would_invalidate = (
        "This plan would be invalidated if: a critical risk violation is "
        "recorded against the current allocation set; the current "
        "allocation set's own decision is rejected or superseded; or the "
        "dominant regime context shifts materially from what this plan "
        "was generated against."
    )

    return DailyPlanningExplanation(
        target_type="daily_plan",
        target_id=daily_plan_version_id,
        why=why,
        why_not=why_not,
        what_changed_from_yesterday=comparison.narrative,
        what_evidence_changed=(
            f"{len(evidence)} evidence reference(s) recorded for this plan " f"version."
        ),
        what_to_monitor_first=what_to_monitor_first,
        what_would_invalidate=what_would_invalidate,
        evidence_ids=tuple(e.daily_planning_evidence_id for e in evidence),
    )
