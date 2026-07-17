"""Strategy allocation (`docs/42` §4/§6) -- orchestrates the portfolio
registry (eligible strategies), performance aggregation (volatility),
closed-form capital budgeting, correlation-aware adjustment, and
concentration reporting into one recorded `AllocationResult`. Runs only
when `portfolio.triggers.fire_trigger` has fired (PIE-09) -- never on a
timer, never continuously; there is no continuous worker in this
milestone.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.challenger import get_current_champion
from aurum_core.portfolio._events import record_event
from aurum_core.portfolio.budgeting import (
    apply_correlation_adjustment,
    assign_capital_budgets,
    compute_inverse_volatility_weights,
)
from aurum_core.portfolio.concentration import (
    ConcentrationReport,
    compute_concentration,
)
from aurum_core.portfolio.correlation import (
    compute_strategy_correlation,
    record_correlation_snapshot,
)
from aurum_core.portfolio.parameters import (
    PortfolioParameters,
    research_portfolio_parameters,
)
from aurum_core.portfolio.performance import aggregate_strategy_performance
from aurum_core.portfolio.registry import list_registered_strategies
from aurum_core.portfolio.triggers import AllocationTrigger

ALLOCATION_COMPUTED_EVENT_KIND = "ALLOCATION_COMPUTED"
_MIN_STRATEGIES_FOR_CORRELATION = 2


class NoEligibleStrategiesError(Exception):
    """Raised when no active registration has a current champion --
    there is nothing to allocate capital to."""


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationResult:
    computed_at: datetime
    trigger: AllocationTrigger
    eligible_strategy_ids: tuple[str, ...]
    ineligible_strategy_ids: tuple[str, ...]
    """Active registrations with no current champion -- excluded from
    this allocation, disclosed rather than silently dropped."""
    weights: dict[str, Decimal]
    budgets: dict[str, DecimalValue]
    concentration: ConcentrationReport
    parameters_version: str


def compute_and_record_allocation(
    *,
    trigger: AllocationTrigger,
    as_of: datetime,
    computed_by: str,
    parameters: PortfolioParameters | None = None,
    strategy_ids: tuple[str, ...] | None = None,
) -> AllocationResult:
    """`docs/42` §4/§6. `trigger` must already have been fired via
    `portfolio.triggers.fire_trigger` by the caller -- this function
    does not fire one itself, keeping "why did this run" and "what did
    it compute" two separately auditable facts. `strategy_ids`, when
    given, scopes allocation to exactly that subset of active
    registrations (still subject to the same champion-eligibility
    check below) -- mirrors `portfolio.health`/`portfolio.stress`'s own
    caller-specified `strategy_ids` shape; when omitted, every active
    registration is considered, which is the real production default."""
    params = parameters or research_portfolio_parameters()
    registrations = list_registered_strategies(active_only=True)
    if strategy_ids is not None:
        registrations = tuple(r for r in registrations if r.strategy_id in strategy_ids)
    if not registrations:
        raise NoEligibleStrategiesError("no active portfolio registrations exist")

    eligible: list[str] = []
    ineligible: list[str] = []
    source_research_unit_by_strategy: dict[str, str | None] = {}
    for registration in registrations:
        source_research_unit_by_strategy[registration.strategy_id] = (
            registration.source_research_unit_id
        )
        try:
            get_current_champion(registration.strategy_id)
        except LookupError:
            ineligible.append(registration.strategy_id)
            continue
        eligible.append(registration.strategy_id)

    if not eligible:
        raise NoEligibleStrategiesError(
            "no active registration has a current champion -- nothing to allocate to"
        )

    volatility_by_strategy = {}
    for strategy_id in eligible:
        performance = aggregate_strategy_performance(
            strategy_id,
            source_research_unit_id=source_research_unit_by_strategy[strategy_id],
        )
        volatility_by_strategy[strategy_id] = performance.r_multiple_volatility

    weights = compute_inverse_volatility_weights(volatility_by_strategy)

    correlations: dict[tuple[str, str], Decimal | None] = {}
    if len(eligible) >= _MIN_STRATEGIES_FOR_CORRELATION:
        correlations = compute_strategy_correlation(
            tuple(eligible),
            as_of=as_of,
            lookback_days=params.correlation_lookback_days,
            min_observations=params.min_observations_for_correlation,
        )
        weights = apply_correlation_adjustment(weights, correlations=correlations)
        record_correlation_snapshot(correlations, recorded_at=as_of)

    budgets = assign_capital_budgets(
        weights, total_allocatable_risk_fraction=params.total_allocatable_risk_fraction
    )
    concentration = compute_concentration(
        weights.weights, ceiling=params.max_portfolio_concentration_hhi.to_decimal()
    )

    record_event(
        subject_id="PORTFOLIO",
        kind=ALLOCATION_COMPUTED_EVENT_KIND,
        payload={
            "trigger": trigger,
            "computed_by": computed_by,
            "eligible_strategy_ids": list(eligible),
            "ineligible_strategy_ids": list(ineligible),
            "weights": {k: str(v) for k, v in weights.weights.items()},
            "budgets": {k: str(v.to_decimal()) for k, v in budgets.items()},
            "herfindahl_index": str(concentration.herfindahl_index),
            "concentration_breached": concentration.breached,
            "parameters_version": params.version,
        },
        recorded_at=as_of,
    )

    return AllocationResult(
        computed_at=as_of,
        trigger=trigger,
        eligible_strategy_ids=tuple(eligible),
        ineligible_strategy_ids=tuple(ineligible),
        weights=weights.weights,
        budgets=budgets,
        concentration=concentration,
        parameters_version=params.version,
    )
