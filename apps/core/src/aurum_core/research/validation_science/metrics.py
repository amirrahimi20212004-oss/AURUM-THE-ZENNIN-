"""Deterministic, `Decimal`-only validation metrics (`docs/69` §7,
ADR-0053). Two of fourteen named metrics (Sharpe Ratio, Maximum
Drawdown) are reused directly from `research.metrics.compute_sharpe_ratio`/
`.max_drawdown` -- both are already generic over a plain
`Sequence[Decimal]`, never coupled to `TradeResult`, so reusing them
here is genuine "reuse, don't duplicate," not a coincidental name
match. The remaining twelve are independently reimplemented over this
module's own `ValidationEvidenceInput` shape (a bare return sequence,
not a `TradeResult` sequence) -- mirrors `discovery.metrics`'/
`edge.metrics`'/`paper.metrics`'s own "different input shape,
independent reimplementation" precedent, never `statistics.pstdev`
(ADR-0003/ADR-0010, no float anywhere).

`exposure`/`holding_time`/`capacity_estimate` are genuinely unavailable
to this module from a bare return sequence alone (no timestamped market
data, no liquidity/depth data) -- each is a direct, disclosed pass-
through of its own caller-supplied `ValidationEvidenceInput` field,
never a fabricated formula standing in for real market data this module
was never given.
"""

from collections.abc import Sequence
from decimal import Decimal

from aurum_core.research.metrics import compute_sharpe_ratio as _compute_sharpe_ratio
from aurum_core.research.metrics import max_drawdown as _max_drawdown
from aurum_core.research.validation_science.facts import ValidationEvidenceInput

_SAMPLE_STDEV_MIN_N = 2
_TAIL_ALPHA = Decimal("0.05")

KNOWN_VALIDATION_METRIC_TYPES: frozenset[str] = frozenset(
    {
        "sharpe_ratio",
        "sortino_ratio",
        "calmar_ratio",
        "profit_factor",
        "expectancy",
        "maximum_drawdown",
        "recovery_factor",
        "win_rate",
        "average_r",
        "tail_risk",
        "exposure",
        "holding_time",
        "turnover",
        "capacity_estimate",
    }
)
"""The instruction's own fourteen named deterministic metrics."""


def compute_sharpe_ratio(returns: Sequence[Decimal]) -> Decimal | None:
    """Direct reuse of `research.metrics.compute_sharpe_ratio` -- never
    recomputed here."""
    return _compute_sharpe_ratio(returns)


def compute_sortino_ratio(returns: Sequence[Decimal]) -> Decimal | None:
    """Mean(R) / downside-deviation(R) -- the same construction as
    Sharpe, restricted to the sub-sample of *negative* observations in
    the denominator only (upside variance is never penalised). `None`
    when there are fewer than two negative observations, or every
    negative observation is identical (zero downside variance --
    undefined, never fabricated as infinite)."""
    downside = [r for r in returns if r < 0]
    if len(downside) < _SAMPLE_STDEV_MIN_N or not returns:
        return None
    mean = sum(returns, Decimal(0)) / Decimal(len(returns))
    downside_mean = sum(downside, Decimal(0)) / Decimal(len(downside))
    variance = sum(((r - downside_mean) ** 2 for r in downside), Decimal(0)) / Decimal(
        len(downside) - 1
    )
    if variance == 0:
        return None
    return mean / variance.sqrt()


def compute_calmar_ratio(returns: Sequence[Decimal]) -> Decimal | None:
    """Mean(R) / Maximum Drawdown -- deliberately the *average*-return
    analogue of `compute_recovery_factor`'s own *total*-return
    construction (ADR-0053 Context: same underlying drawdown figure,
    two independently-configurable policy angles: "how much have I
    recovered in total" vs. "how much do I earn, per period, relative
    to my own worst drawdown"). `None` when the drawdown is zero (no
    observed risk to divide by)."""
    if not returns:
        return None
    drawdown = _max_drawdown(tuple(returns))
    if drawdown == 0:
        return None
    mean = sum(returns, Decimal(0)) / Decimal(len(returns))
    return mean / drawdown


def compute_profit_factor(returns: Sequence[Decimal]) -> Decimal | None:
    """Gross profit / gross loss. `None` when there is no loss to
    divide by (undefined, never fabricated as infinite)."""
    gains = sum((r for r in returns if r > 0), Decimal(0))
    losses = abs(sum((r for r in returns if r < 0), Decimal(0)))
    if losses == 0:
        return None
    return gains / losses


