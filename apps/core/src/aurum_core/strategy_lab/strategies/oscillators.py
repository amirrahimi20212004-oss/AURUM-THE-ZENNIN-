"""Indicator-reconstruction generators (RECON-RSI/BB/STOCH/CCI/MACD/
ICHIMOKU/ADX/ZSCORE/MA-CROSS), FTSE-MON, and FLOW-A/FLOW-B VWAP.

Each RECON generator is Aurum's own rule set for a named indicator
concept. None claims to be the Trading Strategy Guides version (its
pages were not read)."""

from __future__ import annotations

import numpy as np

from aurum_core.strategy_lab.data.sessions import session_dates
from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.indicators import (
    adx,
    bollinger,
    cci,
    crossed_above,
    crossed_below,
    ema,
    ichimoku_cloud,
    macd,
    rolling_max,
    rolling_min,
    rsi,
    session_vwap,
    shift,
    sma,
    stochastic,
    zscore,
)
from aurum_core.strategy_lab.strategies.base import (
    Params,
    SignalSet,
    StrategyContext,
    decision_indices,
    first_per_day,
    register,
)


def _emit(
    ctx: StrategyContext,
    long_mask: np.ndarray,
    short_mask: np.ndarray,
    *,
    stop: str,
    stop_atr: float,
    stop_lookback: int,
    tag: str,
    session: str = "any",
    target_long: np.ndarray | None = None,
    target_short: np.ndarray | None = None,
) -> SignalSet:
    """Market entries at the next open; stop either k x ATR from the
    decision close or beyond the last `stop_lookback` bars' extreme."""
    b = ctx.bars
    a = ctx.atr(14)
    sess = ctx.session_mask(session)
    lows = rolling_min(b.low, stop_lookback)
    highs = rolling_max(b.high, stop_lookback)
    out = SignalSet()
    for s, mask, targets in (
        (1, long_mask, target_long),
        (-1, short_mask, target_short),
    ):
        for i in decision_indices(ctx, mask & sess & np.isfinite(a)):
            if stop == "atr":
                stop_px = float(b.close[i] - s * stop_atr * a[i])
            else:
                extreme = lows[i] if s == 1 else highs[i]
                stop_px = float(extreme - s * 0.1 * a[i])
            tgt = (
                None
                if targets is None or not np.isfinite(targets[i])
                else float(targets[i])
            )
            out.signals.append(
                Signal(i, s, "market", stop_price=stop_px, target_price=tgt, tag=tag)
            )
    return out


_COMMON = {"stop": "atr", "stop_atr": 1.5, "stop_lookback": 5, "session": "any"}


@register(
    "rsi_extreme_reversal",
    version="1",
    defaults={"period": 14, "upper": 80.0, "lower": 20.0, **_COMMON},
    grid={"period": [2, 14], "stop": ["atr", "swing"]},
    description="Short when RSI crosses down through `upper`; long when it crosses up through `lower`.",
)
def rsi_extreme_reversal(ctx: StrategyContext, p: Params) -> SignalSet:
    r = rsi(ctx.bars.close, int(p["period"]))
    up, lo = np.full(ctx.n, float(p["upper"])), np.full(ctx.n, float(p["lower"]))
    return _emit(
        ctx,
        crossed_above(r, lo),
        crossed_below(r, up),
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="rsi_extreme",
        session=p["session"],
    )


@register(
    "bollinger_bounce",
    version="1",
    defaults={"period": 20, "width": 2.0, "target_mid": True, **_COMMON},
    grid={"width": [2.0, 2.5], "target_mid": [True, False]},
    description="Close back inside a band after closing outside it; optional target at the middle band.",
)
def bollinger_bounce(ctx: StrategyContext, p: Params) -> SignalSet:
    c = ctx.bars.close
    lower, mid, upper = bollinger(c, int(p["period"]), float(p["width"]))
    long_m = (c > lower) & (shift(c) <= shift(lower))
    short_m = (c < upper) & (shift(c) >= shift(upper))
    tgt = mid if p["target_mid"] else None
    return _emit(
        ctx,
        long_m,
        short_m,
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="bb_bounce",
        session=p["session"],
        target_long=tgt,
        target_short=tgt,
    )


@register(
    "stochastic_cross",
    version="1",
    defaults={
        "k_period": 14,
        "k_smooth": 3,
        "d_period": 3,
        "upper": 80.0,
        "lower": 20.0,
        **_COMMON,
    },
    grid={"k_period": [5, 14]},
    description="%K crosses %D while below `lower` (long) / above `upper` (short).",
)
def stochastic_cross(ctx: StrategyContext, p: Params) -> SignalSet:
    k, d = stochastic(
        ctx.bars, int(p["k_period"]), int(p["k_smooth"]), int(p["d_period"])
    )
    long_m = crossed_above(k, d) & (shift(k) < float(p["lower"]))
    short_m = crossed_below(k, d) & (shift(k) > float(p["upper"]))
    return _emit(
        ctx,
        long_m,
        short_m,
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="stoch_cross",
        session=p["session"],
    )


