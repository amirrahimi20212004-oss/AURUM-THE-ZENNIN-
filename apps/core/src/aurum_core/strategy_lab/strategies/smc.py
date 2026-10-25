"""ICT/SMC reconstructions (RECON-FVG-CE, RECON-SILVER-BULLET,
RECON-SMC-CHOCH, RECON-PREMIUM-DISCOUNT).

These concepts are popular and loosely defined. Every definition below
is Aurum's objective version, chosen so that it can be computed at a
bar close with no hindsight; none is ICT's or Trading Strategy Guides'
own rule set.
"""

from __future__ import annotations

import math

import numpy as np

from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.indicators import ema, rolling_max, shift
from aurum_core.strategy_lab.strategies.base import (
    Params,
    SignalSet,
    StrategyContext,
    decision_indices,
    first_per_day,
    register,
)


def fair_value_gaps(
    ctx: StrategyContext, min_gap_atr: float
) -> tuple[np.ndarray, np.ndarray]:
    """Bullish FVG completed at bar i: low[i] > high[i-2]; bearish:
    high[i] < low[i-2]; gap size >= min_gap_atr x ATR(14)."""
    b = ctx.bars
    a = ctx.atr(14)
    h2, l2 = shift(b.high, 2), shift(b.low, 2)
    with np.errstate(invalid="ignore"):
        bull = (b.low > h2) & ((b.low - h2) >= min_gap_atr * a)
        bear = (b.high < l2) & ((l2 - b.high) >= min_gap_atr * a)
    return bull, bear


