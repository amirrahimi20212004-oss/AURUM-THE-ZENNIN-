"""Causal technical indicators for the Strategy Lab.

**Causality contract.** Every function returns an array aligned with
its input where element `i` depends only on inputs `0..i` — the value a
trader could have computed at bar `i`'s close. Warm-up elements are
NaN, never back-filled or zero-filled. `tests/strategy_lab/
test_indicators.py` proves this for every function by truncating the
input and checking that no earlier value changes.

Independently implemented (not imported from `intelligence.features`
or `feature_mining`), the same quarantine precedent `feature_mining`
set: the lab must never become a path into the live Feature Engine.
Definitions are the standard published ones (Wilder 1978 for RSI, ATR,
ADX; Lane for stochastics; Lambert for CCI; Appel for MACD; Hosoda for
Ichimoku).
"""

from __future__ import annotations

import math

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from aurum_core.strategy_lab.data.bars import BarSeries, FloatArray, IntArray


def _nan(n: int) -> FloatArray:
    return np.full(n, np.nan, dtype=np.float64)


def sma(x: FloatArray, period: int) -> FloatArray:
    out = _nan(len(x))
    if period < 1 or len(x) < period:
        return out
    out[period - 1 :] = sliding_window_view(x, period).mean(axis=1)
    return out


def rolling_std(x: FloatArray, period: int) -> FloatArray:
    out = _nan(len(x))
    if period < 2 or len(x) < period:
        return out
    out[period - 1 :] = sliding_window_view(x, period).std(axis=1, ddof=0)
    return out


def rolling_max(x: FloatArray, period: int) -> FloatArray:
    out = _nan(len(x))
    if len(x) >= period >= 1:
        out[period - 1 :] = sliding_window_view(x, period).max(axis=1)
    return out


def rolling_min(x: FloatArray, period: int) -> FloatArray:
    out = _nan(len(x))
    if len(x) >= period >= 1:
        out[period - 1 :] = sliding_window_view(x, period).min(axis=1)
    return out


def shift(x: FloatArray, k: int = 1) -> FloatArray:
    """Value from `k` bars ago (NaN for the first `k`). The usual way to
    say "the prior N-bar high, excluding the current bar"."""
    out = _nan(len(x))
    if k < len(x):
        out[k:] = x[: len(x) - k]
    return out


def _recursive(x: FloatArray, alpha: float, seed_period: int) -> FloatArray:
    """Exponential recursion seeded with the SMA of the first
    `seed_period` finite values. NaN inputs before the seed are skipped;
    a NaN after seeding carries the previous value forward (the
    indicator cannot update without data, and is not reset)."""
    n = len(x)
    out = _nan(n)
    values = x.tolist()
    seed_sum = 0.0
    count = 0
    prev = math.nan
    for i, v in enumerate(values):
        if math.isnan(prev):
            if math.isnan(v):
                continue
            seed_sum += v
            count += 1
            if count == seed_period:
                prev = seed_sum / seed_period
                out[i] = prev
            continue
        if not math.isnan(v):
            prev = prev + alpha * (v - prev)
        out[i] = prev
    return out


def ema(x: FloatArray, period: int) -> FloatArray:
    return _recursive(x, 2.0 / (period + 1.0), period)


def wilder(x: FloatArray, period: int) -> FloatArray:
    """Wilder's smoothing (RMA): alpha = 1/period."""
    return _recursive(x, 1.0 / period, period)


def true_range(bars: BarSeries) -> FloatArray:
    prev_close = shift(bars.close, 1)
    tr = np.fmax(
        bars.high - bars.low,
        np.fmax(np.abs(bars.high - prev_close), np.abs(bars.low - prev_close)),
    )
    tr[0] = bars.high[0] - bars.low[0]
    return np.asarray(tr, dtype=np.float64)


def atr(bars: BarSeries, period: int = 14) -> FloatArray:
    return wilder(true_range(bars), period)


def rsi(close: FloatArray, period: int = 14) -> FloatArray:
    delta = np.diff(close, prepend=np.nan)
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    gain[0] = np.nan
    loss[0] = np.nan
    avg_gain = wilder(gain, period)
    avg_loss = wilder(loss, period)
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = avg_gain / avg_loss
        out = 100.0 - 100.0 / (1.0 + rs)
    out = np.where((avg_loss == 0) & (avg_gain > 0), 100.0, out)
    out = np.where((avg_loss == 0) & (avg_gain == 0), 50.0, out)
    return np.asarray(out, dtype=np.float64)


