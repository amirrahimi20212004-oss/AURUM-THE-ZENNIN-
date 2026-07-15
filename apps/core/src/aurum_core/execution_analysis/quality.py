"""Execution quality metrics (Milestone 19 "quality.py"). Every
function is a pure, deterministic reduction over an already-supplied
`TradeExecutionRecord` list — no fitting, no simulation, no randomness.

**`sample_count`/`resolved_count` are always equal in this module** —
unlike `edge`/`probability` (where a "resolved" observation excludes
breakeven/unresolved outcomes), a `TradeExecutionRecord` can only exist
for an already-completed, already-priced trade (`net_r` is mandatory) —
there is no unresolved state to exclude. Both fields are kept for
interface consistency with `edge.metrics.EdgeMetrics`/`probability.
models.ProbabilityEstimate`'s own convention, not because they can
diverge here.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.execution_analysis.execution_costs import (
    compute_execution_attribution,
    compute_total_execution_cost_r,
)
from aurum_core.execution_analysis.models import (
    ExecutionQualityStats,
    TradeExecutionRecord,
)
from aurum_core.execution_analysis.validation import (
    MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS,
    evaluate_execution_evidence_grade,
)

DEFAULT_COST_BUCKET_COUNT = 10
"""Mirrors `edge.calibration.DEFAULT_BUCKET_COUNT`'s own "fixed,
documented default, not a caller-tunable knob" rationale, applied to
the cost-distribution histogram (§ `compute_cost_distribution`)."""


def _known_values(values: list[Decimal | None]) -> list[Decimal]:
    return [v for v in values if v is not None]


def _mean(values: list[Decimal]) -> Decimal | None:
    if not values:
        return None
    return sum(values, Decimal(0)) / Decimal(len(values))


def _median(values: list[Decimal]) -> Decimal | None:
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    midpoint = n // 2
    if n % 2 == 1:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / Decimal(2)


def compute_slippage_stats(
    records: list[TradeExecutionRecord],
) -> tuple[Decimal | None, Decimal | None, Decimal | None, Decimal | None]:
    """`(average, median, worst, best)` slippage cost (R-units) —
    `worst` is the largest cost incurred (`max`), `best` the smallest
    (`min`, which may be negative if a caller ever supplies favourable
    slippage — this platform's own `docs/11` fill model never grants
    it, but this module does not assume that of every possible caller).
    All four `None` when no record supplies `slippage_cost_r`."""
    known = _known_values([r.slippage_cost_r for r in records])
    if not known:
        return None, None, None, None
    return _mean(known), _median(known), max(known), min(known)


def compute_spread_stats(
    records: list[TradeExecutionRecord],
) -> tuple[Decimal | None, Decimal | None]:
    """`(average, median)` spread cost (R-units). `None` when no record
    supplies `spread_cost_r`."""
    known = _known_values([r.spread_cost_r for r in records])
    if not known:
        return None, None
    return _mean(known), _median(known)


def compute_cost_distribution(
    records: list[TradeExecutionRecord],
    *,
    bucket_count: int = DEFAULT_COST_BUCKET_COUNT,
) -> dict[str, int]:
    """A histogram of `total_execution_cost_r` (`execution_costs.
    compute_total_execution_cost_r`) over equal-width buckets spanning
    the *observed* range (there is no fixed `[0, 1]` domain for a cost,
    unlike a probability) — bucket label is the bucket's own lower
    bound as an exact decimal string, mirroring `edge.calibration.
    compute_confidence_distribution`'s identical "stable, sortable
    text label" convention. Records with no known cost at all are
    counted under `"unknown"`, never silently dropped. Empty input (or
    all-unknown input) returns `{}` — nothing to bucket."""
    if bucket_count < 1:
        raise ValueError("bucket_count must be >= 1")
    costs: list[Decimal] = []
    unknown_count = 0
    for r in records:
        total = compute_total_execution_cost_r(r)
        if total is None:
            unknown_count += 1
        else:
            costs.append(total)
    counts: dict[str, int] = {}
    if unknown_count:
        counts["unknown"] = unknown_count
    if not costs:
        return counts
    lowest, highest = min(costs), max(costs)
    if lowest == highest:
        counts[str(lowest)] = len(costs)
        return counts
    width = (highest - lowest) / Decimal(bucket_count)
    for cost in costs:
        index = int((cost - lowest) / width)
        if index >= bucket_count:
            index = bucket_count - 1
        label = str(lowest + width * Decimal(index))
        counts[label] = counts.get(label, 0) + 1
    return counts


def compute_fill_consistency(records: list[TradeExecutionRecord]) -> Decimal | None:
    """The fraction of size-tracked records that filled completely
    (`filled_size == requested_size`) — partial fills are not modelled
    anywhere in this platform (`docs/11` §6), so this is expected to be
    `1` for every real trade this platform's own execution engines
    produce; a value below `1` only ever reflects a caller explicitly
    describing a partial-fill-capable venue this platform does not
    itself simulate. `None` when no record supplies both `requested_
    size` and `filled_size`."""
    tracked = [
        r for r in records if r.requested_size is not None and r.filled_size is not None
    ]
    if not tracked:
        return None
    fully_filled = sum(1 for r in tracked if r.filled_size == r.requested_size)
    return Decimal(fully_filled) / Decimal(len(tracked))


def compute_execution_stability(records: list[TradeExecutionRecord]) -> Decimal | None:
    """This module's own definition (mirrors `edge.metrics`'s own
    disclosed "arbitrary but fixed, documented" composite-score
    convention, e.g. Consistency Score): `clamp(1 - stdev(cost) /
    mean(abs(cost)), 0, 1)` over `total_execution_cost_r` — a coefficient-
    of-variation-derived stability index. `1` means execution cost is
    highly uniform trade-to-trade; values near `0` mean it swings
    widely. `None` below two known-cost records (population standard
    deviation undefined below two points, the identical `_SAMPLE_
    STDEV_MIN_N`-style threshold `edge.calibration._population_stdev_
    or_none` already uses) or when the mean absolute cost is exactly
    zero (nothing to normalise by)."""
    costs = _known_values([compute_total_execution_cost_r(r) for r in records])
    if len(costs) < 2:
        return None
    n = Decimal(len(costs))
    mean = sum(costs, Decimal(0)) / n
    mean_abs = sum((abs(c) for c in costs), Decimal(0)) / n
    if mean_abs == 0:
        return None
    variance = sum(((c - mean) ** 2 for c in costs), Decimal(0)) / n
    stdev = variance.sqrt()
    return max(Decimal(0), min(Decimal(1), Decimal(1) - stdev / mean_abs))


def compute_average_commission_r(records: list[TradeExecutionRecord]) -> Decimal | None:
    known = _known_values([r.commission_cost_r for r in records])
    return _mean(known)


def compute_average_total_execution_cost_r(
    records: list[TradeExecutionRecord],
) -> Decimal | None:
    """ "Highest/lowest cost strategies" (`reports.py`) rank by this
    figure — the mean of `execution_costs.compute_total_execution_cost_r`
    across every record that has at least one known cost component.
    `None` when no record has any known cost at all."""
    known = _known_values([compute_total_execution_cost_r(r) for r in records])
    return _mean(known)


def compute_average_edge_retained_pct(
    records: list[TradeExecutionRecord],
) -> Decimal | None:
    """ "Best/worst edge retention" (`reports.py`) rank by this figure —
    the mean of `execution_costs.compute_edge_retained_pct` across every
    record where it is computable (`gross_r != 0`). `None` when no
    record qualifies."""
    known = _known_values(
        [compute_execution_attribution(r).edge_retained_pct for r in records]
    )
    return _mean(known)


def compute_execution_quality_stats(
    records: list[TradeExecutionRecord],
    *,
    min_sample_size: int = MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS,
) -> ExecutionQualityStats:
    """Assembles every quality metric this module computes into one
    immutable report."""
    average_slippage, median_slippage, worst_slippage, best_slippage = (
        compute_slippage_stats(records)
    )
    average_spread, median_spread = compute_spread_stats(records)
    evidence_grade = evaluate_execution_evidence_grade(
        resolved_count=len(records),
        value=average_slippage,
        min_sample_size=min_sample_size,
    )
    return ExecutionQualityStats(
        sample_count=len(records),
        resolved_count=len(records),
        average_slippage_r=average_slippage,
        median_slippage_r=median_slippage,
        worst_slippage_r=worst_slippage,
        best_slippage_r=best_slippage,
        average_spread_r=average_spread,
        median_spread_r=median_spread,
        average_commission_r=compute_average_commission_r(records),
        average_total_execution_cost_r=compute_average_total_execution_cost_r(records),
        average_edge_retained_pct=compute_average_edge_retained_pct(records),
        cost_distribution=compute_cost_distribution(records),
        fill_consistency=compute_fill_consistency(records),
        execution_stability=compute_execution_stability(records),
        evidence_grade=evidence_grade,
    )