@register(
    "fvg_ce_entry",
    version="1",
    defaults={
        "min_gap_atr": 0.3,
        "valid_bars": 12,
        "stop_ref": "gap_edge",
        "stop_buffer_atr": 0.2,
        "session": "any",
    },
    grid={"min_gap_atr": [0.2, 0.5], "stop_ref": ["gap_edge", "candle1"]},
    description=(
        "Limit order at the FVG's 50% level (consequent encroachment), valid "
        "valid_bars; stop beyond the far gap edge (gap_edge) or beyond the "
        "first candle of the pattern (candle1), plus a buffer."
    ),
)
def fvg_ce_entry(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    a = ctx.atr(14)
    bull, bear = fair_value_gaps(ctx, float(p["min_gap_atr"]))
    sess = ctx.session_mask(p["session"])
    buf = float(p["stop_buffer_atr"])
    out = SignalSet()
    for i in decision_indices(ctx, bull & sess & np.isfinite(a)):
        ce = 0.5 * (float(b.low[i]) + float(b.high[i - 2]))
        ref = (
            float(b.high[i - 2]) if p["stop_ref"] == "gap_edge" else float(b.low[i - 2])
        )
        out.signals.append(
            Signal(
                i,
                1,
                "limit",
                stop_price=ref - buf * float(a[i]),
                entry_price=ce,
                valid_bars=int(p["valid_bars"]),
                tag="fvg_ce_long",
            )
        )
    for i in decision_indices(ctx, bear & sess & np.isfinite(a)):
        ce = 0.5 * (float(b.high[i]) + float(b.low[i - 2]))
        ref = (
            float(b.low[i - 2]) if p["stop_ref"] == "gap_edge" else float(b.high[i - 2])
        )
        out.signals.append(
            Signal(
                i,
                -1,
                "limit",
                stop_price=ref + buf * float(a[i]),
                entry_price=ce,
                valid_bars=int(p["valid_bars"]),
                tag="fvg_ce_short",
            )
        )
    return out


@register(
    "silver_bullet_recon",
    version="1",
    defaults={
        "window_start": 10 * 60,
        "window_end": 11 * 60,
        "liquidity_from": 8 * 60,
        "min_gap_atr": 0.2,
        "stop_buffer_atr": 0.2,
    },
    grid={"min_gap_atr": [0.1, 0.3]},
    description=(
        "Inside [window_start, window_end) New York time: liquidity = the NY-session "
        "high/low from liquidity_from up to window_start. After a bar trades beyond "
        "it (sweep), the first FVG pointing back inside places a limit at the gap's "
        "near edge, valid to window_end; stop beyond the sweep extreme. One setup "
        "per day."
    ),
)
def silver_bullet_recon(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    a = ctx.atr(14)
    minute = ctx.cal.ny_minute
    date = ctx.cal.ny_date
    weekday = ctx.cal.ny_weekday
    bull_gap, bear_gap = fair_value_gaps(ctx, float(p["min_gap_atr"]))
    tf_min = max(1, b.timeframe_seconds // 60)
    ws, we, lf = int(p["window_start"]), int(p["window_end"]), int(p["liquidity_from"])
    out = SignalSet()
    i = 0
    n = ctx.n
    while i < n:
        d = int(date[i])
        j = i
        while j < n and int(date[j]) == d:
            j += 1
        if int(weekday[i]) < 5:
            day = np.arange(i, j)
            pre = day[(minute[day] >= lf) & (minute[day] < ws)]
            win = day[(minute[day] >= ws) & (minute[day] + tf_min <= we)]
            if len(pre) >= 3 and len(win) >= 3:
                liq_hi = float(b.high[pre].max())
                liq_lo = float(b.low[pre].min())
                swept: int = 0
                extreme = math.nan
                for k in win.tolist():
                    if swept == 0:
                        if b.high[k] > liq_hi:
                            swept, extreme = 1, float(b.high[k])
                        elif b.low[k] < liq_lo:
                            swept, extreme = -1, float(b.low[k])
                        continue
                    extreme = (
                        max(extreme, float(b.high[k]))
                        if swept == 1
                        else min(extreme, float(b.low[k]))
                    )
                    if not ctx.can_decide(k) or not math.isfinite(float(a[k])):
                        continue
                    valid = max(1, (we - int(minute[k]) - tf_min) // tf_min)
                    buf = float(p["stop_buffer_atr"]) * float(a[k])
                    if swept == 1 and bear_gap[k]:
                        out.signals.append(
                            Signal(
                                k,
                                -1,
                                "limit",
                                stop_price=extreme + buf,
                                entry_price=float(b.high[k]),
                                valid_bars=valid,
                                tag="sb_short",
                            )
                        )
                        break
                    if swept == -1 and bull_gap[k]:
                        out.signals.append(
                            Signal(
                                k,
                                1,
                                "limit",
                                stop_price=extreme - buf,
                                entry_price=float(b.low[k]),
                                valid_bars=valid,
                                tag="sb_long",
                            )
                        )
                        break
        i = j
    return out


def confirmed_swings(
    high: np.ndarray, low: np.ndarray, k: int
) -> tuple[np.ndarray, np.ndarray]:
    """Latest and previous *confirmed* swing high/low as known at each bar.

    A swing high at j is confirmed at bar j + k: high[j] is strictly
    above the k bars before it and at least the k bars after it. Before
    bar j + k the bar is not a swing, so the value at bar i never uses
    bars after i. Returns two (2, n) arrays: row 0 latest, row 1 previous.
    """
    n = len(high)

    def side(x: np.ndarray, sign: int) -> np.ndarray:
        y = sign * x
        before = shift(rolling_max(y, k), 1)  # max of j-k .. j-1
        after = np.full(n, np.nan)
        if n > k:
            after[: n - k] = rolling_max(y, k)[k:]  # max of j+1 .. j+k
        with np.errstate(invalid="ignore"):
            is_swing = (y > before) & (y >= after)
        pivots = np.flatnonzero(is_swing)
        confirm_at = pivots + k
        values = x[pivots]
        pos = np.searchsorted(confirm_at, np.arange(n), side="right")
        latest = np.where(
            pos >= 1,
            values[np.clip(pos - 1, 0, None)] if len(values) else np.nan,
            np.nan,
        )
        previous = np.where(
            pos >= 2,
            values[np.clip(pos - 2, 0, None)] if len(values) else np.nan,
            np.nan,
        )
        return np.vstack([latest, previous])

    return side(high, 1), side(low, -1)


@register(
    "smc_choch_recon",
    version="1",
    defaults={"swing_k": 3, "stop_buffer_atr": 0.2, "session": "any"},
    grid={"swing_k": [2, 5]},
    description=(
        "Bullish change of character: the latest confirmed swing low is below the "
        "previous one (downtrend), then a close above the latest confirmed swing "
        "high. Stop below the latest swing low. Mirror for bearish."
    ),
)
def smc_choch_recon(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    a = ctx.atr(14)
    k = int(p["swing_k"])
    highs, lows = ctx.cached(("swings", k), lambda: confirmed_swings(b.high, b.low, k))
    last_hi, prev_hi = highs
    last_lo, prev_lo = lows
    with np.errstate(invalid="ignore"):
        downtrend = last_lo < prev_lo
        uptrend = last_hi > prev_hi
        long_m = downtrend & (b.close > last_hi) & (shift(b.close) <= shift(last_hi))
        short_m = uptrend & (b.close < last_lo) & (shift(b.close) >= shift(last_lo))
    sess = ctx.session_mask(p["session"])
    buf = float(p["stop_buffer_atr"])
    out = SignalSet()
    for i in decision_indices(ctx, long_m & sess & np.isfinite(a)):
        out.signals.append(
            Signal(
                i,
                1,
                "market",
                stop_price=float(last_lo[i] - buf * a[i]),
                tag="choch_long",
            )
        )
    for i in decision_indices(ctx, short_m & sess & np.isfinite(a)):
        out.signals.append(
            Signal(
                i,
                -1,
                "market",
                stop_price=float(last_hi[i] + buf * a[i]),
                tag="choch_short",
            )
        )
    return out


@register(
    "premium_discount_recon",
    version="1",
    defaults={"zone": 0.25, "trend_ema": 200, "stop_buffer_atr": 0.2, "session": "any"},
    grid={"zone": [0.25, 0.382]},
    description=(
        "Prior-day dealing range [PDL, PDH]. In an up-trend (close > EMA(trend_ema)) "
        "a close back above PDL + zone x range from below is a discount long, stop "
        "below PDL; mirror premium short at PDH - zone x range below EMA. One per day."
    ),
)
def premium_discount_recon(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    a = ctx.atr(14)
    pd = ctx.prior_day("ny_17")
    trend = ema(b.close, int(p["trend_ema"]))
    z = float(p["zone"])
    disc = pd.prev_low + z * pd.prev_range
    prem = pd.prev_high - z * pd.prev_range
    long_m = (b.close > disc) & (shift(b.close) <= shift(disc)) & (b.close > trend)
    short_m = (b.close < prem) & (shift(b.close) >= shift(prem)) & (b.close < trend)
    sess = ctx.session_mask(p["session"])
    buf = float(p["stop_buffer_atr"])
    out = SignalSet()
    for i in first_per_day(
        ctx, decision_indices(ctx, long_m & sess & np.isfinite(a)), pd.day
    ):
        out.signals.append(
            Signal(
                i,
                1,
                "market",
                stop_price=float(pd.prev_low[i] - buf * a[i]),
                tag="discount_long",
            )
        )
    for i in first_per_day(
        ctx, decision_indices(ctx, short_m & sess & np.isfinite(a)), pd.day
    ):
        out.signals.append(
            Signal(
                i,
                -1,
                "market",
                stop_price=float(pd.prev_high[i] + buf * a[i]),
                tag="premium_short",
            )
        )
    return out
