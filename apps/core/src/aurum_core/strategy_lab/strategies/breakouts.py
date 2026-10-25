"""Breakout-family generators (RASCHKE-A, RECON-NQ-ORB, I5-B, I5-D,
LAB-VOL-BREAKOUT, LAB-VOLUME-BREAKOUT, RECON-DONCHIAN-CHANNEL)."""

from __future__ import annotations

import math

import numpy as np

from aurum_core.strategy_lab.data.sessions import SESSIONS, session_dates
from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.indicators import (
    realised_vol,
    rolling_max,
    rolling_min,
    shift,
)
from aurum_core.strategy_lab.strategies.base import (
    Params,
    SignalSet,
    StrategyContext,
    decision_indices,
    first_per_day,
    register,
)

VOL_FILTERS = ("none", "atr", "realised_vol", "range_expansion", "relative_volume")


def volatility_filter(
    ctx: StrategyContext, kind: str, threshold: float, boundary: str = "ny_17"
) -> np.ndarray:
    """Boolean mask: the decision-bar volatility condition holds.

    * `atr` — ATR(14) / ATR(100) >= threshold (short-term expansion)
    * `realised_vol` — RV(20) / RV(200) >= threshold
    * `range_expansion` — prior day's range / prior-day ATR(14) >= threshold
    * `relative_volume` — bar volume / same-minute median of the previous
      20 days >= threshold (real exchange volume only)
    """
    n = ctx.n
    if kind == "none":
        return np.ones(n, dtype=bool)
    with np.errstate(divide="ignore", invalid="ignore"):
        if kind == "atr":
            ratio = ctx.atr(14) / ctx.atr(100)
        elif kind == "realised_vol":
            close = ctx.bars.close
            ratio = ctx.cached(
                ("rv", 20), lambda: realised_vol(close, 20)
            ) / ctx.cached(("rv", 200), lambda: realised_vol(close, 200))
        elif kind == "range_expansion":
            pd = ctx.prior_day(boundary)  # type: ignore[arg-type]
            ratio = pd.prev_range / pd.daily_atr
        elif kind == "relative_volume":
            if not ctx.bars.has_real_volume:
                raise ValueError("relative_volume filter needs real exchange volume")
            ratio = ctx.tod_relative_volume(20)
        else:
            raise ValueError(f"unknown volatility filter {kind!r}")
    return np.asarray(np.nan_to_num(ratio, nan=-math.inf) >= threshold, dtype=bool)


