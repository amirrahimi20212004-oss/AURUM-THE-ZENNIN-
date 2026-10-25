"""Shared point-in-time regime features (directive §15).

Overlapping, independent axes rather than one mutually exclusive state:
a bar can be `trend_up`, `vol_high`, `vol_expanding` and `spread_wide`
at once. Every axis has an explicit `unknown` value for warm-up or for
data that cannot support it (no spread on L1, no exchange volume on a
CFD) — never a guessed default.

Every feature at bar i uses bars 0..i only (tested by truncation, like
the indicators). Axes are stored as small integer codes and mapped to
names only when asked, so a six-year 1-minute series costs a few numpy
passes, not tens of millions of Python string operations.

Thresholds are UNVALIDATED research defaults (docs/84): they define the
buckets; they are not claims about markets. This is not Aurum's live
`intelligence.RegimeEngine` taxonomy (DOC-10), which is not imported.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from aurum_core.strategy_lab.data.bars import FloatArray
from aurum_core.strategy_lab.data.sessions import in_session
from aurum_core.strategy_lab.indicators import (
    efficiency_ratio,
    ema,
    expanding_percentile,
    log_returns,
    realised_vol,
    rolling_max,
    shift,
)
from aurum_core.strategy_lab.strategies.base import StrategyContext

REGIME_FEATURES_VERSION = "regime-features-v1"

ER_PERIOD = 48
TREND_ER_MIN = 0.30
SLOPE_LAG = 12
VOL_PERIOD = 48
VOL_LOW_PCT = 0.30
VOL_HIGH_PCT = 0.70
EXPANSION_RATIO = 1.3
CONTRACTION_RATIO = 0.7
AUTOCORR_WINDOW = 240
MR_AUTOCORR = -0.05
JUMP_SIGMAS = 6.0
JUMP_LOOKBACK = 12
SPREAD_WIDE_RATIO = 1.5
REL_VOL_HIGH = 1.5
REL_VOL_LOW = 0.5
DIVERGENCE_WINDOW = 96
DIVERGENCE_CORR = 0.2
TRANSITION_LOOKBACK = 12

Codes = npt.NDArray[np.int8]

AXES: dict[str, tuple[str, ...]] = {
    "trend": ("unknown", "no_trend", "trend_up", "trend_down"),
    "volatility": ("unknown", "vol_low", "vol_normal", "vol_high"),
    "vol_change": ("unknown", "vol_contracting", "vol_stable", "vol_expanding"),
    "reversion": ("unknown", "not_mean_reverting", "mean_reverting"),
    "jump": ("unknown", "no_jump", "jump_recent"),
    "liquidity": ("unknown", "spread_normal", "spread_wide"),
    "volume": ("unknown", "volume_low", "volume_normal", "volume_high"),
    "cross_market": ("unknown", "aligned", "divergent"),
    "transition": ("unknown", "settled", "in_transition"),
    "session": ("off_hours", "asia", "london", "new_york", "london_ny_overlap"),
}


def _rolling_corr(x: FloatArray, y: FloatArray, window: int) -> FloatArray:
    out = np.full(len(x), np.nan)
    ok = np.isfinite(x) & np.isfinite(y)
    xs, ys = np.where(ok, x, 0.0), np.where(ok, y, 0.0)

    def roll(a: np.ndarray) -> np.ndarray:
        c = np.cumsum(a)
        c[window:] = c[window:] - c[:-window].copy()
        return c

    n = roll(ok.astype(np.float64))
    sx, sy = roll(xs), roll(ys)
    sxx, syy, sxy = roll(xs * xs), roll(ys * ys), roll(xs * ys)
    with np.errstate(invalid="ignore", divide="ignore"):
        cov = sxy / n - (sx / n) * (sy / n)
        vx = sxx / n - (sx / n) ** 2
        vy = syy / n - (sy / n) ** 2
        corr = cov / np.sqrt(vx * vy)
    valid = n >= window // 2
    out[valid] = corr[valid]
    return out


def _bucket3(values: np.ndarray, low: float, high: float) -> Codes:
    """1 below `low`, 2 between, 3 above, 0 for NaN."""
    codes = np.zeros(len(values), dtype=np.int8)
    finite = np.isfinite(values)
    codes[finite & (values < low)] = 1
    codes[finite & (values >= low) & (values <= high)] = 2
    codes[finite & (values > high)] = 3
    return codes


def _binary(values: np.ndarray, true_if: np.ndarray) -> Codes:
    codes = np.where(np.isfinite(values), np.where(true_if, 2, 1), 0)
    return codes.astype(np.int8)


def _rolling_prior_mean_ratio(x: FloatArray, window: int) -> FloatArray:
    """x[i] / mean of the `window` values before i (O(n) via cumsum)."""
    out = np.full(len(x), np.nan)
    if len(x) > window:
        c = np.cumsum(np.r_[0.0, np.nan_to_num(x, nan=0.0)])
        prior_mean = (c[window:-1] - c[: -window - 1]) / window
        with np.errstate(invalid="ignore", divide="ignore"):
            out[window:] = x[window:] / prior_mean
    return out


@dataclass(frozen=True, slots=True)
class RegimeFrame:
    numeric: dict[str, FloatArray]
    codes: dict[str, Codes]

    def label(self, axis: str, i: int) -> str:
        return AXES[axis][int(self.codes[axis][i])]

    def labels_at(self, i: int) -> dict[str, str]:
        return {axis: self.label(axis, i) for axis in self.codes}

    def key_at(self, i: int, axes: tuple[str, ...] = ("trend", "volatility")) -> str:
        return "|".join(self.label(a, i) for a in axes)

    def coverage(self) -> dict[str, float]:
        """Share of bars with a known (non-`unknown`) label, per axis."""
        out: dict[str, float] = {}
        for axis, codes in self.codes.items():
            if axis == "session":
                out[axis] = 1.0
            else:
                out[axis] = float(np.mean(codes > 0)) if len(codes) else 0.0
        return out


def compute_regimes(
    ctx: StrategyContext, *, aux_name: str | None = None
) -> RegimeFrame:
    b = ctx.bars
    n = ctx.n
    c = b.close
    r = log_returns(c)
    r0 = np.nan_to_num(r, nan=0.0)
    er = efficiency_ratio(c, ER_PERIOD)
    e = ema(c, ER_PERIOD)
    a = ctx.atr(14)
    with np.errstate(invalid="ignore", divide="ignore"):
        slope = np.asarray((e - shift(e, SLOPE_LAG)) / a, dtype=np.float64)
        vol_ratio = np.asarray(
            realised_vol(c, 12) / realised_vol(c, 96), dtype=np.float64
        )
    rv = realised_vol(c, VOL_PERIOD)
    rv_pct = expanding_percentile(rv, min_periods=500, group_ids=ctx.cal.trading_day)
    ac1 = _rolling_corr(r0, shift(r0), AUTOCORR_WINDOW)
    abs_ac = _rolling_corr(np.abs(r0), shift(np.abs(r0)), AUTOCORR_WINDOW)
    scale = shift(realised_vol(c, 500))
    with np.errstate(invalid="ignore", divide="ignore"):
        jump_now = np.nan_to_num(np.abs(r) / scale, nan=0.0) > JUMP_SIGMAS
    jump_recent = rolling_max(jump_now.astype(np.float64), JUMP_LOOKBACK)

    numeric: dict[str, FloatArray] = {
        "efficiency_ratio": er,
        "trend_slope_atr": slope,
        "realised_vol": rv,
        "realised_vol_pct": rv_pct,
        "vol_ratio_12_96": vol_ratio,
        "return_autocorr": ac1,
        "abs_return_autocorr": abs_ac,
        "jump_recent": jump_recent,
        "atr_over_price": np.asarray(a / c, dtype=np.float64),
    }

    trend = np.zeros(n, dtype=np.int8)
    known = np.isfinite(er) & np.isfinite(slope)
    trend[known & (er < TREND_ER_MIN)] = 1
    trend[known & (er >= TREND_ER_MIN) & (slope > 0)] = 2
    trend[known & (er >= TREND_ER_MIN) & (slope <= 0)] = 3
    codes: dict[str, Codes] = {
        "trend": trend,
        "volatility": _bucket3(rv_pct, VOL_LOW_PCT, VOL_HIGH_PCT),
        "vol_change": _bucket3(vol_ratio, CONTRACTION_RATIO, EXPANSION_RATIO),
        "reversion": _binary(ac1, ac1 < MR_AUTOCORR),
        "jump": _binary(jump_recent, jump_recent > 0),
    }
    if b.spread is not None:
        ratio = _rolling_prior_mean_ratio(b.spread, 500)
        numeric["spread_ratio"] = ratio
        codes["liquidity"] = _binary(ratio, ratio > SPREAD_WIDE_RATIO)
    else:
        codes["liquidity"] = np.zeros(n, dtype=np.int8)
    if b.has_real_volume:
        rel = ctx.tod_relative_volume(20)
        numeric["relative_volume"] = rel
        codes["volume"] = _bucket3(rel, REL_VOL_LOW, REL_VOL_HIGH)
    else:
        codes["volume"] = np.zeros(n, dtype=np.int8)
    if aux_name is not None and aux_name in ctx.aux:
        other = ctx.aligned_aux(aux_name)
        corr = _rolling_corr(r0, log_returns(other), DIVERGENCE_WINDOW)
        numeric["cross_market_corr"] = corr
        codes["cross_market"] = _binary(corr, corr < DIVERGENCE_CORR)
    else:
        codes["cross_market"] = np.zeros(n, dtype=np.int8)

    vol, tr = codes["volatility"], codes["trend"]
    changed = np.r_[False, (vol[1:] != vol[:-1]) | (tr[1:] != tr[:-1])]
    idx = np.arange(n)
    last_change = np.maximum.accumulate(np.where(changed, idx, -(10**9)))
    transition = np.where(idx - last_change <= TRANSITION_LOOKBACK, 2, 1).astype(
        np.int8
    )
    transition[(vol == 0) | (tr == 0)] = 0
    codes["transition"] = transition

    ldn = in_session(ctx.cal, "london")
    nyk = in_session(ctx.cal, "new_york")
    asia = in_session(ctx.cal, "asia")
    session = np.zeros(n, dtype=np.int8)
    session[asia] = 1
    session[ldn] = 2
    session[nyk] = 3
    session[ldn & nyk] = 4
    codes["session"] = session
    return RegimeFrame(numeric, codes)
