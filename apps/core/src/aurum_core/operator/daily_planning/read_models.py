"""Macro Agenda, Risk Outlook, Portfolio Summary, and Operator Checklist
(`docs/71` §10/§11/§12/§13, ADR-0055) -- four small, closely related
read-model builders, bundled in one file mirroring
`operator_intelligence.opportunities`'s own "several related read
models, one file" precedent. `RiskOutlook`/`PortfolioSummary` are
disclosed direct reuses of already-governed `risk_governance`/
`capital_allocation` facts (via `OperatorFacts`, never re-derived);
`MacroAgenda` bundles the caller-supplied `MacroEvent`s (`facts.py`
Context: no economic-calendar integration exists anywhere on this
platform); `OperatorChecklist` is a pure recombination of the watchlist
drafts and the other three read models, no new fact gathering.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.operator.daily_planning.facts import DailyPlanningFacts, MacroEvent
from aurum_core.operator.daily_planning.watchlist import WatchlistEntryDraft


@dataclass(frozen=True, slots=True, kw_only=True)
class MacroAgenda:
    events: tuple[MacroEvent, ...]
    high_importance_count: int
    volatility_window_events: tuple[MacroEvent, ...]
    market_holiday_events: tuple[MacroEvent, ...]


def build_macro_agenda(facts: DailyPlanningFacts) -> MacroAgenda:
    """`docs/71` §10. `events` is sorted by `scheduled_at` ascending --
    the natural chronological reading order for an operator's own
    agenda."""
    events = tuple(sorted(facts.evidence.macro_events, key=lambda e: e.scheduled_at))
    return MacroAgenda(
        events=events,
        high_importance_count=sum(1 for e in events if e.importance == "high"),
        volatility_window_events=tuple(
            e for e in events if e.event_type == "volatility_window"
        ),
        market_holiday_events=tuple(
            e for e in events if e.event_type == "market_holiday"
        ),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskOutlook:
    review_exists: bool
    outcome: str | None
    overall_governance_score: Decimal | None
    violation_count: int
    critical_violation_count: int
    asset_concentration_violations: tuple[str, ...]
    sector_concentration_violations: tuple[str, ...]
    correlation_violations: tuple[str, ...]
    outstanding_constraints: tuple[str, ...]
    volatility_expectations: str


_ASSET_CONCENTRATION_TYPES = frozenset({"max_asset_exposure", "max_position_size"})
_SECTOR_CONCENTRATION_TYPES = frozenset({"max_sector_exposure"})
_CORRELATION_TYPES = frozenset({"max_correlated_exposure"})


def build_risk_outlook(facts: DailyPlanningFacts) -> RiskOutlook:
    """`docs/71` §11. Every field reuses already-governed
    `risk_governance` facts directly (`facts.py` Context) -- no new risk
    computation."""
    operator_facts = facts.operator_snapshot.facts
    review = operator_facts.risk_review
    violations = operator_facts.risk_violations
    critical = sum(1 for v in violations if v.severity == "critical")
    asset_violations = tuple(
        v.constraint_type
        for v in violations
        if v.constraint_type in _ASSET_CONCENTRATION_TYPES
    )
    sector_violations = tuple(
        v.constraint_type
        for v in violations
        if v.constraint_type in _SECTOR_CONCENTRATION_TYPES
    )
    correlation_violations = tuple(
        v.constraint_type for v in violations if v.constraint_type in _CORRELATION_TYPES
    )
    outstanding = tuple(
        f"{v.constraint_type}: observed {v.observed_value} vs threshold "
        f"{v.threshold} ({v.severity}) -- {v.recommendation}"
        for v in violations
    )
    volatility_expectations = (
        "elevated -- unresolved risk violations recorded"
        if violations
        else "no risk-derived volatility signal outstanding"
    )
    return RiskOutlook(
        review_exists=review is not None,
        outcome=(
            operator_facts.risk_decision.outcome
            if operator_facts.risk_decision is not None
            else None
        ),
        overall_governance_score=(
            review.overall_governance_score if review is not None else None
        ),
        violation_count=len(violations),
        critical_violation_count=critical,
        asset_concentration_violations=asset_violations,
        sector_concentration_violations=sector_violations,
        correlation_violations=correlation_violations,
        outstanding_constraints=outstanding,
        volatility_expectations=volatility_expectations,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioSummary:
    allocation_set_exists: bool
    allocation_set_status: str | None
    total_opportunities_considered: int
    total_opportunities_allocated: int
    cash_reserve_weight: Decimal | None
    allocation_count: int


def build_portfolio_summary(facts: DailyPlanningFacts) -> PortfolioSummary:
    """`docs/71` §12. Every field reuses already-governed
    `capital_allocation` facts directly (`facts.py` Context) -- no new
    portfolio computation."""
    operator_facts = facts.operator_snapshot.facts
    allocation_set = operator_facts.allocation_set
    return PortfolioSummary(
        allocation_set_exists=allocation_set is not None,
        allocation_set_status=(
            allocation_set.status if allocation_set is not None else None
        ),
        total_opportunities_considered=(
            allocation_set.total_opportunities_considered
            if allocation_set is not None
            else 0
        ),
        total_opportunities_allocated=(
            allocation_set.total_opportunities_allocated
            if allocation_set is not None
            else 0
        ),
        cash_reserve_weight=(
            allocation_set.cash_reserve_weight if allocation_set is not None else None
        ),
        allocation_count=len(operator_facts.allocations),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorChecklist:
    markets_to_monitor: tuple[str, ...]
    key_price_levels: tuple[str, ...]
    expected_trigger_zones: tuple[str, ...]
    upcoming_macro_events: tuple[str, ...]
    portfolio_constraints: tuple[str, ...]
    risk_reminders: tuple[str, ...]
    evidence_requiring_confirmation: tuple[str, ...]


def build_operator_checklist(
    facts: DailyPlanningFacts,
    *,
    drafts: tuple[WatchlistEntryDraft, ...],
    macro_agenda: MacroAgenda,
    risk_outlook: RiskOutlook,
) -> OperatorChecklist:
    """`docs/71` §13. A pure recombination -- no new fact gathering, no
    new computation beyond simple filtering/formatting of already-built
    read models."""
    operator_facts = facts.operator_snapshot.facts
    markets = tuple(sorted({d.asset for d in drafts if d.asset != "unclassified"}))
    key_price_levels = tuple(
        f"{d.opportunity_id}: {d.trigger_zone}"
        for d in drafts
        if d.trigger_zone is not None
    )
    expected_trigger_zones = tuple(
        f"{d.opportunity_id} ({d.priority_level}): {d.trigger_zone}"
        for d in drafts
        if d.trigger_zone is not None
    )
    upcoming_macro_events = tuple(
        f"{e.scheduled_at.isoformat()} [{e.importance}] {e.description}"
        for e in macro_agenda.events
    )
    portfolio_constraints = tuple(
        f"{c.constraint_type}: observed {c.observed_value} vs limit {c.limit_value} "
        f"({'breached' if c.breached else 'within limit'})"
        for c in operator_facts.allocation_constraints
    )
    risk_reminders = risk_outlook.outstanding_constraints
    evidence_requiring_confirmation = tuple(
        f"{d.opportunity_id}: validation confidence not yet recorded"
        for d in drafts
        if d.validation_confidence is None
    )
    return OperatorChecklist(
        markets_to_monitor=markets,
        key_price_levels=key_price_levels,
        expected_trigger_zones=expected_trigger_zones,
        upcoming_macro_events=upcoming_macro_events,
        portfolio_constraints=portfolio_constraints,
        risk_reminders=risk_reminders,
        evidence_requiring_confirmation=evidence_requiring_confirmation,
    )
