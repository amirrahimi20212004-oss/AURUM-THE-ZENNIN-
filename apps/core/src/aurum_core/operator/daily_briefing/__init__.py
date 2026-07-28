"""Daily Briefing Engine (Milestone 54, ADR-0056, `docs/72`).

A **pure presentation layer** over the Daily Planning Engine. It
transforms one already-complete planning artefact into operator-facing
outputs in four targets -- Python domain model, Markdown, plain text,
JSON -- and does nothing else. No research, no ranking, no scoring, no
feature generation, no portfolio mutation, no market calculation, no
business logic, no persistence, no schema, no migration, no role.

See `README.md` for the module's own status/naming notes, `docs/72` for
the full specification, and ADR-0056 for why planning and briefing are
separate contexts at all.
"""

from aurum_core.operator.daily_briefing.audit import (
    BRIEFING_PARAMETERS_VERSION,
    KNOWN_SOURCE_ARTEFACT_KINDS,
    BriefingAudit,
    SourceArtefact,
    build_briefing_audit,
    derive_briefing_id,
    derive_operator_snapshot_id,
)
from aurum_core.operator.daily_briefing.briefing import (
    BriefingInputs,
    build_daily_briefing,
)
from aurum_core.operator.daily_briefing.document import (
    EMPTY_LIST_VALUE,
    EMPTY_VALUE,
    FALSE_VALUE,
    TRUE_VALUE,
    BriefingDocument,
    BriefingDocumentSection,
    BriefingField,
    BriefingItem,
    BriefingList,
    build_briefing_document,
)
from aurum_core.operator.daily_briefing.generation import (
    gather_briefing_inputs,
    generate_current_daily_briefing,
    generate_daily_briefing,
    render_daily_briefing,
)
from aurum_core.operator.daily_briefing.model import (
    BRIEFING_SECTION_KEYS,
    BRIEFING_SECTION_TITLES,
    BriefingChangeSummary,
    BriefingExecutiveSummary,
    BriefingExplanationSummary,
    BriefingMacroAgenda,
    BriefingMacroEvent,
    BriefingMarketOverview,
    BriefingOperatorChecklist,
    BriefingPortfolioSummary,
    BriefingPriorityChange,
    BriefingPriorityOpportunities,
    BriefingRiskOutlook,
    BriefingScenario,
    BriefingWatchlist,
    BriefingWatchlistEntry,
    DailyBriefing,
)
from aurum_core.operator.daily_briefing.render_json import (
    render_document_json,
    render_document_json_object,
    render_json,
    render_json_object,
)
from aurum_core.operator.daily_briefing.render_markdown import (
    render_document_markdown,
    render_markdown,
)
from aurum_core.operator.daily_briefing.render_text import (
    render_document_text,
    render_text,
)
from aurum_core.operator.daily_briefing.renderers import (
    BRIEFING_RENDER_TARGETS,
    KNOWN_BRIEFING_FORMATS,
    RENDERER_VERSION,
    UnknownBriefingFormatError,
    render,
    render_all,
)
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

__all__ = [
    "BRIEFING_PARAMETERS_VERSION",
    "BRIEFING_RENDER_TARGETS",
    "BRIEFING_SECTION_KEYS",
    "BRIEFING_SECTION_TITLES",
    "EMPTY_LIST_VALUE",
    "EMPTY_VALUE",
    "FALSE_VALUE",
    "KNOWN_BRIEFING_FORMATS",
    "KNOWN_SOURCE_ARTEFACT_KINDS",
    "RENDERER_VERSION",
    "TRUE_VALUE",
    "BriefingAudit",
    "BriefingChangeSummary",
    "BriefingDocument",
    "BriefingDocumentSection",
    "BriefingExecutiveSummary",
    "BriefingExplanationSummary",
    "BriefingField",
    "BriefingInputs",
    "BriefingItem",
    "BriefingList",
    "BriefingMacroAgenda",
    "BriefingMacroEvent",
    "BriefingMarketOverview",
    "BriefingOperatorChecklist",
    "BriefingPortfolioSummary",
    "BriefingPriorityChange",
    "BriefingPriorityOpportunities",
    "BriefingRiskOutlook",
    "BriefingScenario",
    "BriefingWatchlist",
    "BriefingWatchlistEntry",
    "DailyBriefing",
    "SourceArtefact",
    "UnknownBriefingFormatError",
    "build_briefing_audit",
    "build_briefing_change_summary",
    "build_briefing_document",
    "build_briefing_executive_summary",
    "build_briefing_explanation_summary",
    "build_briefing_macro_agenda",
    "build_briefing_market_overview",
    "build_briefing_operator_checklist",
    "build_briefing_portfolio_summary",
    "build_briefing_priority_opportunities",
    "build_briefing_risk_outlook",
    "build_briefing_watchlist",
    "build_daily_briefing",
    "derive_briefing_id",
    "derive_operator_snapshot_id",
    "gather_briefing_inputs",
    "generate_current_daily_briefing",
    "generate_daily_briefing",
    "render",
    "render_all",
    "render_daily_briefing",
    "render_document_json",
    "render_document_json_object",
    "render_document_markdown",
    "render_document_text",
    "render_json",
    "render_json_object",
    "render_markdown",
    "render_text",
]
