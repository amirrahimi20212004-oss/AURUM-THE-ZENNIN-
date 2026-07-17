"""Deterministic, `Decimal`-only statistical outputs (`docs/48` §7). No
floats, no randomness, no optimisation, no forecasting anywhere in
this module. Independently reimplemented, not imported --
`drawdown_distribution`/`max_drawdown` mirror `research.metrics.
max_drawdown`'s own absolute (not fractional) peak-to-trough
convention exactly; this module has no import path to `research`
regardless (common-only contract). "Expected Return Distribution" is
the caller-supplied `outcomes` series itself, not a separate statistic
computed here.
"""

from collections.abc import Sequence
from decimal import Decimal


def mean(series: Sequence[Decimal]) -> Decimal:
    if not series:
        raise ValueError("series must be non-empty")
    return sum(series, Decimal(0)) / Decimal(len(series))


def median(series: Sequence[Decimal]) -> Decimal:
    if not series:
        raise ValueError("series must be non-empty")
    ordered = sorted(series)
    n = len(ordered)
    midpoint = n // 2
    if n % 2 == 1:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / Decimal(2)


def stdev(series: Sequence[Decimal]) -> Decimal:
    """Sample standard deviation (ddof=1) -- requires at least 2 points."""
    if len(series) < 2:
        raise ValueError("series must have at least 2 points for a stdev")
    series_mean = mean(series)
    variance = sum(((x - series_mean) ** 2 for x in series), Decimal(0)) / Decimal(
        len(series) - 1
    )
    return variance.sqrt()


def percentile(series: Sequence[Decimal], p: Decimal) -> Decimal:
    """Linear interpolation between ranks -- the standard method (`p`
    in `[0, 1]`)."""
    if not series:
        raise ValueError("series must be non-empty")
    if not (Decimal("0") <= p <= Decimal("1")):
        raise ValueError(f"p must be within [0, 1], got {p}")
    ordered = sorted(series)
    n = len(ordered)
    if n == 1:
        return ordered[0]
    index = p * Decimal(n - 1)
    lower = int(index)
    upper = min(lower + 1, n - 1)
    fraction = index - Decimal(lower)
    return ordered[lower] + fraction * (ordered[upper] - ordered[lower])


def drawdown_distribution(equity_curve: Sequence[Decimal]) -> tuple[Decimal, ...]:
    """Absolute peak-to-trough difference at every point in the curve --
    mirrors `research.metrics.max_drawdown`'s own convention exactly
    (never a fraction of the peak)."""
    if not equity_curve:
        raise ValueError("equity_curve must be non-empty")
    peak = equity_curve[0]
    drawdowns = []
    for value in equity_curve:
        peak = max(peak, value)
        drawdowns.append(peak - value)
    return tuple(drawdowns)


def max_drawdown(equity_curve: Sequence[Decimal]) -> Decimal:
    return max(drawdown_distribution(equity_curve))


def value_at_risk(outcomes: Sequence[Decimal], *, confidence_level: Decimal) -> Decimal:
    """Historical/empirical VaR: the `(1 - confidence_level)`-th
    percentile of `outcomes` -- never a parametric/distributional
    assumption (satisfies "no forecasting"). Lower outcome = worse,
    the standard P&L/return convention."""
    if not (Decimal("0") < confidence_level < Decimal("1")):
        raise ValueError(
            f"confidence_level must be within (0, 1), got {confidence_level}"
        )
    return percentile(outcomes, Decimal("1") - confidence_level)


def conditional_value_at_risk(
    outcomes: Sequence[Decimal], *, confidence_level: Decimal
) -> Decimal:
    """Historical/empirical CVaR (Expected Shortfall): the mean of every
    outcome at or below the VaR threshold."""
    threshold = value_at_risk(outcomes, confidence_level=confidence_level)
    tail = [value for value in outcomes if value <= threshold]
    if not tail:
        tail = [min(outcomes)]
    return mean(tail)