def roc(close: FloatArray, period: int) -> FloatArray:
    prev = shift(close, period)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.asarray(100.0 * (close - prev) / prev, dtype=np.float64)


def stochastic(
    bars: BarSeries, k_period: int = 14, k_smooth: int = 3, d_period: int = 3
) -> tuple[FloatArray, FloatArray]:
    hh = rolling_max(bars.high, k_period)
    ll = rolling_min(bars.low, k_period)
    with np.errstate(divide="ignore", invalid="ignore"):
        raw = 100.0 * (bars.close - ll) / (hh - ll)
    raw = np.where(hh == ll, 50.0, raw)
    k = (
        sma(np.asarray(raw, dtype=np.float64), k_smooth)
        if k_smooth > 1
        else np.asarray(raw)
    )
    return np.asarray(k, dtype=np.float64), _sma_nan_aware(
        np.asarray(k, dtype=np.float64), d_period
    )


def _sma_nan_aware(x: FloatArray, period: int) -> FloatArray:
    """SMA that starts once `period` finite values exist (inputs that are
    themselves warming up start with NaNs)."""
    out = _nan(len(x))
    finite = np.flatnonzero(np.isfinite(x))
    if len(finite) == 0:
        return out
    start = int(finite[0])
    out[start:] = sma(x[start:], period)
    return out


