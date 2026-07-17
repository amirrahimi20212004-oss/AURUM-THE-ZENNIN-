"""Portfolio stress testing (`docs/42` §4, PIE-08) -- reuses
`research.robustness`'s seeded Monte-Carlo drawdown resampling and
bootstrap confidence interval directly, over the **pooled**,
chronologically-ordered R-multiple sequence across every eligible
strategy. Pooling (rather than a per-strategy stress test) is the
honest model while RSK-06 (`docs/09`) still limits the platform to one
open position at a time (B-15) -- today's realistic "portfolio trade
sequence" already is the union of whichever single strategy trades
occur, in the order they occurred. No new randomness mechanism: the
caller supplies the same `common.rng.SeededRng` this platform already
uses everywhere else seeded resampling happens.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.edge import EdgeObservation, list_edge_observations
from aurum_core.portfolio._events import record_event
from aurum_core.research import (
    ConfidenceInterval,
    bootstrap_confidence_interval,
    monte_carlo_trade_order_drawdown,
)

STRESS_TEST_REPORT_EVENT_KIND = "STRESS_TEST_REPORT"


@dataclass(frozen=True, slots=True, kw_only=True)
class StressTestReport:
    computed_at: datetime
    trade_count: int
    original_max_drawdown_r: Decimal
    worst_case_drawdown_r: Decimal
    expectancy_confidence_interval: ConfidenceInterval
    seed: int
    resample_count: int


def _pooled_r_multiples(strategy_ids: tuple[str, ...]) -> list[Decimal]:
    observations: list[EdgeObservation] = []
    for strategy_id in strategy_ids:
        observations.extend(list_edge_observations(strategy_id=strategy_id))
    resolved = [o for o in observations if o.r_multiple is not None]
    resolved.sort(key=lambda o: o.entry_time)
    return [o.r_multiple for o in resolved if o.r_multiple is not None]


def run_portfolio_stress_test(
    strategy_ids: tuple[str, ...],
    *,
    rng: SeededRng,
    resample_count: int,
    as_of: datetime,
) -> StressTestReport:
    """`docs/42` §4. Raises `ValueError` if no eligible strategy has any
    resolved trade yet -- never fabricates a stress result from zero
    evidence (P-11)."""
    r_multiples = _pooled_r_multiples(strategy_ids)
    if not r_multiples:
        raise ValueError(
            "no resolved R-multiples across the given strategy_ids -- "
            "cannot run a stress test on zero evidence"
        )

    drawdown_result = monte_carlo_trade_order_drawdown(
        r_multiples, rng=rng, trial_count=resample_count
    )
    expectancy_interval = bootstrap_confidence_interval(
        r_multiples, rng=rng, resample_count=resample_count
    )

    report = StressTestReport(
        computed_at=as_of,
        trade_count=len(r_multiples),
        original_max_drawdown_r=drawdown_result.original_max_drawdown_r,
        worst_case_drawdown_r=drawdown_result.worst_case_drawdown_r,
        expectancy_confidence_interval=expectancy_interval,
        seed=rng.seed,
        resample_count=resample_count,
    )
    record_event(
        subject_id="PORTFOLIO",
        kind=STRESS_TEST_REPORT_EVENT_KIND,
        payload={
            "trade_count": report.trade_count,
            "original_max_drawdown_r": str(report.original_max_drawdown_r),
            "worst_case_drawdown_r": str(report.worst_case_drawdown_r),
            "expectancy_point_estimate": str(expectancy_interval.point_estimate),
            "expectancy_lower": str(expectancy_interval.lower),
            "expectancy_upper": str(expectancy_interval.upper),
            "seed": report.seed,
            "resample_count": report.resample_count,
        },
        recorded_at=as_of,
    )
    return report
