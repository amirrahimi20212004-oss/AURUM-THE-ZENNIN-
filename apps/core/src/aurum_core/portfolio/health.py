"""Portfolio health scoring (`docs/42` §4, PIE-10) -- a composite score
mirroring `edge.reports`'s Robustness/Edge-Stability pattern one layer
up: concentration, per-strategy performance adequacy, and correlation
all contribute a `[0, 1]` component (higher is healthier), averaged
across whichever components are actually computable. A component that
cannot be computed (no strategy meets `PF-05`'s minimum observation
count; fewer than two strategies for correlation) is **excluded from
the average, never zero-filled** (P-11/P-14: never fabricate a
component from insufficient evidence).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.portfolio._events import record_event
from aurum_core.portfolio.correlation import compute_strategy_correlation
from aurum_core.portfolio.performance import aggregate_strategy_performance

HEALTH_REPORT_EVENT_KIND = "HEALTH_REPORT"
_MIN_STRATEGIES_FOR_CORRELATION = 2


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioHealthReport:
    computed_at: datetime
    concentration_component: Decimal
    performance_component: Decimal | None
    correlation_component: Decimal | None
    composite_score: Decimal
    """Always computable -- `concentration_component` alone is always a
    contributing component, even when performance/correlation are not."""
    contributing_strategy_count: int


def compute_portfolio_health(
    strategy_ids: tuple[str, ...],
    *,
    weights_by_strategy: dict[str, Decimal],
    as_of: datetime,
    correlation_lookback_days: int,
    min_observations_for_correlation: int,
    health_score_min_observations: int,
) -> PortfolioHealthReport:
    """`docs/42` §4. `weights_by_strategy` is the output of
    `portfolio.budgeting` -- concentration is derived from it directly
    (`1 - HHI`, clamped to `[0, 1]`) rather than recomputed a second way."""
    hhi = sum((w * w for w in weights_by_strategy.values()), Decimal(0))
    concentration_component = max(Decimal(0), Decimal(1) - hhi)

    adequacy_scores: list[Decimal] = []
    for strategy_id in strategy_ids:
        performance = aggregate_strategy_performance(strategy_id)
        if performance.observation_count < health_score_min_observations:
            continue
        score = performance.metrics.sample_adequacy_score
        if score is not None:
            adequacy_scores.append(score)
    performance_component = (
        sum(adequacy_scores, Decimal(0)) / Decimal(len(adequacy_scores))
        if adequacy_scores
        else None
    )

    correlation_component: Decimal | None = None
    if len(strategy_ids) >= _MIN_STRATEGIES_FOR_CORRELATION:
        correlations = compute_strategy_correlation(
            strategy_ids,
            as_of=as_of,
            lookback_days=correlation_lookback_days,
            min_observations=min_observations_for_correlation,
        )
        known = [abs(v) for v in correlations.values() if v is not None]
        if known:
            average_abs_correlation = sum(known, Decimal(0)) / Decimal(len(known))
            correlation_component = max(
                Decimal(0), Decimal(1) - average_abs_correlation
            )

    components = [concentration_component]
    if performance_component is not None:
        components.append(performance_component)
    if correlation_component is not None:
        components.append(correlation_component)
    composite_score = sum(components, Decimal(0)) / Decimal(len(components))

    report = PortfolioHealthReport(
        computed_at=as_of,
        concentration_component=concentration_component,
        performance_component=performance_component,
        correlation_component=correlation_component,
        composite_score=composite_score,
        contributing_strategy_count=len(adequacy_scores),
    )
    record_event(
        subject_id="PORTFOLIO",
        kind=HEALTH_REPORT_EVENT_KIND,
        payload={
            "concentration_component": str(report.concentration_component),
            "performance_component": (
                str(report.performance_component)
                if report.performance_component is not None
                else None
            ),
            "correlation_component": (
                str(report.correlation_component)
                if report.correlation_component is not None
                else None
            ),
            "composite_score": str(report.composite_score),
            "contributing_strategy_count": report.contributing_strategy_count,
        },
        recorded_at=as_of,
    )
    return report
