"""Observable market conditions at each trade's decision bar (P836 §4).

The question is *when* a strategy works, so every condition is measured
at the bar on which the trade was decided, from bars 0..decision only —
never from the trade's own outcome window. Conditions that depend on
direction are **aligned** with the trade (`+` = the condition favours the
trade's side), so a long and a short in the same market state land in
the same bucket only when the state means the same thing for both.

The investigated conditions, as P836 lists them:

| P836 condition | Columns |
|---|---|
| recent momentum | `momentum_12_aligned`, `momentum_48_aligned` (close change over 12/48 bars, in ATR) |
| trend strength | `trend_slope_aligned` (EMA slope over 12 bars, in ATR) |
| volatility | `volatility_pct` (expanding percentile of 48-bar realised vol, per trading day) |
| range expansion | `range_expansion_12_96` (short/long realised vol), `day_range_atr` (today's range so far / daily ATR) |
| time of day | `ny_hour` (categorical, New York local) |
| session behaviour | `session` (categorical: asia / london / new_york / overlap / off hours) |
| previous-day structure | `prev_day_position_aligned` (where price sits in yesterday's range, 0 = against the trade, 1 = with it), `prev_day_direction_aligned` (categorical) |
| directional efficiency | `efficiency_ratio` (Kaufman, 48 bars) |
| distance from VWAP | `vwap_distance_aligned` — **only with real exchange volume**; otherwise listed as unavailable, never approximated |

Strategy-specific conditions arrive as signal annotations (P836-ORB:
range size, overnight gap, breakout minute, relative volume, ES
alignment) and are tested exactly like the generic ones.

No condition uses a threshold fitted to the data here: buckets are cut
inside each training fold by `conditional.analysis`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.engine.simulator import Trade
from aurum_core.strategy_lab.indicators import session_vwap
from aurum_core.strategy_lab.regime.features import RegimeFrame
from aurum_core.strategy_lab.strategies.base import StrategyContext

FloatArray = npt.NDArray[np.float64]
IntArray = npt.NDArray[np.int64]

CONDITIONS_VERSION = "conditions-v1"
MOMENTUM_SHORT = 12
MOMENTUM_LONG = 48

SESSION_NAMES = ("off_hours", "asia", "london", "new_york", "london_ny_overlap")
PREV_DAY_DIRECTION_NAMES = ("unknown", "against", "flat", "with")


@dataclass(frozen=True, slots=True)
class ConditionTable:
    """One row per trade, in chronological order of entry."""

    start_ns: IntArray
    end_ns: IntArray
    r_net: FloatArray
    r_gross: FloatArray
    direction: IntArray
    decision_index: IntArray
    numeric: dict[str, FloatArray]
    categorical: dict[str, IntArray]
    category_names: dict[str, tuple[str, ...]]
    unavailable: dict[str, str] = field(default_factory=dict)
    regime_key: tuple[str, ...] = ()
    """Point-in-time `trend|volatility` label per trade (recency study)."""
    version: str = CONDITIONS_VERSION

    def __len__(self) -> int:
        return len(self.r_net)

    def take(self, idx: IntArray) -> ConditionTable:
        return ConditionTable(
            start_ns=self.start_ns[idx],
            end_ns=self.end_ns[idx],
            r_net=self.r_net[idx],
            r_gross=self.r_gross[idx],
            direction=self.direction[idx],
            decision_index=self.decision_index[idx],
            numeric={k: v[idx] for k, v in self.numeric.items()},
            categorical={k: v[idx] for k, v in self.categorical.items()},
            category_names=self.category_names,
            unavailable=self.unavailable,
            regime_key=tuple(self.regime_key[int(i)] for i in idx),
            version=self.version,
        )


def _prev_day_open(ctx: StrategyContext) -> FloatArray:
    pd = ctx.prior_day("ny_17")
    day = pd.day
    starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    ends = np.r_[starts[1:], len(day)]
    d_open = ctx.bars.open[starts]
    which = np.repeat(np.arange(len(starts)), ends - starts)
    prev = which - 1
    return np.where(prev >= 0, d_open[np.maximum(prev, 0)], np.nan)


def build_condition_table(
    ctx: StrategyContext,
    regimes: RegimeFrame,
    trades: list[Trade],
    signals: list[Signal] | None = None,
) -> ConditionTable:
    """`signals` (the list the trades were simulated from) adds each
    signal's decision-time `annotations` as extra numeric conditions,
    NaN where a signal lacks one (e.g. ORB range size, overnight gap)."""
    trades = sorted(trades, key=lambda t: (t.entry_ns, t.signal_number))
    idx = np.asarray([t.decision_index for t in trades], dtype=np.int64)
    d = np.asarray([t.direction for t in trades], dtype=np.int64)
    df = d.astype(np.float64)
    b = ctx.bars
    a = ctx.atr(14)
    pd = ctx.prior_day("ny_17")
    numeric: dict[str, FloatArray] = {}
    unavailable: dict[str, str] = {}
    with np.errstate(invalid="ignore", divide="ignore"):
        for k in (MOMENTUM_SHORT, MOMENTUM_LONG):
            back = idx - k
            prev = np.where(back >= 0, b.close[np.maximum(back, 0)], np.nan)
            numeric[f"momentum_{k}_aligned"] = df * (b.close[idx] - prev) / a[idx]
        numeric["trend_slope_aligned"] = df * regimes.numeric["trend_slope_atr"][idx]
        numeric["efficiency_ratio"] = regimes.numeric["efficiency_ratio"][idx]
        numeric["volatility_pct"] = regimes.numeric["realised_vol_pct"][idx]
        numeric["range_expansion_12_96"] = regimes.numeric["vol_ratio_12_96"][idx]
        numeric["day_range_atr"] = (
            pd.day_high_so_far[idx] - pd.day_low_so_far[idx]
        ) / pd.daily_atr[idx]
        span = pd.prev_high[idx] - pd.prev_low[idx]
        pos = (b.close[idx] - pd.prev_low[idx]) / span
        numeric["prev_day_position_aligned"] = np.where(d == 1, pos, 1.0 - pos)
        if b.has_real_volume:
            vwap, _ = session_vwap(b, ctx.cal.trading_day)
            numeric["vwap_distance_aligned"] = df * (b.close[idx] - vwap[idx]) / a[idx]
        else:
            unavailable["vwap_distance_aligned"] = (
                f"needs real exchange volume; this dataset's volume is {b.volume_type!r}"
            )
        prev_dir = np.sign(pd.prev_close - _prev_day_open(ctx))[idx]
    if signals is not None:
        ann_keys = sorted(
            {k for t in trades for k, _ in signals[t.signal_number].annotations}
        )
        for key in ann_keys:
            numeric[key] = np.asarray(
                [
                    dict(signals[t.signal_number].annotations).get(key, np.nan)
                    for t in trades
                ],
                dtype=np.float64,
            )
    aligned_dir = df * prev_dir
    pd_dir = np.zeros(len(idx), dtype=np.int64)
    known = np.isfinite(aligned_dir)
    pd_dir[known & (aligned_dir < 0)] = 1
    pd_dir[known & (aligned_dir == 0)] = 2
    pd_dir[known & (aligned_dir > 0)] = 3
    categorical = {
        "session": regimes.codes["session"][idx].astype(np.int64),
        "ny_hour": (ctx.cal.ny_minute[idx] // 60).astype(np.int64),
        "prev_day_direction_aligned": pd_dir,
    }
    names = {
        "session": SESSION_NAMES,
        "ny_hour": tuple(f"{h:02d}" for h in range(24)),
        "prev_day_direction_aligned": PREV_DAY_DIRECTION_NAMES,
    }
    keys = tuple(regimes.key_at(int(i)) for i in idx)
    return ConditionTable(
        start_ns=np.asarray([t.entry_ns for t in trades], dtype=np.int64),
        end_ns=np.asarray([t.exit_ns for t in trades], dtype=np.int64),
        r_net=np.asarray([t.r_net for t in trades], dtype=np.float64),
        r_gross=np.asarray([t.r_gross for t in trades], dtype=np.float64),
        direction=d,
        decision_index=idx,
        numeric={k: np.asarray(v, dtype=np.float64) for k, v in numeric.items()},
        categorical=categorical,
        category_names=names,
        unavailable=unavailable,
        regime_key=keys,
    )
