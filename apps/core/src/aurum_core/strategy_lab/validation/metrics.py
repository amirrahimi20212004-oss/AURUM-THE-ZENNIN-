"""Directive §20 performance metrics, computed from simulated trades.

All headline numbers use the **conservative** R (`Trade.r_net`); the
optimistic bound and the gross (pre-cost) figure sit beside it so the
ambiguity gap and the cost drag are always visible. Win rate is never
reported alone (BARAR-ZENIN P-07; Aurum `research.metrics`).
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Callable, Sequence
from datetime import UTC, datetime

import numpy as np

from aurum_core.strategy_lab.engine.simulator import SimulationResult, Trade

NS_PER_DAY = 86_400 * 1_000_000_000
TRADING_DAYS_PER_YEAR = 252
MIN_DAYS_FOR_SHARPE = 60
"""Below this many distinct trading days with trades, Sharpe/Sortino are
reported as `None` (not meaningful). UNVALIDATED."""


def _f(x: float) -> float | None:
    return None if x is None or not math.isfinite(x) else round(float(x), 6)


def max_drawdown(curve: np.ndarray) -> float:
    if len(curve) == 0:
        return 0.0
    peak = np.maximum.accumulate(np.r_[0.0, curve])
    return float((peak - np.r_[0.0, curve]).max())


def daily_series(trades: Sequence[Trade]) -> np.ndarray:
    """Net R per UTC day of exit, including zero days between the first
    and last exit day (a strategy that trades rarely is not credited
    with a smooth curve by omitting its idle days)."""
    if not trades:
        return np.zeros(0)
    days = np.asarray([t.exit_ns // NS_PER_DAY for t in trades])
    r = np.asarray([t.r_net for t in trades])
    first, last = int(days.min()), int(days.max())
    weekdays = np.arange(first, last + 1)
    weekdays = weekdays[((weekdays + 3) % 7) < 5]
    pos = {int(d): i for i, d in enumerate(weekdays)}
    series = np.zeros(len(weekdays))
    for d_raw, v in zip(days.tolist(), r.tolist(), strict=True):
        d = int(d_raw)
        if d in pos:
            series[pos[d]] += v
        else:  # weekend exit (24/7 instruments): fold into the next weekday
            j = int(np.searchsorted(weekdays, d))
            series[min(j, len(series) - 1)] += v
    return series


def sharpe_sortino(daily: np.ndarray) -> tuple[float | None, float | None]:
    active = int(np.count_nonzero(daily))
    if active < MIN_DAYS_FOR_SHARPE or len(daily) < 2:
        return None, None
    mean = float(daily.mean())
    sd = float(daily.std(ddof=1))
    downside = daily[daily < 0]
    dd = float(np.sqrt(np.mean(np.minimum(daily, 0.0) ** 2))) if len(downside) else 0.0
    scale = math.sqrt(TRADING_DAYS_PER_YEAR)
    sharpe = mean / sd * scale if sd > 0 else None
    sortino = mean / dd * scale if dd > 0 else None
    return sharpe, sortino


def _percentiles(
    x: np.ndarray, qs: Sequence[float] = (5, 25, 50, 75, 95)
) -> dict[str, float | None]:
    if len(x) == 0:
        return {f"p{q:g}": None for q in qs}
    values = np.percentile(x, qs)
    return {f"p{q:g}": _f(float(v)) for q, v in zip(qs, values, strict=True)}


def _moments(x: np.ndarray) -> tuple[float | None, float | None]:
    if len(x) < 4:
        return None, None
    m = x.mean()
    s = x.std()
    if s == 0:
        return None, None
    z = (x - m) / s
    return _f(float(np.mean(z**3))), _f(float(np.mean(z**4)))


def summarise(trades: Sequence[Trade], *, timeframe_seconds: int) -> dict[str, object]:
    """The §20 metric block for one set of trades."""
    r = np.asarray([t.r_net for t in trades], dtype=np.float64)
    r_opt = np.asarray([t.r_optimistic for t in trades], dtype=np.float64)
    r_gross = np.asarray([t.r_gross for t in trades], dtype=np.float64)
    n = len(r)
    wins = r[r > 0]
    losses = r[r <= 0]
    curve = np.cumsum(r)
    mdd = max_drawdown(curve)
    total = float(r.sum()) if n else 0.0
    daily = daily_series(trades)
    sharpe, sortino = sharpe_sortino(daily)
    hold_bars = np.asarray([t.holding_bars for t in trades], dtype=np.float64)
    skew, kurt = _moments(r)
    reasons: dict[str, int] = defaultdict(int)
    for t in trades:
        reasons[t.exit_reason] += 1
    return {
        "n_trades": n,
        "win_rate": _f(len(wins) / n) if n else None,
        "avg_winner_r": _f(float(wins.mean())) if len(wins) else None,
        "avg_loser_r": _f(float(losses.mean())) if len(losses) else None,
        "avg_r": _f(float(r.mean())) if n else None,
        "net_expectancy_r": _f(float(r.mean())) if n else None,
        "avg_r_optimistic": _f(float(r_opt.mean())) if n else None,
        "avg_r_gross": (
            _f(float(np.nanmean(r_gross))) if n and np.isfinite(r_gross).any() else None
        ),
        "total_r": _f(total),
        "profit_factor": (
            _f(float(wins.sum() / -losses.sum()))
            if len(losses) and losses.sum() < 0
            else None
        ),
        "max_drawdown_r": _f(mdd),
        "recovery_factor": _f(total / mdd) if mdd > 0 else None,
        "sharpe_daily_annualised": _f(sharpe) if sharpe is not None else None,
        "sortino_daily_annualised": _f(sortino) if sortino is not None else None,
        "sharpe_meaningful": sharpe is not None,
        "r_distribution": {**_percentiles(r), "skew": skew, "kurtosis": kurt},
        "holding_bars": _percentiles(hold_bars),
        "holding_minutes_median": (
            _f(float(np.median(hold_bars)) * timeframe_seconds / 60) if n else None
        ),
        "ambiguous_share": (
            _f(float(np.mean([t.ambiguous for t in trades]))) if n else None
        ),
        "long_share": (
            _f(float(np.mean([t.direction == 1 for t in trades]))) if n else None
        ),
        "exit_reasons": dict(sorted(reasons.items())),
        "active_days": int(np.count_nonzero(daily)),
    }


def breakdown(
    trades: Sequence[Trade],
    key: Callable[[Trade], str],
    *,
    timeframe_seconds: int,
    min_trades: int = 1,
) -> dict[str, dict[str, object]]:
    groups: dict[str, list[Trade]] = defaultdict(list)
    for t in trades:
        groups[key(t)].append(t)
    out: dict[str, dict[str, object]] = {}
    for k in sorted(groups):
        g = groups[k]
        if len(g) < min_trades:
            continue
        s = summarise(g, timeframe_seconds=timeframe_seconds)
        out[k] = {
            key_: s[key_]
            for key_ in (
                "n_trades",
                "avg_r",
                "avg_r_gross",
                "win_rate",
                "profit_factor",
                "total_r",
                "max_drawdown_r",
            )
        }
    return out


def year_of(t: Trade) -> str:
    return str(datetime.fromtimestamp(t.entry_ns / 1e9, tz=UTC).year)


def diagnostics(result: SimulationResult) -> dict[str, int | str | bool]:
    """BARAR-ZENIN P-03: read these before any return. A strategy whose
    signals mostly expired or overlapped is describing the plumbing."""
    return {
        "n_signals": result.n_signals,
        "n_trades": len(result.trades),
        "n_no_next_bar": result.n_no_next_bar,
        "n_expired_unfilled": result.n_expired_unfilled,
        "n_entry_gap_expired": result.n_entry_gap_expired,
        "n_rejected_geometry": result.n_rejected_geometry,
        "n_skipped_overlap": result.n_skipped_overlap,
        "n_data_ended": result.n_data_ended,
        "cost_model": result.cost_model,
        "exit_policy": result.exit_policy,
        "frictionless": result.frictionless,
    }
