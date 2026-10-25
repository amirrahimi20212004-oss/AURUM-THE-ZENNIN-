"""Momentum-family generators (RASCHKE-B, QUANT-03/04/10/11, I5-A,
I5-C bull flag, LAB-MOMENTUM-PULLBACK)."""

from __future__ import annotations

import math

import numpy as np

from aurum_core.strategy_lab.data.sessions import SESSIONS, session_dates
from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.indicators import (
    crossed_above,
    crossed_below,
    efficiency_ratio,
    roc,
    rolling_max,
    rolling_min,
    shift,
    sma,
)
from aurum_core.strategy_lab.strategies.base import (
    Params,
    SignalSet,
    StrategyContext,
    decision_indices,
    register,
)


@register(
    "raschke_b_momentum",
    version="1",
    defaults={
        "entry_rule": "pullback",
        "osc_fast": 3,
        "osc_slow": 10,
        "osc_signal": 16,
        "roc_period": 2,
        "pullback_bars": 5,
        "stop_atr": 1.5,
        "session": "any",
        "exit_rule": "osc_cross",
        "er_period": 20,
        "er_exit": 0.2,
    },
    grid={
        "entry_rule": ["alignment_cross", "pullback", "acceleration"],
        "exit_rule": ["osc_cross", "er_drop"],
    },
    description=(
        "Directive candidate spec: ROC(2), osc = SMA(3) - SMA(10), signal = SMA(16) "
        "of osc. alignment_cross: osc crosses above signal with osc > 0 and ROC(2) > 0. "
        "pullback: osc > 0 trend, osc dipped below signal within pullback_bars, now "
        "crosses back above with ROC(2) > 0. acceleration: ROC(2) rising two bars "
        "running with osc > signal. Exits (with signal_exit): osc_cross = osc crosses "
        "back through signal; er_drop = efficiency ratio falls below er_exit."
    ),
    supports_signal_exit=True,
)
def raschke_b_momentum(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    c = b.close
    osc = sma(c, int(p["osc_fast"])) - sma(c, int(p["osc_slow"]))
    sig = _sma_from_first_finite(osc, int(p["osc_signal"]))
    r = roc(c, int(p["roc_period"]))
    a = ctx.atr(14)
    session = ctx.session_mask(p["session"])
    up_cross = crossed_above(osc, sig)
    down_cross = crossed_below(osc, sig)
    rule = p["entry_rule"]
    k = int(p["pullback_bars"])
    if rule == "alignment_cross":
        long_m = up_cross & (osc > 0) & (r > 0)
        short_m = down_cross & (osc < 0) & (r < 0)
    elif rule == "pullback":
        dipped = shift(rolling_max((osc < sig).astype(np.float64), k)) > 0
        popped = shift(rolling_max((osc > sig).astype(np.float64), k)) > 0
        long_m = up_cross & (osc > 0) & (r > 0) & dipped
        short_m = down_cross & (osc < 0) & (r < 0) & popped
    elif rule == "acceleration":
        rising = (r > shift(r)) & (shift(r) > shift(r, 2))
        falling = (r < shift(r)) & (shift(r) < shift(r, 2))
        long_m = rising & (osc > sig) & (r > 0) & ~shift_bool(rising)
        short_m = falling & (osc < sig) & (r < 0) & ~shift_bool(falling)
    else:
        raise ValueError(f"unknown entry_rule {rule!r}")
    stop_k = float(p["stop_atr"])
    out = SignalSet()
    for i in decision_indices(ctx, long_m & session & np.isfinite(a)):
        out.signals.append(
            Signal(
                i, 1, "market", stop_price=float(c[i] - stop_k * a[i]), tag=f"rb_{rule}"
            )
        )
    for i in decision_indices(ctx, short_m & session & np.isfinite(a)):
        out.signals.append(
            Signal(
                i,
                -1,
                "market",
                stop_price=float(c[i] + stop_k * a[i]),
                tag=f"rb_{rule}",
            )
        )
    if p["exit_rule"] == "osc_cross":
        out.exit_long, out.exit_short = down_cross, up_cross
    elif p["exit_rule"] == "er_drop":
        er = efficiency_ratio(c, int(p["er_period"]))
        drop = np.nan_to_num(er, nan=1.0) < float(p["er_exit"])
        out.exit_long, out.exit_short = drop, drop
    else:
        raise ValueError(f"unknown exit_rule {p['exit_rule']!r}")
    return out


def shift_bool(x: np.ndarray) -> np.ndarray:
    out = np.zeros(len(x), dtype=bool)
    out[1:] = x[:-1]
    return out


def _sma_from_first_finite(x: np.ndarray, period: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    finite = np.flatnonzero(np.isfinite(x))
    if len(finite):
        start = int(finite[0])
        out[start:] = sma(x[start:], period)
    return out


@register(
    "ts_momentum",
    version="1",
    defaults={
        "lookback": 12,
        "threshold_atr": 1.0,
        "stop_atr": 1.5,
        "accelerating": False,
        "session": "any",
        "step": 1,
    },
    grid={"lookback": [6, 12, 24], "threshold_atr": [0.5, 1.5]},
    description=(
        "Enter in the sign of the k-bar close change when |change| >= threshold x "
        "ATR(14); optional acceleration (|change| larger than the previous k-bar "
        "change). Decisions every `step` bars."
    ),
)
def ts_momentum(ctx: StrategyContext, p: Params) -> SignalSet:
    return _ts_directional(ctx, p, sign=1, tag="tsmom")


@register(
    "ts_reversal",
    version="1",
    defaults={
        "lookback": 12,
        "threshold_atr": 2.0,
        "stop_atr": 1.5,
        "accelerating": False,
        "session": "any",
        "step": 1,
    },
    grid={"lookback": [3, 12], "threshold_atr": [1.5, 3.0]},
    description="Fade the k-bar close change when |change| >= threshold x ATR(14).",
)
def ts_reversal(ctx: StrategyContext, p: Params) -> SignalSet:
    return _ts_directional(ctx, p, sign=-1, tag="tsrev")


def _ts_directional(
    ctx: StrategyContext, p: Params, *, sign: int, tag: str
) -> SignalSet:
    c = ctx.bars.close
    k = int(p["lookback"])
    a = ctx.atr(14)
    change = c - shift(c, k)
    prev_change = shift(change, k)
    big = np.abs(change) >= float(p["threshold_atr"]) * a
    if p["accelerating"]:
        big &= np.abs(change) > np.abs(prev_change)
    session = ctx.session_mask(p["session"])
    step = max(1, int(p["step"]))
    on_step = (np.arange(ctx.n) % step) == 0
    mask = big & session & on_step & np.isfinite(a) & np.isfinite(change)
    out = SignalSet()
    stop_k = float(p["stop_atr"])
    for i in decision_indices(ctx, mask):
        d = sign * (1 if change[i] > 0 else -1)
        out.signals.append(
            Signal(i, d, "market", stop_price=float(c[i] - d * stop_k * a[i]), tag=tag)
        )
    return out


@register(
    "intraday_momentum_gao",
    version="1",
    defaults={
        "first_minutes": 30,
        "entry_minute": 15 * 60 + 30,
        "stop_atr": 5.0,
        "min_abs_return": 0.0,
    },
    grid={"min_abs_return": [0.0, 0.002]},
    description=(
        "QUANT-11: return from the prior cash close to 10:00 New York (first "
        "first_minutes of the cash session); at entry_minute (15:30 NY) enter in its "
        "sign, exit at the cash close (use ExitPolicy session_close='ny_cash'). The "
        "stop is a wide notional (stop_atr x ATR) used to define R; the source rule "
        "has none."
    ),
)
def intraday_momentum_gao(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    window = SESSIONS["ny_cash"]
    minute = ctx.cal.ny_minute
    dates = session_dates(ctx.cal, "ny_cash")
    tf_min = max(1, b.timeframe_seconds // 60)
    in_cash = ctx.session_mask("ny_cash")
    close_end = minute + tf_min  # bar close minute
    a = ctx.atr(14)
    first_end = window.start_minute + int(p["first_minutes"])
    out = SignalSet()
    last_close_by_date: dict[int, float] = {}
    first_close: dict[int, float] = {}
    for i in np.flatnonzero(in_cash).tolist():
        d = int(dates[i])
        if int(close_end[i]) == first_end:
            first_close[d] = float(b.close[i])
        last_close_by_date[d] = float(b.close[i])
        if int(close_end[i]) == int(p["entry_minute"]) and d in first_close:
            prior_dates = [x for x in last_close_by_date if x < d]
            if not prior_dates:
                continue
            prior_close = last_close_by_date[max(prior_dates)]
            ret = first_close[d] / prior_close - 1.0
            if (
                abs(ret) <= float(p["min_abs_return"])
                or ret == 0
                or not math.isfinite(float(a[i]))
            ):
                continue
            if not ctx.can_decide(i):
                continue
            s = 1 if ret > 0 else -1
            out.signals.append(
                Signal(
                    i,
                    s,
                    "market",
                    stop_price=float(b.close[i] - s * float(p["stop_atr"]) * a[i]),
                    tag="gao_last_half_hour",
                )
            )
    return out


@register(
    "momentum_pullback",
    version="1",
    defaults={"run_bars": 10, "run_atr": 2.0, "session": "any"},
    grid={"run_bars": [5, 10], "run_atr": [1.5, 3.0]},
    description=(
        "LAB-MOMENTUM-PULLBACK: after a run of >= run_atr x ATR over run_bars ending "
        "at bar i-1's prior bar, bar i-1 closes down and bar i closes above bar i-1's "
        "high; long at next open, stop at the pullback low. Mirror for shorts."
    ),
)
def momentum_pullback(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    a = ctx.atr(14)
    n = int(p["run_bars"])
    run = shift(b.close, 2) - shift(b.close, 2 + n)
    prev_down = shift(b.close) < shift(b.open)
    prev_up = shift(b.close) > shift(b.open)
    session = ctx.session_mask(p["session"])
    long_m = (
        (run >= float(p["run_atr"]) * a)
        & prev_down
        & (b.close > shift(b.high))
        & session
    )
    short_m = (
        (run <= -float(p["run_atr"]) * a) & prev_up & (b.close < shift(b.low)) & session
    )
    out = SignalSet()
    for i in decision_indices(ctx, long_m):
        out.signals.append(
            Signal(
                i,
                1,
                "market",
                stop_price=float(min(b.low[i], b.low[i - 1])),
                tag="mpb_long",
            )
        )
    for i in decision_indices(ctx, short_m):
        out.signals.append(
            Signal(
                i,
                -1,
                "market",
                stop_price=float(max(b.high[i], b.high[i - 1])),
                tag="mpb_short",
            )
        )
    return out


@register(
    "bull_flag",
    version="1",
    defaults={
        "pole_bars": 8,
        "pole_atr": 3.0,
        "flag_bars": 6,
        "flag_frac": 0.5,
        "max_retrace": 0.5,
        "session": "any",
    },
    grid={"pole_atr": [2.0, 3.0], "flag_bars": [4, 8]},
    description=(
        "I5-C objective bull flag. Pole: bars [i-F-P, i-F-1] where close at pole end "
        "minus open at pole start >= pole_atr x ATR. Flag: bars [i-F, i-1] with range "
        "<= flag_frac x pole height, retracement from the pole top <= max_retrace x "
        "pole height, and no high above the pole top. Breakout: bar i closes above "
        "the flag high; long at next open; stop = flag low; signal target = entry + "
        "pole height (measured move). Invalidated implicitly: a close below the flag "
        "low breaks the flag-range condition."
    ),
)
def bull_flag(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    a = ctx.atr(14)
    pole_n, flag_n = int(p["pole_bars"]), int(p["flag_bars"])
    flag_hi = shift(rolling_max(b.high, flag_n))
    flag_lo = shift(rolling_min(b.low, flag_n))
    pole_top = shift(rolling_max(b.high, pole_n), flag_n + 1)
    pole_bottom = shift(rolling_min(b.low, pole_n), flag_n + 1)
    pole_rise = shift(b.close, flag_n + 1) - shift(b.open, flag_n + pole_n)
    height = pole_top - pole_bottom
    session = ctx.session_mask(p["session"])
    with np.errstate(invalid="ignore"):
        cond = (
            (pole_rise >= float(p["pole_atr"]) * a)
            & ((flag_hi - flag_lo) <= float(p["flag_frac"]) * height)
            & ((pole_top - flag_lo) <= float(p["max_retrace"]) * height)
            & (flag_hi <= pole_top)
            & (b.close > flag_hi)
            & session
        )
    out = SignalSet()
    for i in decision_indices(ctx, cond):
        entry_ref = float(b.close[i])
        out.signals.append(
            Signal(
                i,
                1,
                "market",
                stop_price=float(flag_lo[i]),
                target_price=entry_ref + float(height[i]),
                tag="bull_flag",
            )
        )
    return out


@register(
    "lead_lag",
    version="1",
    defaults={
        "leader": "leader",
        "lookback": 6,
        "threshold_sd": 1.5,
        "sign": -1,
        "stop_atr": 1.5,
        "zscore_window": 500,
    },
    grid={"lookback": [3, 6, 12], "sign": [-1, 1]},
    description=(
        "QUANT-10: when the leader's k-bar log return (aligned on the primary's bar "
        "times, no forward fill) is beyond threshold_sd rolling standard deviations, "
        "trade the primary in direction sign x sign(leader return). sign=-1 for a "
        "dollar leader and a gold primary (inverse relation hypothesised, not assumed)."
    ),
    requires_aux=("leader",),
)
def lead_lag(ctx: StrategyContext, p: Params) -> SignalSet:
    leader = ctx.aligned_aux(p["leader"])
    k = int(p["lookback"])
    lr = np.log(leader) - np.log(shift(leader, k))
    sd = _rolling_nan_std(lr, int(p["zscore_window"]))
    a = ctx.atr(14)
    c = ctx.bars.close
    with np.errstate(invalid="ignore", divide="ignore"):
        z = lr / sd
    big = np.abs(np.nan_to_num(z, nan=0.0)) >= float(p["threshold_sd"])
    mask = big & np.isfinite(a)
    out = SignalSet()
    for i in decision_indices(ctx, mask):
        d = int(p["sign"]) * (1 if z[i] > 0 else -1)
        out.signals.append(
            Signal(
                i,
                d,
                "market",
                stop_price=float(c[i] - d * float(p["stop_atr"]) * a[i]),
                tag="leadlag",
            )
        )
    return out


def _rolling_nan_std(x: np.ndarray, window: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    finite = np.isfinite(x)
    xs = np.where(finite, x, 0.0)
    c1 = np.cumsum(xs)
    c2 = np.cumsum(xs * xs)
    cn = np.cumsum(finite.astype(np.float64))
    for arr in (c1, c2, cn):
        arr[window:] = arr[window:] - arr[:-window].copy()
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = c1 / cn
        var = c2 / cn - mean * mean
    ok = cn >= max(30, window // 4)
    out[ok] = np.sqrt(np.maximum(var[ok], 0.0))
    return out
