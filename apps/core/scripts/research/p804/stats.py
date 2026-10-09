"""Shared measurement for P804. Deterministic; no external dependencies."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

# Total resampled draws allowed per bootstrap call. The resample count is
# derived from this and the series length so a long series does not turn
# a robustness check into an overnight job, and the count actually used
# is reported rather than assumed.
BOOTSTRAP_DRAW_BUDGET = 20_000_000
BOOTSTRAP_MAX_RESAMPLES = 20_000
BOOTSTRAP_MIN_RESAMPLES = 2_000


def resample_count(n: int) -> int:
    if n <= 0:
        return 0
    return max(
        BOOTSTRAP_MIN_RESAMPLES,
        min(BOOTSTRAP_MAX_RESAMPLES, BOOTSTRAP_DRAW_BUDGET // n),
    )


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def one_sided_p(t_stat: float) -> float:
    """P(observe a t this large or larger under a zero-mean null)."""
    return 1.0 - _norm_cdf(t_stat)


@dataclass(frozen=True, slots=True)
class Summary:
    """Everything Phase 2 must report, for one series of R-multiples."""

    trades: int
    win_rate: float
    expectancy_r: float
    stdev_r: float
    profit_factor: float
    t_stat: float
    p_one_sided: float
    p_bootstrap: float
    bootstrap_resamples: int
    ci95_low: float
    ci95_high: float
    mean_win_r: float
    mean_loss_r: float
    best_r: float
    worst_r: float


def summarise(values: list[float], *, seed: int = 20260924) -> Summary:
    n = len(values)
    if n < 2:
        zero = 0.0
        return Summary(
            n,
            zero,
            zero,
            zero,
            zero,
            zero,
            1.0,
            1.0,
            0,
            zero,
            zero,
            zero,
            zero,
            zero,
            zero,
        )
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    sd = math.sqrt(var)
    se = sd / math.sqrt(n)
    wins = [v for v in values if v > 0.0]
    losses = [v for v in values if v <= 0.0]
    gain = sum(wins)
    pain = -sum(losses)
    t = mean / se if se > 0.0 else 0.0
    p_boot, used = bootstrap_p(values, seed=seed)
    return Summary(
        trades=n,
        win_rate=len(wins) / n,
        expectancy_r=mean,
        stdev_r=sd,
        profit_factor=(gain / pain) if pain > 0.0 else float("inf"),
        t_stat=t,
        p_one_sided=1.0 - _norm_cdf(t),
        p_bootstrap=p_boot,
        bootstrap_resamples=used,
        ci95_low=mean - 1.959963985 * se,
        ci95_high=mean + 1.959963985 * se,
        mean_win_r=(gain / len(wins)) if wins else 0.0,
        mean_loss_r=(sum(losses) / len(losses)) if losses else 0.0,
        best_r=max(values),
        worst_r=min(values),
    )


def bootstrap_p(values: list[float], *, seed: int) -> tuple[float, int]:
    """One-sided bootstrap: how often does a resampled mean fall at or below zero?

    Makes no distributional assumption. An ORB R-series is bounded below
    at -1 and has a long thin right tail, which is exactly the shape a
    normal-theory t-test handles worst. Seeded, so two runs agree exactly.
    Returns (p, resamples_used).
    """
    n = len(values)
    if n < 2:
        return 1.0, 0
    resamples = resample_count(n)
    rng = random.Random(seed)
    draw = rng.choices
    at_or_below = 0
    for _ in range(resamples):
        if sum(draw(values, k=n)) <= 0.0:
            at_or_below += 1
    return at_or_below / resamples, resamples


def equity_path(
    r_values: list[float], *, risk_fraction: float = 0.01
) -> tuple[list[float], float, float, float]:
    """Compound a fixed-fractional path and measure it.

    Returns (path, total_return, annualised_sharpe, max_drawdown). The
    Sharpe is on per-trade returns scaled by 252 trading days, which is
    what a one-trade-per-day strategy makes it.
    """
    equity = 1.0
    path = [1.0]
    rets: list[float] = []
    for r in r_values:
        step = risk_fraction * r
        equity *= 1.0 + step
        path.append(equity)
        rets.append(step)
    if len(rets) < 2:
        return path, 0.0, 0.0, 0.0
    mean = sum(rets) / len(rets)
    var = sum((x - mean) ** 2 for x in rets) / (len(rets) - 1)
    sd = math.sqrt(var)
    sharpe = (mean / sd) * math.sqrt(252.0) if sd > 0.0 else 0.0
    peak = path[0]
    worst = 0.0
    for value in path:
        peak = max(peak, value)
        worst = max(worst, (peak - value) / peak)
    return path, path[-1] - 1.0, sharpe, worst


def effective_n(series: dict[str, dict[str, float]]) -> tuple[float, float]:
    """Effective independent count of correlated daily series.

    Builds the equal-weight average over the days every series covers,
    then compares its variance with the mean single-series variance.
    N_eff = mean single variance / variance of the average. With
    identical pairwise correlation rho this is exactly N/(1+(N-1)rho).
    Returns (effective_n, implied_mean_rho).
    """
    names = sorted(series)
    n = len(names)
    if n < 2:
        return float(n), 0.0
    days = set(series[names[0]])
    for name in names[1:]:
        days &= set(series[name])
    ordered = sorted(days)
    if len(ordered) < 3:
        return float(n), 0.0

    def variance(values: list[float]) -> float:
        m = sum(values) / len(values)
        return sum((v - m) ** 2 for v in values) / (len(values) - 1)

    singles = [variance([series[name][d] for d in ordered]) for name in names]
    mean_single = sum(singles) / n
    average = [sum(series[name][d] for name in names) / n for d in ordered]
    var_avg = variance(average)
    if var_avg <= 0.0:
        return 1.0, 1.0
    neff = mean_single / var_avg
    neff = max(1.0, min(float(n), neff))
    rho = (n / neff - 1.0) / (n - 1) if neff > 0 else 1.0
    return neff, rho


def paper_equity_path(
    trades: list[object],
    *,
    cost_per_share: float,
    starting_capital: float = 100_000.0,
) -> dict[str, float]:
    """The paper's own sizing, not a flat-fractional proxy.

    Risk 1% of *current* capital on the stop distance, then cap the
    position at four times account leverage. On a narrow opening range
    the cap binds and the trade risks less than 1% — which is why the
    published drawdown is far shallower than a flat 1% path implies.
    Shares are floored to whole units.
    """
    equity = starting_capital
    peak = equity
    worst = 0.0
    capped = 0
    skipped = 0
    rets: list[float] = []
    for trade in trades:
        risk_per_share = trade.risk_per_share  # type: ignore[attr-defined]
        entry = trade.entry  # type: ignore[attr-defined]
        by_risk = 0.01 * equity / risk_per_share
        by_leverage = 4.0 * equity / entry
        if by_leverage < by_risk:
            capped += 1
        shares = math.floor(min(by_risk, by_leverage))
        if shares <= 0:
            skipped += 1
            rets.append(0.0)
            continue
        move = (trade.exit_price - entry) * trade.direction  # type: ignore[attr-defined]
        pnl = shares * (move - cost_per_share)
        before = equity
        equity += pnl
        if equity <= 0.0:
            rets.append(-1.0)
            equity = 0.0
            worst = 1.0
            break
        rets.append(pnl / before)
        peak = max(peak, equity)
        worst = max(worst, (peak - equity) / peak)
    if len(rets) < 2:
        return {
            "total_return": 0.0,
            "sharpe_annualised": 0.0,
            "max_drawdown": 0.0,
            "leverage_capped_share": 0.0,
            "skipped_zero_shares": skipped,
            "final_equity": equity,
        }
    mean = sum(rets) / len(rets)
    var = sum((x - mean) ** 2 for x in rets) / (len(rets) - 1)
    sd = math.sqrt(var)
    return {
        "total_return": equity / starting_capital - 1.0,
        "sharpe_annualised": (mean / sd) * math.sqrt(252.0) if sd > 0.0 else 0.0,
        "max_drawdown": worst,
        "leverage_capped_share": capped / len(trades) if trades else 0.0,
        "skipped_zero_shares": skipped,
        "final_equity": equity,
    }
