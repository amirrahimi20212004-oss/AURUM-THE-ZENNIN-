"""Strategy performance aggregation (`docs/42` §4) -- reuses
`edge.generate_edge_metrics` over a strategy's own already-persisted
observations, never reimplementing expectancy/Sharpe/drawdown a third
time. Optionally blends `execution_analysis`'s cost-adjusted figures
when a caller supplies `TradeExecutionRecord`s -- never fabricates a
cost-adjusted figure when none are supplied (P-11). Also surfaces the
strategy's `discovery` promotion status when a registration links one,
purely informational (never gates anything in this module).
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.discovery import get_status
from aurum_core.edge import (
    EdgeMetrics,
    EdgeObservation,
    generate_edge_metrics,
    list_edge_observations,
)
from aurum_core.execution_analysis import (
    TradeExecutionRecord,
    compute_average_edge_retained_pct,
)

_MIN_STDEV_SAMPLE = 2


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyPerformance:
    strategy_id: str
    observation_count: int
    metrics: EdgeMetrics
    r_multiple_volatility: Decimal | None
    """Population standard deviation of resolved R-multiples -- the
    volatility figure `portfolio.budgeting`'s inverse-volatility weighting
    consumes. `None` when fewer than two resolved trades exist."""
    cost_adjusted_edge_retained_pct: Decimal | None
    """From `execution_analysis`, only when the caller supplied
    `TradeExecutionRecord`s for this strategy -- `None` otherwise."""
    research_promotion_status: str | None
    """From `discovery`, only when the registration links a
    `source_research_unit_id` that still resolves -- `None` otherwise."""


def _resolved_r_multiples(observations: list[EdgeObservation]) -> list[Decimal]:
    return [o.r_multiple for o in observations if o.r_multiple is not None]


def compute_r_multiple_volatility(
    observations: list[EdgeObservation],
) -> Decimal | None:
    """Population standard deviation of resolved R-multiples -- exact
    `Decimal` arithmetic, mirrors the same three-line variance/`.sqrt()`
    reduction `edge.metrics`/`discovery.metrics`/`research.metrics` each
    already implement locally rather than sharing a utility (no shared
    stats helper exists in this platform to reuse instead)."""
    values = _resolved_r_multiples(observations)
    if len(values) < _MIN_STDEV_SAMPLE:
        return None
    mean = sum(values, Decimal(0)) / Decimal(len(values))
    variance = sum(((v - mean) ** 2 for v in values), Decimal(0)) / Decimal(len(values))
    if variance == 0:
        return None
    return variance.sqrt()


def aggregate_strategy_performance(
    strategy_id: str,
    *,
    source_research_unit_id: str | None = None,
    execution_records: list[TradeExecutionRecord] | None = None,
) -> StrategyPerformance:
    """`docs/42` §4. Reads `strategy_id`'s own observations from `edge`
    only -- never fetches anything from `research`/`paper` itself
    (mirrors `edge`'s own "never fetches a fact itself" discipline, one
    layer up)."""
    observations = list_edge_observations(strategy_id=strategy_id)
    observation_list = list(observations)
    metrics = generate_edge_metrics(observation_list)
    volatility = compute_r_multiple_volatility(observation_list)

    cost_adjusted: Decimal | None = None
    if execution_records:
        cost_adjusted = compute_average_edge_retained_pct(execution_records)

    promotion_status: str | None = None
    if source_research_unit_id is not None:
        try:
            promotion_status = get_status(source_research_unit_id)
        except LookupError:
            promotion_status = None

    return StrategyPerformance(
        strategy_id=strategy_id,
        observation_count=len(observation_list),
        metrics=metrics,
        r_multiple_volatility=volatility,
        cost_adjusted_edge_retained_pct=cost_adjusted,
        research_promotion_status=promotion_status,
    )