@register(
    "cci_extreme",
    version="1",
    defaults={"period": 20, "threshold": 100.0, **_COMMON},
    grid={"threshold": [100.0, 200.0]},
    description="CCI crosses back up through -threshold (long) / down through +threshold (short).",
)
def cci_extreme(ctx: StrategyContext, p: Params) -> SignalSet:
    v = cci(ctx.bars, int(p["period"]))
    t = float(p["threshold"])
    long_m = crossed_above(v, np.full(ctx.n, -t))
    short_m = crossed_below(v, np.full(ctx.n, t))
    return _emit(
        ctx,
        long_m,
        short_m,
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="cci_extreme",
        session=p["session"],
    )


@register(
    "macd_trend",
    version="1",
    defaults={"fast": 12, "slow": 26, "signal": 9, "trend": 200, **_COMMON},
    grid={"trend": [50, 200]},
    description="MACD crosses its signal line in the direction of EMA(trend).",
)
def macd_trend(ctx: StrategyContext, p: Params) -> SignalSet:
    c = ctx.bars.close
    line, sig = macd(c, int(p["fast"]), int(p["slow"]), int(p["signal"]))
    trend = ema(c, int(p["trend"]))
    long_m = crossed_above(line, sig) & (c > trend)
    short_m = crossed_below(line, sig) & (c < trend)
    return _emit(
        ctx,
        long_m,
        short_m,
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="macd_trend",
        session=p["session"],
    )


@register(
    "ichimoku_cloud",
    version="1",
    defaults={"tenkan": 9, "kijun": 26, "senkou_b": 52, "displacement": 26, **_COMMON},
    grid={"stop": ["atr", "swing"]},
    description="Close crosses above the top (below the bottom) of the cloud as displayed at that bar.",
)
def ichimoku_cloud_gen(ctx: StrategyContext, p: Params) -> SignalSet:
    c = ctx.bars.close
    a, bspan = ichimoku_cloud(
        ctx.bars,
        int(p["tenkan"]),
        int(p["kijun"]),
        int(p["senkou_b"]),
        int(p["displacement"]),
    )
    top, bottom = np.fmax(a, bspan), np.fmin(a, bspan)
    long_m = (c > top) & (shift(c) <= shift(top))
    short_m = (c < bottom) & (shift(c) >= shift(bottom))
    return _emit(
        ctx,
        long_m,
        short_m,
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="ichimoku",
        session=p["session"],
    )


@register(
    "adx_trend",
    version="1",
    defaults={"period": 14, "threshold": 25.0, **_COMMON},
    grid={"threshold": [20.0, 30.0]},
    description="+DI/-DI cross taken only while ADX > threshold.",
)
def adx_trend(ctx: StrategyContext, p: Params) -> SignalSet:
    plus, minus, strength = adx(ctx.bars, int(p["period"]))
    strong = np.nan_to_num(strength, nan=0.0) > float(p["threshold"])
    return _emit(
        ctx,
        crossed_above(plus, minus) & strong,
        crossed_below(plus, minus) & strong,
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="adx_trend",
        session=p["session"],
    )