def cci(bars: BarSeries, period: int = 20) -> FloatArray:
    tp = (bars.high + bars.low + bars.close) / 3.0
    out = _nan(len(tp))
    if len(tp) < period:
        return out
    windows = sliding_window_view(tp, period)
    mean = windows.mean(axis=1)
    mad = np.abs(windows - mean[:, None]).mean(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        out[period - 1 :] = (tp[period - 1 :] - mean) / (0.015 * mad)
    return out


def macd(
    close: FloatArray, fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[FloatArray, FloatArray]:
    line = ema(close, fast) - ema(close, slow)
    return line, ema(line, signal)


def adx(bars: BarSeries, period: int = 14) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Returns (+DI, -DI, ADX), Wilder's definitions."""
    up = np.diff(bars.high, prepend=np.nan)
    down = -np.diff(bars.low, prepend=np.nan)
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    plus_dm[0] = np.nan
    minus_dm[0] = np.nan
    tr = true_range(bars)
    tr[0] = np.nan
    atr_w = wilder(tr, period)
    with np.errstate(divide="ignore", invalid="ignore"):
        plus_di = 100.0 * wilder(plus_dm, period) / atr_w
        minus_di = 100.0 * wilder(minus_dm, period) / atr_w
        dx = 100.0 * np.abs(plus_di - minus_di) / (plus_di + minus_di)
    return plus_di, minus_di, wilder(np.asarray(dx, dtype=np.float64), period)


def bollinger(
    close: FloatArray, period: int = 20, width: float = 2.0
) -> tuple[FloatArray, FloatArray, FloatArray]:
    mid = sma(close, period)
    sd = rolling_std(close, period)
    return mid - width * sd, mid, mid + width * sd


def ichimoku_cloud(
    bars: BarSeries,
    tenkan: int = 9,
    kijun: int = 26,
    senkou_b: int = 52,
    displacement: int = 26,
) -> tuple[FloatArray, FloatArray]:
    """The cloud (senkou A, senkou B) *as displayed at bar i*: the spans
    computed at bar i-`displacement`. Conventional charts plot them
    `displacement` bars into the future; reading them at i therefore
    uses only data up to i-displacement — no forward look."""
    conv = (rolling_max(bars.high, tenkan) + rolling_min(bars.low, tenkan)) / 2.0
    base = (rolling_max(bars.high, kijun) + rolling_min(bars.low, kijun)) / 2.0
    span_a = (conv + base) / 2.0
    span_b = (rolling_max(bars.high, senkou_b) + rolling_min(bars.low, senkou_b)) / 2.0
    return shift(np.asarray(span_a), displacement), shift(
        np.asarray(span_b), displacement
    )


def zscore(x: FloatArray, period: int) -> FloatArray:
    mean = sma(x, period)
    sd = rolling_std(x, period)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.asarray((x - mean) / sd, dtype=np.float64)


def efficiency_ratio(close: FloatArray, period: int) -> FloatArray:
    """Kaufman's efficiency ratio: |net change| / sum |bar changes|,
    in [0, 1]. 1 = perfectly directional, ~0 = noise."""
    out = _nan(len(close))
    if len(close) <= period:
        return out
    change = np.abs(close[period:] - close[:-period])
    step = np.abs(np.diff(close))
    path = sliding_window_view(step, period).sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        out[period:] = np.where(path > 0, change / path, 0.0)
    return out


def log_returns(close: FloatArray) -> FloatArray:
    out = _nan(len(close))
    out[1:] = np.diff(np.log(close))
    return out


def realised_vol(close: FloatArray, period: int) -> FloatArray:
    """Rolling standard deviation of log returns (per bar, not annualised)."""
    return rolling_std(np.nan_to_num(log_returns(close), nan=0.0), period)


def expanding_percentile(
    x: FloatArray,
    min_periods: int = 100,
    *,
    group_ids: IntArray | None = None,
    samples_per_group: int = 48,
) -> FloatArray:
    """Causal percentile of x[i] in [0, 1] against values from *earlier
    groups* (default: blocks of `samples_per_group` bars). Each group's
    reference is a sorted, evenly strided sample of every previous
    group, so the cost is one small sort per group rather than an
    O(n^2) insertion sort, and no value is ranked against its own
    group's later bars."""
    n = len(x)
    out = _nan(n)
    if group_ids is None:
        group_ids = (np.arange(n) // 1440).astype(np.int64)
    starts = np.flatnonzero(np.r_[True, group_ids[1:] != group_ids[:-1]])
    ends = np.r_[starts[1:], n]
    reference: list[np.ndarray] = []
    ref_sorted = np.empty(0)
    for a, b in zip(starts.tolist(), ends.tolist(), strict=True):
        if len(ref_sorted) >= min_periods:
            seg = x[a:b]
            ranks = np.searchsorted(ref_sorted, seg, side="right") / len(ref_sorted)
            out[a:b] = np.where(np.isfinite(seg), ranks, np.nan)
        seg = x[a:b]
        seg = seg[np.isfinite(seg)]
        if len(seg):
            stride = max(1, len(seg) // samples_per_group)
            reference.append(seg[::stride])
            ref_sorted = np.sort(np.concatenate(reference))
    return out


def session_vwap(
    bars: BarSeries, session_id: IntArray
) -> tuple[FloatArray, FloatArray]:
    """VWAP and volume-weighted standard deviation, reset at each change
    of `session_id`. Uses typical price. NaN where volume is missing or
    the session has no volume yet."""
    tp = (bars.high + bars.low + bars.close) / 3.0
    vol = np.where(np.isfinite(bars.volume), bars.volume, 0.0)
    n = len(tp)
    vwap = _nan(n)
    vstd = _nan(n)
    starts = np.flatnonzero(np.r_[True, session_id[1:] != session_id[:-1]])
    ends = np.r_[starts[1:], n]
    for a, b in zip(starts.tolist(), ends.tolist(), strict=True):
        cv = np.cumsum(vol[a:b])
        cpv = np.cumsum(vol[a:b] * tp[a:b])
        cp2v = np.cumsum(vol[a:b] * tp[a:b] ** 2)
        with np.errstate(divide="ignore", invalid="ignore"):
            w = cpv / cv
            var = np.maximum(cp2v / cv - w**2, 0.0)
        valid = cv > 0
        vwap[a:b] = np.where(valid, w, np.nan)
        vstd[a:b] = np.where(valid, np.sqrt(var), np.nan)
    return vwap, vstd


def crossed_above(a: FloatArray, b: FloatArray) -> np.ndarray:
    prev_a, prev_b = shift(a), shift(b)
    return np.asarray((a > b) & (prev_a <= prev_b), dtype=bool)


def crossed_below(a: FloatArray, b: FloatArray) -> np.ndarray:
    prev_a, prev_b = shift(a), shift(b)
    return np.asarray((a < b) & (prev_a >= prev_b), dtype=bool)
