"""Deterministic trade-statistics metrics over a generic realised-R
sample sequence (Milestone 20 task brief "Evidence Report"'s own
Sample count / Expectancy / Win rate / Profit factor / Sharpe / Sortino
/ Martin ratio / Maximum drawdown fields).

**Independently reimplemented here, not imported.** `discovery` has no
import path to `research`'s own `research.metrics` shape (`TradeResult`)
or `edge`'s own `EdgeObservation` shape -- exactly the same, already
disclosed "different data shape, independent but parallel
implementation, formula conventions mirror exactly for cross-module
vocabulary consistency" choice `paper.metrics`/`shadow.metrics`/`edge.
metrics` already made relative to `research.metrics`, applied here to
`discovery.feature_experiments.FeatureSample.outcome_r`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

_SAMPLE_STDEV_MIN_N = 2


@dataclass(frozen=True, slots=True, kw_only=True)
class DiscoveryMetrics:
    sample_count: int
    expectancy: Decimal | None
    win_rate: Decimal | None
    profit_factor: Decimal | None
    sharpe_ratio: Decimal | None
    sortino_ratio: Decimal | None
    max_drawdown: Decimal | None
    ulcer_index: Decimal | None
    martin_ratio: Decimal | None
    stability_score: Decimal | None


def compute_expectancy(outcomes: Sequence[Decimal]) -> Decimal | None:
    if not outcomes:
        return None
    return sum(outcomes, Decimal(0)) / Decimal(len(outcomes))


def compute_win_rate(outcomes: Sequence[Decimal]) -> Decimal | None:
    if not outcomes:
        return None
    wins = sum(1 for r in outcomes if r > 0)
    return Decimal(wins) / Decimal(len(outcomes))


def compute_profit_factor(outcomes: Sequence[Decimal]) -> Decimal | None:
    wins = [r for r in outcomes if r > 0]
    losses = [r for r in outcomes if r < 0]
    gross_loss = abs(sum(losses, Decimal(0)))
    if gross_loss == 0:
        return None
    return sum(wins, Decimal(0)) / gross_loss


def compute_sharpe_ratio(outcomes: Sequence[Decimal]) -> Decimal | None:
    if len(outcomes) < _SAMPLE_STDEV_MIN_N:
        return None
    n = Decimal(len(outcomes))
    mean = sum(outcomes, Decimal(0)) / n
    variance = sum(((r - mean) ** 2 for r in outcomes), Decimal(0)) / (n - 1)
    if variance == 0:
        return None
    return mean / variance.sqrt()


def compute_sortino_ratio(outcomes: Sequence[Decimal]) -> Decimal | None:
    if not outcomes:
        return None
    downside = [r for r in outcomes if r < 0]
    if len(downside) < _SAMPLE_STDEV_MIN_N:
        return None
    n_down = Decimal(len(downside))
    downside_variance = sum((r**2 for r in downside), Decimal(0)) / n_down
    if downside_variance == 0:
        return None
    mean = sum(outcomes, Decimal(0)) / Decimal(len(outcomes))
    return mean / downside_variance.sqrt()


def compute_max_drawdown(outcomes: Sequence[Decimal]) -> Decimal | None:
    """Maximum peak-to-trough drop in cumulative R, in the sequence's own
    (caller-supplied, presumed chronological) order."""
    if not outcomes:
        return None
    cumulative = Decimal(0)
    peak = Decimal(0)
    max_dd = Decimal(0)
    for r in outcomes:
        cumulative += r
        peak = max(peak, cumulative)
        max_dd = max(max_dd, peak - cumulative)
    return max_dd


def compute_ulcer_index(outcomes: Sequence[Decimal]) -> Decimal | None:
    """Peter Martin's Ulcer Index: `sqrt(mean(drawdown_pct^2))` over the
    cumulative R curve -- identical formula to `edge.metrics.
    compute_ulcer_index`, independently reimplemented over this module's
    own generic sample shape. `None` whenever the running peak never
    rises above zero (nothing to express a percentage retracement
    against)."""
    if not outcomes:
        return None
    cumulative = Decimal(0)
    peak = Decimal(0)
    squared_drawdowns: list[Decimal] = []
    for r in outcomes:
        cumulative += r
        peak = max(peak, cumulative)
        if peak == 0:
            continue
        drawdown_pct = (peak - cumulative) / peak
        squared_drawdowns.append(drawdown_pct**2)
    if not squared_drawdowns:
        return None
    mean_squared = sum(squared_drawdowns, Decimal(0)) / Decimal(len(squared_drawdowns))
    return mean_squared.sqrt()


def compute_martin_ratio(outcomes: Sequence[Decimal]) -> Decimal | None:
    """Martin Ratio (Ulcer Performance Index): `expectancy / ulcer_index`
    -- this module's own definition, precisely stated here since no
    `docs/15`/`docs/27` figure already covers it (the same disclosed
    treatment `edge.metrics`' own composite scores already received).
    `None` when the Ulcer Index is `None` or zero (nothing to divide
    by)."""
    expectancy = compute_expectancy(outcomes)
    ulcer_index = compute_ulcer_index(outcomes)
    if expectancy is None or ulcer_index is None or ulcer_index == 0:
        return None
    return expectancy / ulcer_index


def compute_stability_score(outcomes: Sequence[Decimal]) -> Decimal | None:
    """This module's own definition: splits `outcomes` into chronological
    halves (caller-supplied order) and compares each half's own
    expectancy; `max(0, 1 - abs(first_half_expectancy -
    second_half_expectancy))`, clamped to `[0, 1]`. `None` when either
    half is empty."""
    n = len(outcomes)
    midpoint = n // 2
    first_half, second_half = outcomes[:midpoint], outcomes[midpoint:]
    first_expectancy = compute_expectancy(first_half)
    second_expectancy = compute_expectancy(second_half)
    if first_expectancy is None or second_expectancy is None:
        return None
    return max(Decimal(0), Decimal(1) - abs(first_expectancy - second_expectancy))


def compute_discovery_metrics(outcomes: Sequence[Decimal]) -> DiscoveryMetrics:
    return DiscoveryMetrics(
        sample_count=len(outcomes),
        expectancy=compute_expectancy(outcomes),
        win_rate=compute_win_rate(outcomes),
        profit_factor=compute_profit_factor(outcomes),
        sharpe_ratio=compute_sharpe_ratio(outcomes),
        sortino_ratio=compute_sortino_ratio(outcomes),
        max_drawdown=compute_max_drawdown(outcomes),
        ulcer_index=compute_ulcer_index(outcomes),
        martin_ratio=compute_martin_ratio(outcomes),
        stability_score=compute_stability_score(outcomes),
    )
