"""Correlation-aware allocation (`docs/42` §4, PIE-01) -- exact
`Decimal` Pearson correlation over daily-bucketed per-strategy
R-multiple series read from `edge.list_edge_observations`. Mirrors
`discovery.feature_importance`'s own private `_pearson_correlation`
exactly, reimplemented here for a different domain (strategy return
series, not feature/outcome pairs) -- the same math, not a shared
utility this platform has factored out anywhere.

`None` is returned, never a fabricated coefficient, whenever fewer than
`PortfolioParameters.min_observations_for_correlation` (PF-04) paired
daily buckets exist -- the same "never compute a metric from
insufficient evidence" discipline (P-11/P-14) every other statistics
module in this platform already follows.
"""

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

from aurum_core.edge import EdgeObservation, list_edge_observations
from aurum_core.portfolio._events import record_event

_MIN_PEARSON_SAMPLE = 2

CORRELATION_SNAPSHOT_EVENT_KIND = "CORRELATION_SNAPSHOT"


def _daily_bucketed_returns(
    observations: tuple[EdgeObservation, ...], *, as_of: datetime, lookback_days: int
) -> dict[date, Decimal]:
    cutoff = as_of - timedelta(days=lookback_days)
    buckets: dict[date, Decimal] = defaultdict(lambda: Decimal(0))
    for observation in observations:
        if observation.r_multiple is None:
            continue
        if not (cutoff <= observation.entry_time <= as_of):
            continue
        buckets[observation.entry_time.date()] += observation.r_multiple
    return dict(buckets)


def _pearson_correlation(xs: list[Decimal], ys: list[Decimal]) -> Decimal | None:
    n = len(xs)
    if n < _MIN_PEARSON_SAMPLE:
        return None
    mean_x = sum(xs, Decimal(0)) / Decimal(n)
    mean_y = sum(ys, Decimal(0)) / Decimal(n)
    covariance = sum(
        ((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)), Decimal(0)
    )
    variance_x = sum(((x - mean_x) ** 2 for x in xs), Decimal(0))
    variance_y = sum(((y - mean_y) ** 2 for y in ys), Decimal(0))
    if variance_x == 0 or variance_y == 0:
        return None
    return covariance / (variance_x.sqrt() * variance_y.sqrt())


def compute_strategy_correlation(
    strategy_ids: tuple[str, ...],
    *,
    as_of: datetime,
    lookback_days: int,
    min_observations: int,
) -> dict[tuple[str, str], Decimal | None]:
    """`docs/42` §4. Returns every unordered strategy pair's correlation
    coefficient (or `None` if under-sampled) over the trailing
    `lookback_days` window of daily-bucketed R-multiple sums."""
    series = {
        strategy_id: _daily_bucketed_returns(
            list_edge_observations(strategy_id=strategy_id),
            as_of=as_of,
            lookback_days=lookback_days,
        )
        for strategy_id in strategy_ids
    }

    result: dict[tuple[str, str], Decimal | None] = {}
    for i, left in enumerate(strategy_ids):
        for right in strategy_ids[i + 1 :]:
            common_days = sorted(set(series[left]) & set(series[right]))
            if len(common_days) < min_observations:
                result[(left, right)] = None
                continue
            xs = [series[left][d] for d in common_days]
            ys = [series[right][d] for d in common_days]
            result[(left, right)] = _pearson_correlation(xs, ys)
    return result


def record_correlation_snapshot(
    correlations: dict[tuple[str, str], Decimal | None], *, recorded_at: datetime
) -> None:
    payload = {
        f"{left}|{right}": (str(value) if value is not None else None)
        for (left, right), value in correlations.items()
    }
    record_event(
        subject_id="PORTFOLIO",
        kind=CORRELATION_SNAPSHOT_EVENT_KIND,
        payload={"correlations": payload},
        recorded_at=recorded_at,
    )