@register(
    "prev_day_level",
    version="1",
    defaults={
        "mode": "breakout",
        "side": "high",
        "entry_mode": "stop",
        "day_boundary": "ny_17",
        "session": "any",
        "vol_filter": "none",
        "vol_threshold": 1.0,
        "stop_atr": 1.0,
        "atr_period": 14,
        "buffer_ticks": 1,
        "max_bars_outside": 6,
    },
    grid={
        "side": ["high", "low"],
        "vol_filter": list(VOL_FILTERS[:4]),
        "session": ["any", "london", "new_york"],
    },
    description=(
        "Previous-day high/low. breakout: stop entry through the level resting "
        "from the day's first bar (or a close beyond it with entry_mode=close). "
        "failed_reversal: after trading beyond the level, a close back inside "
        "within max_bars_outside bars; enter back inside at the next open."
    ),
)
def prev_day_level(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    pd = ctx.prior_day(p["day_boundary"])
    a = ctx.atr(int(p["atr_period"]))
    tick = ctx.tick() * int(p["buffer_ticks"])
    session = ctx.session_mask(p["session"])
    vfilter = volatility_filter(
        ctx, p["vol_filter"], float(p["vol_threshold"]), p["day_boundary"]
    )
    sides = {"high": [1], "low": [-1], "both": [1, -1]}[p["side"]]
    out = SignalSet()
    if p["mode"] == "breakout" and p["entry_mode"] == "stop":
        if p["side"] == "both":
            raise ValueError(
                "resting stop entries on both sides need separate experiments"
            )
        s = sides[0]
        level = pd.prev_high if s == 1 else pd.prev_low
        # Order placed at the close of the day's first in-session bar,
        # resting until the day ends (valid_bars counted in bars).
        start_mask = session & vfilter & np.isfinite(level) & np.isfinite(a)
        candidates = first_per_day(ctx, decision_indices(ctx, start_mask), pd.day)
        day_end = ctx.day_end(p["day_boundary"])
        for i in candidates:
            if s == 1 and b.close[i] >= level[i]:
                continue  # already through: not a breakout from below
            if s == -1 and b.close[i] <= level[i]:
                continue
            entry = float(level[i]) + s * tick
            out.signals.append(
                Signal(
                    decision_index=i,
                    direction=s,
                    entry_type="stop",
                    entry_price=entry,
                    stop_price=entry - s * float(p["stop_atr"]) * float(a[i]),
                    valid_bars=ctx.valid_bars_until(i, int(day_end[i])),
                    tag=f"pd_{p['side']}_breakout",
                )
            )
        return out
    for s in sides:
        level = pd.prev_high if s == 1 else pd.prev_low
        if p["mode"] == "breakout":
            beyond = (s * (b.close - level) > 0) & (s * (shift(b.close) - level) <= 0)
            mask = beyond & session & vfilter & np.isfinite(a)
            for i in first_per_day(ctx, decision_indices(ctx, mask), pd.day):
                out.signals.append(
                    Signal(
                        decision_index=i,
                        direction=s,
                        entry_type="market",
                        stop_price=float(b.close[i])
                        - s * float(p["stop_atr"]) * float(a[i]),
                        tag=f"pd_{'high' if s == 1 else 'low'}_close_breakout",
                    )
                )
        elif p["mode"] == "failed_reversal":
            k = int(p["max_bars_outside"])
            excursion = (b.high > level) if s == 1 else (b.low < level)
            back_inside = (b.close < level) if s == 1 else (b.close > level)
            recent = rolling_max(excursion.astype(np.float64), k) > 0
            mask = back_inside & recent & session & vfilter & np.isfinite(a)
            extreme = rolling_max(b.high, k) if s == 1 else rolling_min(b.low, k)
            for i in first_per_day(ctx, decision_indices(ctx, mask), pd.day):
                stop = float(extreme[i]) + s * (tick + 0.1 * float(a[i]))
                out.signals.append(
                    Signal(
                        decision_index=i,
                        direction=-s,
                        entry_type="market",
                        stop_price=stop,
                        tag=f"pd_{'high' if s == 1 else 'low'}_failed_reversal",
                    )
                )
        else:
            raise ValueError(f"unknown mode {p['mode']!r}")
    return out


def _session_open_indices(
    ctx: StrategyContext, session: str
) -> tuple[np.ndarray, np.ndarray]:
    """(first bar index of each session occurrence, its session date)."""
    mask = ctx.session_mask(session)
    dates = session_dates(ctx.cal, session)
    starts = np.flatnonzero(mask & ~np.r_[False, mask[:-1] & (dates[1:] == dates[:-1])])
    return starts, dates[starts]


@register(
    "opening_range_breakout",
    version="1",
    defaults={
        "session": "ny_cash",
        "range_minutes": 5,
        "valid_minutes": 120,
        "min_range_atr": 0.0,
        "max_range_atr": 1e9,
        "volume_threshold": 0.0,
        "buffer_ticks": 1,
        "sides": "both",
    },
    grid={"range_minutes": [5, 15, 30], "valid_minutes": [60, 390]},
    description=(
        "Opening-range breakout. Range = high/low of the bars inside the first "
        "range_minutes of the session (RECON-NQ-ORB: 5 minutes from 09:30 New York). "
        "OCO stop entries at range high + tick / low - tick; stop at the opposite "
        "side; candle-size filter in units of prior-day ATR."
    ),
)
def opening_range_breakout(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    window = SESSIONS[p["session"]]
    minute = (
        ctx.cal.ny_minute if window.zone.endswith("New_York") else ctx.cal.london_minute
    )
    starts, _ = _session_open_indices(ctx, p["session"])
    pd = ctx.prior_day("ny_17")
    tick = ctx.tick() * int(p["buffer_ticks"])
    tf_minutes = max(1, b.timeframe_seconds // 60)
    if int(p["range_minutes"]) % tf_minutes:
        raise ValueError("range_minutes must be a multiple of the bar timeframe")
    rel_vol = ctx.tod_relative_volume(20) if float(p["volume_threshold"]) > 0 else None
    out = SignalSet()
    end_minute = window.start_minute + int(p["range_minutes"])
    for start in starts.tolist():
        if int(minute[start]) != window.start_minute:
            continue  # session opened with a missing first bar: no clean range
        stop_idx = start
        while (
            stop_idx + 1 < ctx.n
            and int(minute[stop_idx + 1]) < end_minute
            and (ctx.cal.ny_date[stop_idx + 1] == ctx.cal.ny_date[start])
        ):
            stop_idx += 1
        expected = int(p["range_minutes"]) // tf_minutes
        if stop_idx - start + 1 != expected:
            continue  # incomplete opening range: skip rather than guess
        decision = stop_idx
        if not ctx.can_decide(decision):
            continue
        hi = float(b.high[start : stop_idx + 1].max())
        lo = float(b.low[start : stop_idx + 1].min())
        datr = float(pd.daily_atr[decision])
        if not math.isfinite(datr) or datr <= 0:
            continue
        size = (hi - lo) / datr
        if not (float(p["min_range_atr"]) <= size <= float(p["max_range_atr"])):
            continue
        if rel_vol is not None:
            rv = rel_vol[start : stop_idx + 1]
            if not np.isfinite(rv).all() or float(np.mean(rv)) < float(
                p["volume_threshold"]
            ):
                continue
        valid = max(1, (int(p["valid_minutes"]) * 60) // b.timeframe_seconds)
        group = f"orb{decision}"
        if p["sides"] in ("both", "long"):
            out.signals.append(
                Signal(
                    decision,
                    1,
                    "stop",
                    stop_price=lo - tick,
                    entry_price=hi + tick,
                    valid_bars=valid,
                    tag="orb_long",
                    oco_group=group,
                )
            )
        if p["sides"] in ("both", "short"):
            out.signals.append(
                Signal(
                    decision,
                    -1,
                    "stop",
                    stop_price=hi + tick,
                    entry_price=lo - tick,
                    valid_bars=valid,
                    tag="orb_short",
                    oco_group=group,
                )
            )
    return out


@register(
    "session_range_breakout",
    version="1",
    defaults={
        "range_session": "asia",
        "trade_session": "london",
        "buffer_ticks": 1,
        "stop": "opposite",
    },
    grid={"range_session": ["asia"], "trade_session": ["london", "new_york"]},
    description=(
        "Range of a completed reference session (default Asia) broken during the "
        "next session; OCO stop entries valid until the trade session ends."
    ),
)
def session_range_breakout(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    rmask = ctx.session_mask(p["range_session"])
    rdates = session_dates(ctx.cal, p["range_session"])
    tick = ctx.tick() * int(p["buffer_ticks"])
    out = SignalSet()
    t_starts, t_dates = _session_open_indices(ctx, p["trade_session"])
    for start, tdate in zip(t_starts.tolist(), t_dates.tolist(), strict=True):
        in_range = np.flatnonzero(rmask[:start] & (rdates[:start] == tdate))
        if len(in_range) < 3:
            continue
        hi = float(b.high[in_range].max())
        lo = float(b.low[in_range].min())
        decision = start - 1
        if not ctx.can_decide(decision) or hi <= lo:
            continue
        valid = ctx.valid_bars_until(
            decision, int(ctx.session_end(p["trade_session"])[start])
        )
        group = f"srb{decision}"
        out.signals.append(
            Signal(
                decision,
                1,
                "stop",
                stop_price=lo - tick,
                entry_price=hi + tick,
                valid_bars=valid,
                tag="srb_long",
                oco_group=group,
            )
        )
        out.signals.append(
            Signal(
                decision,
                -1,
                "stop",
                stop_price=hi + tick,
                entry_price=lo - tick,
                valid_bars=valid,
                tag="srb_short",
                oco_group=group,
            )
        )
    return out


@register(
    "volatility_breakout",
    version="1",
    defaults={"session": "ny_cash", "k": 0.5, "stop_k": 0.5},
    grid={"k": [0.25, 0.5, 1.0]},
    description=(
        "OCO stop entries at session open +/- k x prior-day ATR(14), stop at the "
        "open -/+ stop_k x ATR; valid for the session."
    ),
)
def volatility_breakout(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    pd = ctx.prior_day("ny_17")
    starts, dates = _session_open_indices(ctx, p["session"])
    out = SignalSet()
    for start, _date in zip(starts.tolist(), dates.tolist(), strict=True):
        decision = start
        datr = float(pd.daily_atr[decision])
        if not ctx.can_decide(decision) or not math.isfinite(datr):
            continue
        ref = float(b.open[start])
        valid = ctx.valid_bars_until(
            decision, int(ctx.session_end(p["session"])[start])
        )
        group = f"vb{decision}"
        k, sk = float(p["k"]) * datr, float(p["stop_k"]) * datr
        out.signals.append(
            Signal(
                decision,
                1,
                "stop",
                stop_price=ref - sk,
                entry_price=ref + k,
                valid_bars=valid,
                tag="vb_long",
                oco_group=group,
            )
        )
        out.signals.append(
            Signal(
                decision,
                -1,
                "stop",
                stop_price=ref + sk,
                entry_price=ref - k,
                valid_bars=valid,
                tag="vb_short",
                oco_group=group,
            )
        )
    return out


@register(
    "volume_confirmed_breakout",
    version="1",
    defaults={
        "lookback": 20,
        "volume_threshold": 2.0,
        "session": "any",
        "stop": "range",
    },
    grid={"lookback": [20, 60], "volume_threshold": [1.5, 2.5]},
    description=(
        "Close above the prior `lookback`-bar high (below the low) on a bar whose "
        "volume is >= threshold x its time-of-day median; market at next open; "
        "stop at the opposite side of the range."
    ),
    requires_real_volume=True,
)
def volume_confirmed_breakout(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    if not b.has_real_volume:
        raise ValueError("volume_confirmed_breakout needs real exchange volume")
    n = int(p["lookback"])
    hi = shift(rolling_max(b.high, n))
    lo = shift(rolling_min(b.low, n))
    rv = ctx.tod_relative_volume(20)
    ok = np.nan_to_num(rv, nan=0.0) >= float(p["volume_threshold"])
    session = ctx.session_mask(p["session"])
    out = SignalSet()
    up = (b.close > hi) & ok & session
    down = (b.close < lo) & ok & session
    for i in decision_indices(ctx, up):
        out.signals.append(
            Signal(i, 1, "market", stop_price=float(lo[i]), tag="vcb_long")
        )
    for i in decision_indices(ctx, down):
        out.signals.append(
            Signal(i, -1, "market", stop_price=float(hi[i]), tag="vcb_short")
        )
    return out


@register(
    "donchian_channel",
    version="1",
    defaults={"lookback": 20, "stop_atr": 2.0, "session": "any"},
    grid={"lookback": [20, 55]},
    description="Close beyond the prior N-bar high/low (RECON-DONCHIAN-CHANNEL).",
)
def donchian_channel(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    n = int(p["lookback"])
    hi = shift(rolling_max(b.high, n))
    lo = shift(rolling_min(b.low, n))
    a = ctx.atr(14)
    session = ctx.session_mask(p["session"])
    up = (b.close > hi) & (shift(b.close) <= shift(hi)) & session & np.isfinite(a)
    down = (b.close < lo) & (shift(b.close) >= shift(lo)) & session & np.isfinite(a)
    out = SignalSet()
    k = float(p["stop_atr"])
    for i in decision_indices(ctx, up):
        out.signals.append(
            Signal(
                i, 1, "market", stop_price=float(b.close[i] - k * a[i]), tag="dc_long"
            )
        )
    for i in decision_indices(ctx, down):
        out.signals.append(
            Signal(
                i, -1, "market", stop_price=float(b.close[i] + k * a[i]), tag="dc_short"
            )
        )
    return out


@register(
    "opening_gap",
    version="1",
    defaults={
        "session": "ny_cash",
        "mode": "continuation",
        "min_gap_atr": 0.25,
        "max_gap_atr": 3.0,
        "volume_threshold": 0.0,
        "valid_bars": 6,
    },
    grid={"mode": ["continuation", "fill", "rejection"], "min_gap_atr": [0.25, 0.75]},
    description=(
        "Gap = session's first open vs the prior session's last close, in prior-day "
        "ATR units. continuation: stop entry through the first bar's extreme in the "
        "gap direction. fill: fade at the first bar's close, target the prior close. "
        "rejection: the first bar closes against the gap; enter against the gap."
    ),
)
def opening_gap(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    pd = ctx.prior_day("ny_17")
    mask = ctx.session_mask(p["session"])
    dates = session_dates(ctx.cal, p["session"])
    starts, sdates = _session_open_indices(ctx, p["session"])
    rel_vol = ctx.tod_relative_volume(20) if float(p["volume_threshold"]) > 0 else None
    out = SignalSet()
    prev_close_by_date: dict[int, float] = {}
    last_in_session = np.flatnonzero(
        mask & np.r_[(dates[1:] != dates[:-1]) | ~mask[1:], True]
    )
    for i in last_in_session.tolist():
        prev_close_by_date[int(dates[i])] = float(b.close[i])
    ordered_dates = sorted(prev_close_by_date)
    for start, date in zip(starts.tolist(), sdates.tolist(), strict=True):
        pos = int(np.searchsorted(ordered_dates, date)) - 1
        if pos < 0:
            continue
        prior = prev_close_by_date[ordered_dates[pos]]
        datr = float(pd.daily_atr[start])
        if not math.isfinite(datr) or datr <= 0:
            continue
        gap = (float(b.open[start]) - prior) / datr
        if not (float(p["min_gap_atr"]) <= abs(gap) <= float(p["max_gap_atr"])):
            continue
        if rel_vol is not None and not (rel_vol[start] >= float(p["volume_threshold"])):
            continue
        g = 1 if gap > 0 else -1
        decision = start
        if not ctx.can_decide(decision):
            continue
        hi, lo, cl, op = (
            float(b.high[start]),
            float(b.low[start]),
            float(b.close[start]),
            float(b.open[start]),
        )
        mode = p["mode"]
        if mode == "continuation":
            entry = hi if g == 1 else lo
            stop = lo if g == 1 else hi
            out.signals.append(
                Signal(
                    decision,
                    g,
                    "stop",
                    stop_price=stop,
                    entry_price=entry,
                    valid_bars=int(p["valid_bars"]),
                    tag="gap_continuation",
                )
            )
        elif mode == "fill":
            stop = hi + 0.5 * datr if g == 1 else lo - 0.5 * datr
            out.signals.append(
                Signal(
                    decision,
                    -g,
                    "market",
                    stop_price=stop,
                    target_price=prior,
                    tag="gap_fill",
                )
            )
        elif mode == "rejection":
            if (cl - op) * g >= 0:
                continue  # first bar did not close against the gap
            stop = hi if g == 1 else lo
            out.signals.append(
                Signal(
                    decision,
                    -g,
                    "market",
                    stop_price=stop,
                    target_price=prior,
                    tag="gap_rejection",
                )
            )
        else:
            raise ValueError(f"unknown gap mode {mode!r}")
    return out
