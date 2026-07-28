"""The renderer-neutral document IR (`docs/72` §16, ADR-0056) -- the
single structure every non-Python renderer is produced from.

**This is the mechanism that makes renderer equivalence a structural
property rather than a coding convention.** Milestone 54's own
instruction requires that "all renderers must produce equivalent
information with deterministic ordering". Three independently written
renderers walking a `DailyBriefing` would satisfy that only by
discipline, and would drift the first time a field was added to one and
forgotten in the others. Instead, `build_briefing_document` flattens the
briefing exactly once into an ordered tree of labelled scalars, labelled
lists, and labelled items; Markdown, plain text, and JSON each walk
*that*, and none of them may consult the `DailyBriefing` directly. A
field added to the IR therefore appears in all three renderers at once,
and a field omitted from the IR appears in none -- the two failure modes
the requirement exists to prevent.

Ordering is fixed by construction: every collection here is a tuple
built in a literal, hand-written order (`BRIEFING_SECTION_KEYS` for
sections, the planning layer's own `priority_rank`/chronological
ordering for items), never a `dict`/`set` iteration.

Every value is normalised to a single line (`_format_value`) so that the
text-shaped renderers stay unambiguously parseable -- the property the
renderer-equivalence tests rely on to read all three back into the same
triples.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from aurum_core.operator.daily_briefing.model import (
    BRIEFING_SECTION_KEYS,
    BRIEFING_SECTION_TITLES,
    BriefingMacroEvent,
    BriefingWatchlistEntry,
    DailyBriefing,
)

EMPTY_VALUE = "-"
"""Rendered in place of `None`, an empty string, or a value that
normalises to nothing. One shared placeholder across every renderer, so
"absent" reads identically everywhere."""

EMPTY_LIST_VALUE = "(none)"
"""Rendered by the two text-shaped renderers in place of an empty list.
JSON emits a genuine empty array instead -- the one place the three
renderers differ in *encoding*, never in *information*, and the
equivalence tests normalise both back to the same empty tuple."""

TRUE_VALUE = "yes"
FALSE_VALUE = "no"

DOCUMENT_TITLE_PREFIX = "Daily Briefing"


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingField:
    """One labelled scalar. `value` is always an already-formatted,
    single-line string."""

    label: str
    value: str


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingList:
    """One labelled sequence of already-formatted, single-line strings.
    An empty `values` is legal and renders as `EMPTY_VALUE`."""

    label: str
    values: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingItem:
    """One repeating sub-block -- a watchlist entry, a scenario, a macro
    event, a priority change, or a source artefact."""

    key: str
    title: str
    fields: tuple[BriefingField, ...] = ()
    lists: tuple[BriefingList, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingDocumentSection:
    key: str
    title: str
    fields: tuple[BriefingField, ...] = ()
    lists: tuple[BriefingList, ...] = ()
    items: tuple[BriefingItem, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingDocument:
    title: str
    audit_fields: tuple[BriefingField, ...]
    audit_items: tuple[BriefingItem, ...]
    sections: tuple[BriefingDocumentSection, ...]


def _format_value(value: object) -> str:
    """Single-line, deterministic formatting for every scalar type this
    model carries. `Decimal` is rendered via `str` (never `float`,
    docs/02 P-03); `datetime`/`date` via `isoformat`; `bool` before
    `int`, since `bool` is an `int` subclass."""
    if value is None:
        return EMPTY_VALUE
    if isinstance(value, bool):
        return TRUE_VALUE if value else FALSE_VALUE
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = " ".join(str(value).split())
    return text if text else EMPTY_VALUE


def _field(label: str, value: object) -> BriefingField:
    return BriefingField(label=label, value=_format_value(value))


def _list(label: str, values: tuple[str, ...]) -> BriefingList:
    return BriefingList(label=label, values=tuple(_format_value(v) for v in values))


def _entry_item(entry: BriefingWatchlistEntry) -> BriefingItem:
    return BriefingItem(
        key=entry.opportunity_id,
        title=f"#{entry.priority_rank} {entry.opportunity_id}",
        fields=(
            _field("Asset", entry.asset),
            _field("Direction", entry.direction),
            _field("Priority rank", entry.priority_rank),
            _field("Priority level", entry.priority_level),
            _field("Readiness", entry.readiness_level),
            _field("Risk status", entry.risk_status),
            _field("Time sensitivity", entry.time_sensitivity),
            _field("Edge", entry.edge_id),
            _field("Trigger zone", entry.trigger_zone),
            _field("Research confidence", entry.research_confidence),
            _field("Validation confidence", entry.validation_confidence),
            _field("Activation conditions", entry.activation_conditions),
            _field("Invalidation conditions", entry.invalidation_conditions),
        ),
    )


def _macro_item(event: BriefingMacroEvent) -> BriefingItem:
    return BriefingItem(
        key=event.macro_event_id,
        title=f"{event.scheduled_at.isoformat()} {event.description}",
        fields=(
            _field("Event id", event.macro_event_id),
            _field("Event type", event.event_type),
            _field("Scheduled at", event.scheduled_at),
            _field("Importance", event.importance),
            _field("Expected impact", event.expected_impact),
            _field("Historical context", event.historical_context),
            _field("Supporting evidence", event.supporting_evidence),
        ),
        lists=(_list("Relevant assets", event.relevant_assets),),
    )


def _executive_summary_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    summary = briefing.executive_summary
    return BriefingDocumentSection(
        key="executive_summary",
        title=BRIEFING_SECTION_TITLES["executive_summary"],
        fields=(
            _field("Headline", summary.headline),
            _field("Market outlook", summary.market_outlook),
            _field("Overall readiness", summary.overall_readiness),
            _field("Today's focus", summary.todays_focus),
            _field("Expected volatility", summary.expected_volatility),
            _field("Portfolio readiness", summary.portfolio_readiness),
            _field("Research confidence", summary.research_confidence),
            _field("Validation confidence", summary.validation_confidence),
        ),
        lists=(
            _list(
                "Highest-priority opportunities",
                summary.highest_priority_opportunities,
            ),
            _list("Primary risks", summary.primary_risks),
        ),
    )


def _market_overview_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    overview = briefing.market_overview
    return BriefingDocumentSection(
        key="market_overview",
        title=BRIEFING_SECTION_TITLES["market_overview"],
        fields=(
            _field("Market outlook", overview.market_outlook),
            _field("Expected volatility", overview.expected_volatility),
            _field("Market readiness", overview.market_readiness_level),
            _field("Latest regime context", overview.latest_regime_context),
            _field(
                "Market data freshness (minutes)",
                overview.market_data_freshness_minutes,
            ),
            _field(
                "High-importance macro events",
                overview.high_importance_macro_event_count,
            ),
        ),
        items=tuple(
            BriefingItem(
                key=scenario.scenario_type,
                title=scenario.scenario_type,
                fields=(
                    _field("Likelihood", scenario.likelihood),
                    _field("Description", scenario.description),
                    _field("Supporting evidence", scenario.supporting_evidence),
                    _field("Invalidation criteria", scenario.invalidation_criteria),
                    _field(
                        "Expected operator response",
                        scenario.expected_operator_response,
                    ),
                ),
            )
            for scenario in overview.scenarios
        ),
    )


def _priority_opportunities_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    priority = briefing.priority_opportunities
    return BriefingDocumentSection(
        key="priority_opportunities",
        title=BRIEFING_SECTION_TITLES["priority_opportunities"],
        fields=(_field("Count", priority.count),),
        items=tuple(_entry_item(entry) for entry in priority.entries),
    )


def _watchlist_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    watchlist = briefing.watchlist
    return BriefingDocumentSection(
        key="watchlist",
        title=BRIEFING_SECTION_TITLES["watchlist"],
        fields=(
            _field("Total", watchlist.total_count),
            _field("Critical", watchlist.critical_count),
            _field("High", watchlist.high_count),
            _field("Medium", watchlist.medium_count),
            _field("Low", watchlist.low_count),
            _field("Watch", watchlist.watch_count),
        ),
        items=tuple(_entry_item(entry) for entry in watchlist.entries),
    )


def _macro_agenda_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    agenda = briefing.macro_agenda
    return BriefingDocumentSection(
        key="macro_agenda",
        title=BRIEFING_SECTION_TITLES["macro_agenda"],
        fields=(
            _field("Total events", agenda.total_count),
            _field("High importance", agenda.high_importance_count),
            _field("Volatility windows", agenda.volatility_window_count),
            _field("Market holidays", agenda.market_holiday_count),
        ),
        items=tuple(_macro_item(event) for event in agenda.events),
    )


def _risk_outlook_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    outlook = briefing.risk_outlook
    return BriefingDocumentSection(
        key="risk_outlook",
        title=BRIEFING_SECTION_TITLES["risk_outlook"],
        fields=(
            _field("Review exists", outlook.review_exists),
            _field("Outcome", outlook.outcome),
            _field("Overall governance score", outlook.overall_governance_score),
            _field("Violations", outlook.violation_count),
            _field("Critical violations", outlook.critical_violation_count),
            _field("Volatility expectations", outlook.volatility_expectations),
        ),
        lists=(
            _list(
                "Asset concentration violations",
                outlook.asset_concentration_violations,
            ),
            _list(
                "Sector concentration violations",
                outlook.sector_concentration_violations,
            ),
            _list("Correlation violations", outlook.correlation_violations),
            _list("Outstanding constraints", outlook.outstanding_constraints),
        ),
    )


def _portfolio_summary_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    summary = briefing.portfolio_summary
    return BriefingDocumentSection(
        key="portfolio_summary",
        title=BRIEFING_SECTION_TITLES["portfolio_summary"],
        fields=(
            _field("Allocation set exists", summary.allocation_set_exists),
            _field("Allocation set status", summary.allocation_set_status),
            _field("Opportunities considered", summary.total_opportunities_considered),
            _field("Opportunities allocated", summary.total_opportunities_allocated),
            _field("Cash reserve weight", summary.cash_reserve_weight),
            _field("Allocations", summary.allocation_count),
        ),
    )


def _operator_checklist_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    checklist = briefing.operator_checklist
    return BriefingDocumentSection(
        key="operator_checklist",
        title=BRIEFING_SECTION_TITLES["operator_checklist"],
        lists=(
            _list("Markets to monitor", checklist.markets_to_monitor),
            _list("Key price levels", checklist.key_price_levels),
            _list("Expected trigger zones", checklist.expected_trigger_zones),
            _list("Upcoming macro events", checklist.upcoming_macro_events),
            _list("Portfolio constraints", checklist.portfolio_constraints),
            _list("Risk reminders", checklist.risk_reminders),
            _list(
                "Evidence requiring confirmation",
                checklist.evidence_requiring_confirmation,
            ),
        ),
    )


def _explanation_summary_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    explanation = briefing.explanation_summary
    return BriefingDocumentSection(
        key="explanation_summary",
        title=BRIEFING_SECTION_TITLES["explanation_summary"],
        fields=(
            _field("Why", explanation.why),
            _field("Why not", explanation.why_not),
            _field(
                "What changed from yesterday", explanation.what_changed_from_yesterday
            ),
            _field("What evidence changed", explanation.what_evidence_changed),
            _field("What to monitor first", explanation.what_to_monitor_first),
            _field("What would invalidate", explanation.what_would_invalidate),
            _field("Evidence count", explanation.evidence_count),
        ),
        lists=(_list("Evidence", explanation.evidence_ids),),
    )


def _changes_section(briefing: DailyBriefing) -> BriefingDocumentSection:
    changes = briefing.changes
    return BriefingDocumentSection(
        key="changes",
        title=BRIEFING_SECTION_TITLES["changes"],
        fields=(
            _field("Previous plan version", changes.previous_daily_plan_version_id),
            _field("Narrative", changes.narrative),
            _field("Research confidence changed", changes.research_confidence_changed),
            _field(
                "Validation confidence changed", changes.validation_confidence_changed
            ),
            _field("Readiness changed", changes.readiness_changed),
            _field("Portfolio readiness changed", changes.portfolio_readiness_changed),
            _field("Macro outlook changed", changes.macro_outlook_changed),
        ),
        lists=(
            _list("Added opportunities", changes.added_opportunities),
            _list("Removed opportunities", changes.removed_opportunities),
        ),
        items=tuple(
            BriefingItem(
                key=change.opportunity_id,
                title=change.opportunity_id,
                fields=(
                    _field("Previous level", change.previous_priority_level),
                    _field("Previous rank", change.previous_priority_rank),
                    _field("New level", change.new_priority_level),
                    _field("New rank", change.new_priority_rank),
                ),
            )
            for change in changes.priority_changes
        ),
    )


_SECTION_BUILDERS = {
    "executive_summary": _executive_summary_section,
    "market_overview": _market_overview_section,
    "priority_opportunities": _priority_opportunities_section,
    "watchlist": _watchlist_section,
    "macro_agenda": _macro_agenda_section,
    "risk_outlook": _risk_outlook_section,
    "portfolio_summary": _portfolio_summary_section,
    "operator_checklist": _operator_checklist_section,
    "explanation_summary": _explanation_summary_section,
    "changes": _changes_section,
}


def _audit_fields(briefing: DailyBriefing) -> tuple[BriefingField, ...]:
    """`docs/72` §5. Every audit field Milestone 54 names, plus the plan
    identity fields an operator needs to tie the briefing back to its
    source plan."""
    audit = briefing.audit
    return (
        _field("Briefing id", audit.briefing_id),
        _field("Daily plan version id", audit.daily_plan_version_id),
        _field("Operator snapshot id", audit.operator_snapshot_id),
        _field("Generated at", audit.generated_at),
        _field("Renderer version", audit.renderer_version),
        _field("Parameters version", audit.parameters_version),
        _field("Plan date", briefing.plan_date),
        _field("Plan status", briefing.plan_status),
        _field("Plan version", briefing.plan_version),
        _field("Source artefacts", len(audit.source_artefacts)),
    )


def build_briefing_document(briefing: DailyBriefing) -> BriefingDocument:
    """`docs/72` §16. Sections are emitted in `BRIEFING_SECTION_KEYS`
    order, always all ten, even when a section is entirely empty -- an
    operator reading two briefings side by side must find the same
    headings in the same places."""
    return BriefingDocument(
        title=f"{DOCUMENT_TITLE_PREFIX} -- {briefing.plan_date.isoformat()}",
        audit_fields=_audit_fields(briefing),
        audit_items=tuple(
            BriefingItem(
                key=artefact.identifier,
                title=f"{artefact.kind}: {artefact.identifier}",
                fields=(
                    _field("Kind", artefact.kind),
                    _field("Identifier", artefact.identifier),
                    _field("Description", artefact.description),
                ),
            )
            for artefact in briefing.audit.source_artefacts
        ),
        sections=tuple(
            _SECTION_BUILDERS[key](briefing) for key in BRIEFING_SECTION_KEYS
        ),
    )