def compute_expectancy(returns: Sequence[Decimal]) -> Decimal | None:
    """Mean(R) -- the same closed-form quantity `average_r` reports,
    disclosed exactly as `research.metrics.ResearchMetrics`'s own
    "expectancy is average_r in R-space" precedent, not duplication."""
    return compute_average_r(returns)


def compute_maximum_drawdown(returns: Sequence[Decimal]) -> Decimal:
    """Direct reuse of `research.metrics.max_drawdown` -- never
    recomputed here."""
    return _max_drawdown(tuple(returns))


def compute_recovery_factor(returns: Sequence[Decimal]) -> Decimal | None:
    """Sum(R) / Maximum Drawdown. `None` when the drawdown is zero."""
    if not returns:
        return None
    drawdown = _max_drawdown(tuple(returns))
    if drawdown == 0:
        return None
    return sum(returns, Decimal(0)) / drawdown


def compute_win_rate(returns: Sequence[Decimal]) -> Decimal | None:
    if not returns:
        return None
    wins = sum(1 for r in returns if r > 0)
    return Decimal(wins) / Decimal(len(returns))


def compute_average_r(returns: Sequence[Decimal]) -> Decimal | None:
    if not returns:
        return None
    return sum(returns, Decimal(0)) / Decimal(len(returns))


def compute_tail_risk(
    returns: Sequence[Decimal], *, alpha: Decimal = _TAIL_ALPHA
) -> Decimal | None:
    """Expected Shortfall (CVaR) at `alpha` -- the mean of the worst
    `alpha`-fraction of observations (at least one), sorted ascending.
    A real, closed-form tail-risk measure, deterministic, no
    resampling. `None` for an empty sequence."""
    if not returns:
        return None
    if not (Decimal(0) < alpha < Decimal(1)):
        raise ValueError("alpha must be strictly between 0 and 1")
    ordered = sorted(returns)
    tail_count = max(
        1,
        int(
            (alpha * Decimal(len(ordered))).to_integral_value(rounding="ROUND_CEILING")
        ),
    )
    tail = ordered[:tail_count]
    return sum(tail, Decimal(0)) / Decimal(len(tail))


def compute_exposure(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Direct pass-through of `ValidationEvidenceInput
    .market_exposure_fraction` -- genuinely unavailable from a bare
    return sequence (module docstring)."""
    return evidence.market_exposure_fraction


def compute_holding_time(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Mean of caller-supplied `average_holding_periods`. `None` when
    none were supplied."""
    if not evidence.average_holding_periods:
        return None
    return sum(evidence.average_holding_periods, Decimal(0)) / Decimal(
        len(evidence.average_holding_periods)
    )


def compute_turnover(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Caller-supplied `turnover_count` per in-sample observation --
    `None` when there are no in-sample observations to divide by."""
    if not evidence.in_sample_returns:
        return None
    return Decimal(evidence.turnover_count) / Decimal(len(evidence.in_sample_returns))


def compute_capacity_estimate(evidence: ValidationEvidenceInput) -> Decimal | None:
    """Direct pass-through of `ValidationEvidenceInput.capacity_notional`
    -- genuine capacity estimation requires market-depth/liquidity data
    this module was never given (module docstring)."""
    return evidence.capacity_notional


def compute_all_validation_metrics(
    evidence: ValidationEvidenceInput,
) -> dict[str, Decimal | None]:
    """`docs/69` §7. Always all fourteen named metrics, computed over
    `evidence.in_sample_returns`."""
    returns = evidence.in_sample_returns
    return {
        "sharpe_ratio": compute_sharpe_ratio(returns),
        "sortino_ratio": compute_sortino_ratio(returns),
        "calmar_ratio": compute_calmar_ratio(returns),
        "profit_factor": compute_profit_factor(returns),
        "expectancy": compute_expectancy(returns),
        "maximum_drawdown": compute_maximum_drawdown(returns),
        "recovery_factor": compute_recovery_factor(returns),
        "win_rate": compute_win_rate(returns),
        "average_r": compute_average_r(returns),
        "tail_risk": compute_tail_risk(returns),
        "exposure": compute_exposure(evidence),
        "holding_time": compute_holding_time(evidence),
        "turnover": compute_turnover(evidence),
        "capacity_estimate": compute_capacity_estimate(evidence),
    }