@register(
    "zscore_mean_reversion",
    version="1",
    defaults={"period": 50, "threshold": 2.0, **_COMMON},
    grid={"period": [20, 100], "threshold": [2.0, 3.0]},
    description="Long when z < -threshold and the bar closes up; short mirror; target the rolling mean.",
)
def zscore_mean_reversion(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    z = zscore(b.close, int(p["period"]))
    t = float(p["threshold"])
    mean = sma(b.close, int(p["period"]))
    long_m = (z < -t) & (b.close > b.open)
    short_m = (z > t) & (b.close < b.open)
    return _emit(
        ctx,
        long_m,
        short_m,
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="zscore_mr",
        session=p["session"],
        target_long=mean,
        target_short=mean,
    )


@register(
    "ma_crossover",
    version="1",
    defaults={"fast": 20, "slow": 50, **_COMMON},
    grid={"fast": [10, 20], "slow": [50, 200]},
    description="EMA(fast) crosses EMA(slow).",
)
def ma_crossover(ctx: StrategyContext, p: Params) -> SignalSet:
    c = ctx.bars.close
    f, s = ema(c, int(p["fast"])), ema(c, int(p["slow"]))
    return _emit(
        ctx,
        crossed_above(f, s),
        crossed_below(f, s),
        stop=p["stop"],
        stop_atr=float(p["stop_atr"]),
        stop_lookback=int(p["stop_lookback"]),
        tag="ma_cross",
        session=p["session"],
    )


@register(
    "ftse_monday_reversal",
    version="1",
    defaults={
        "weekday": 0,
        "rsi_period": 14,
        "rsi_threshold": 40.0,
        "ma_period": 40,
        "filters": "both",
        "atr_period": 14,
        "entry_atr": 0.25,
        "stop_atr": 1.0,
        "valid_bars": 4,
        "session": "ftse_cash",
    },
    grid={
        "weekday": [0, -1],
        "rsi_threshold": [40.0, 35.0],
        "filters": ["both", "rsi_only", "ma_only"],
    },
    description=(
        "FTSE-MON (hourly bars): on `weekday` (0=Monday, -1=any weekday), the first "
        "in-session bar where RSI(rsi_period) < rsi_threshold and/or close < "
        "SMA(ma_period) places a buy stop at bar high + entry_atr x ATR, valid "
        "valid_bars, stop at bar low - stop_atr x ATR. Pair with ExitPolicy target_r=2, "
        "max_hold_bars=24. Periods and offsets are unverified reconstructions."
    ),
)
def ftse_monday_reversal(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    r = rsi(b.close, int(p["rsi_period"]))
    ma = sma(b.close, int(p["ma_period"]))
    a = ctx.atr(int(p["atr_period"]))
    rsi_ok = r < float(p["rsi_threshold"])
    ma_ok = b.close < ma
    cond = {"both": rsi_ok & ma_ok, "rsi_only": rsi_ok, "ma_only": ma_ok}[p["filters"]]
    weekday = ctx.cal.london_weekday
    day_ok = (weekday < 5) if int(p["weekday"]) < 0 else (weekday == int(p["weekday"]))
    mask = (
        cond
        & day_ok
        & ctx.session_mask(p["session"])
        & np.isfinite(a)
        & np.isfinite(ma)
    )
    dates = session_dates(ctx.cal, p["session"])
    out = SignalSet()
    for i in first_per_day(ctx, decision_indices(ctx, mask), dates):
        entry = float(b.high[i] + float(p["entry_atr"]) * a[i])
        stop = float(b.low[i] - float(p["stop_atr"]) * a[i])
        out.signals.append(
            Signal(
                i,
                1,
                "stop",
                stop_price=stop,
                entry_price=entry,
                valid_bars=int(p["valid_bars"]),
                tag="ftse_monday",
            )
        )
    return out


@register(
    "vwap_strategy",
    version="1",
    defaults={
        "mode": "reversion_atr",
        "session": "ny_cash",
        "threshold": 2.0,
        "trend_bars": 30,
        "stop_atr": 1.5,
        "target_vwap": True,
    },
    grid={
        "mode": ["reversion_atr", "reversion_volnorm", "trend_pullback"],
        "threshold": [1.5, 2.5],
    },
    description=(
        "Session VWAP (typical price, reset each session date). reversion_atr "
        "(FLOW-A): fade (close - vwap)/ATR beyond threshold once a bar closes back "
        "toward VWAP. reversion_volnorm (FLOW-B): the same with the volume-weighted "
        "standard deviation as the unit. trend_pullback (FLOW-A): after trend_bars "
        "closes on one side of VWAP, a bar that touches VWAP and closes on the trend "
        "side. Needs real volume."
    ),
    requires_real_volume=True,
)
def vwap_strategy(ctx: StrategyContext, p: Params) -> SignalSet:
    b = ctx.bars
    if not b.has_real_volume:
        raise ValueError("VWAP needs real exchange volume")
    dates = session_dates(ctx.cal, p["session"])
    in_sess = ctx.session_mask(p["session"])
    sid = np.where(in_sess, dates, -1)
    vwap, vstd = ctx.cached(("vwap", p["session"]), lambda: session_vwap(b, sid))
    a = ctx.atr(14)
    c = b.close
    mode = p["mode"]
    t = float(p["threshold"])
    with np.errstate(invalid="ignore", divide="ignore"):
        if mode == "reversion_atr":
            z = (c - vwap) / a
        elif mode == "reversion_volnorm":
            z = (c - vwap) / vstd
        else:
            z = np.zeros(ctx.n)
    if mode in ("reversion_atr", "reversion_volnorm"):
        long_m = (shift(z) < -t) & (z > shift(z)) & (c > b.open)
        short_m = (shift(z) > t) & (z < shift(z)) & (c < b.open)
        tgt = vwap if p["target_vwap"] else None
    elif mode == "trend_pullback":
        k = int(p["trend_bars"])
        above = rolling_min((shift(c) > shift(vwap)).astype(np.float64), k) > 0
        below = rolling_min((shift(c) < shift(vwap)).astype(np.float64), k) > 0
        long_m = above & (b.low <= vwap) & (c > vwap)
        short_m = below & (b.high >= vwap) & (c < vwap)
        tgt = None
    else:
        raise ValueError(f"unknown VWAP mode {mode!r}")
    long_m &= in_sess
    short_m &= in_sess
    return _emit(
        ctx,
        long_m,
        short_m,
        stop="atr",
        stop_atr=float(p["stop_atr"]),
        stop_lookback=5,
        tag=f"vwap_{mode}",
        target_long=tgt,
        target_short=tgt,
    )
