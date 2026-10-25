"""Candlestick-pattern reconstructions (RECON-CANDLE-*), with objective
definitions written by Aurum from the standard descriptions (Nison).

Shared vocabulary, per bar: body = |close - open|, range = high - low,
"long" = body >= long_body_atr x ATR(14), "small" = body <= small_frac
x range, a "run" = |close[i-1] - close[i-1-run_bars]| >= run_atr x ATR.
"""

from __future__ import annotations

import numpy as np

from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.indicators import rolling_max, rolling_min, shift
from aurum_core.strategy_lab.strategies.base import (
    Params,
    SignalSet,
    StrategyContext,
    decision_indices,
    register,
)

PATTERNS = (
    "rising_three",
    "falling_three",
    "kicker",
    "belt_hold",
    "three_inside_up",
    "three_inside_down",
    "abandoned_baby",
    "marubozu",
    "spinning_top",
)


def pattern_masks(
    ctx: StrategyContext, p: Params
) -> tuple[np.ndarray, np.ndarray, int]:
    """(long mask, short mask, number of bars in the pattern)."""
    b = ctx.bars
    o, h, low, c = b.open, b.high, b.low, b.close
    a = ctx.atr(14)
    body = np.abs(c - o)
    rng = h - low
    bull = c > o
    bear = c < o
    long_body = body >= float(p["long_body_atr"]) * a
    with np.errstate(invalid="ignore", divide="ignore"):
        small = body <= float(p["small_frac"]) * rng
    run_n = int(p["run_bars"])
    run = shift(c) - shift(c, 1 + run_n)
    down_run = run <= -float(p["run_atr"]) * a
    up_run = run >= float(p["run_atr"]) * a

    def s(x: np.ndarray, k: int = 1) -> np.ndarray:
        out = np.zeros(len(x), dtype=bool)
        out[k:] = x[:-k]
        return out

    name = p["pattern"]
    if name in ("rising_three", "falling_three"):
        hi4, lo4 = shift(h, 4), shift(low, 4)
        inner_hi = shift(rolling_max(h, 3))
        inner_lo = shift(rolling_min(low, 3))
        inner_small = s(small, 1) & s(small, 2) & s(small, 3)
        contained = (inner_hi <= hi4) & (inner_lo >= lo4) & inner_small
        rising = (
            s(long_body, 4)
            & s(bull, 4)
            & contained
            & long_body
            & bull
            & (c > shift(c, 4))
        )
        falling = (
            s(long_body, 4)
            & s(bear, 4)
            & contained
            & long_body
            & bear
            & (c < shift(c, 4))
        )
        return (
            (rising, np.zeros_like(rising), 5)
            if name == "rising_three"
            else (np.zeros_like(falling), falling, 5)
        )
    if name == "kicker":
        long_m = s(bear) & s(long_body) & bull & long_body & (o > shift(o))
        short_m = s(bull) & s(long_body) & bear & long_body & (o < shift(o))
        return long_m, short_m, 2
    if name == "belt_hold":
        with np.errstate(invalid="ignore", divide="ignore"):
            no_lower = (np.minimum(o, c) - low) <= 0.05 * rng
            no_upper = (h - np.maximum(o, c)) <= 0.05 * rng
        return (
            bull & long_body & no_lower & down_run,
            bear & long_body & no_upper & up_run,
            1,
        )
    if name in ("three_inside_up", "three_inside_down"):
        o2, c2 = shift(o, 2), shift(c, 2)
        o1, c1 = shift(o), shift(c)
        inside = (np.maximum(o1, c1) <= np.maximum(o2, c2)) & (
            np.minimum(o1, c1) >= np.minimum(o2, c2)
        )
        up = s(long_body, 2) & s(bear, 2) & s(bull, 1) & inside & bull & (c > o2)
        down = s(long_body, 2) & s(bull, 2) & s(bear, 1) & inside & bear & (c < o2)
        return (
            (up, np.zeros_like(up), 3)
            if name == "three_inside_up"
            else (np.zeros_like(down), down, 3)
        )
    if name == "abandoned_baby":
        with np.errstate(invalid="ignore", divide="ignore"):
            doji1 = s(body <= 0.1 * rng)
        up = (
            s(long_body, 2)
            & s(bear, 2)
            & doji1
            & (shift(h) < shift(low, 2))
            & bull
            & (low > shift(h))
        )
        down = (
            s(long_body, 2)
            & s(bull, 2)
            & doji1
            & (shift(low) > shift(h, 2))
            & bear
            & (h < shift(low))
        )
        return up, down, 3
    if name == "marubozu":
        with np.errstate(invalid="ignore", divide="ignore"):
            full = body >= 0.9 * rng
        return bull & full & long_body, bear & full & long_body, 1
    if name == "spinning_top":
        with np.errstate(invalid="ignore", divide="ignore"):
            upper = (h - np.maximum(o, c)) >= 0.3 * rng
            lower = (np.minimum(o, c) - low) >= 0.3 * rng
        top = small & upper & lower & (rng > 0)
        # Indecision after a run, traded as a reversal against the run.
        return top & down_run, top & up_run, 1
    raise ValueError(f"unknown pattern {name!r}")


@register(
    "candle_pattern",
    version="1",
    defaults={
        "pattern": "three_inside_up",
        "long_body_atr": 0.7,
        "small_frac": 0.3,
        "run_bars": 5,
        "run_atr": 1.0,
        "stop_buffer_atr": 0.1,
        "session": "any",
    },
    grid={"pattern": list(PATTERNS), "long_body_atr": [0.7]},
    description=(
        "Completed candlestick pattern; market entry at the next open in the "
        "pattern's implied direction; stop beyond the pattern's extreme."
    ),
)
def candle_pattern(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    long_m, short_m, width = pattern_masks(ctx, p)
    a = ctx.atr(14)
    lows = rolling_min(b.low, width)
    highs = rolling_max(b.high, width)
    sess = ctx.session_mask(p["session"])
    buf = float(p["stop_buffer_atr"])
    out = SignalSet()
    for i in decision_indices(ctx, long_m & sess & np.isfinite(a)):
        out.signals.append(
            Signal(
                i, 1, "market", stop_price=float(lows[i] - buf * a[i]), tag=p["pattern"]
            )
        )
    for i in decision_indices(ctx, short_m & sess & np.isfinite(a)):
        out.signals.append(
            Signal(
                i,
                -1,
                "market",
                stop_price=float(highs[i] + buf * a[i]),
                tag=p["pattern"],
            )
        )
    return out
