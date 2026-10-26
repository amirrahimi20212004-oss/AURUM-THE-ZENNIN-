"""P836-ORB — conditional opening-range breakout for NQ (docs/85 §6).

One generator, four entry modes, three range lengths; every condition
the directive asks about is attached to each signal as a decision-time
annotation so `conditional.analysis` can test whether it predicts the
outcome:

* range: high/low of the first `range_minutes` (5, 15, 30) of the
  09:30 New York cash session; an incomplete range (missing bar) skips
  the day rather than guessing;
* entry modes, all one trade per day (the first qualifying side):
  - `immediate`     OCO stop orders at range high + tick / low - tick,
                    placed when the range completes;
  - `close_confirm` a bar *closes* beyond the range -> market entry at
                    the next bar's open;
  - `retest`        after a close beyond the range, a limit order back
                    at the broken level (strict trade-through, DOC-11 §3)
                    resting `retest_bars` bars;
  - `momentum`      a close beyond the range on a bar whose body is at
                    least `momentum_body_atr` x daily ATR and which closes
                    in the outer `momentum_close_frac` of its own range ->
                    market entry next open.
* stop: the opposite side of the range (`stop="opposite"`) or its
  midpoint (`stop="mid"`). Targets and holding periods come from the
  experiment's exit policy (1R/1.5R/2R/3R, fixed holds, session close).

Annotations (all known at the decision bar):

| annotation | meaning |
|---|---|
| `orb.range_atr` | range height / prior-day ATR |
| `orb.gap_atr_aligned` | (09:30 open - previous cash-session close) / ATR, signed with the trade |
| `orb.breakout_minute` | minutes after 09:30 at the decision bar |
| `orb.range_rel_volume` | mean time-of-day relative volume over the range (real volume only) |
| `orb.aux_momentum_aligned` | ES (aux) log return 09:30 -> decision, signed with the trade (only with an ES aux series) |

Previous-day direction, volatility and VWAP distance come from the
generic `conditional.features` table.

The instrument guard lives in the catalogue (`required_instruments=("NQ",)`)
and in `run_experiment`: this generator is never run on gold and called
NASDAQ.
"""

from __future__ import annotations

import math

import numpy as np

from aurum_core.strategy_lab.data.sessions import SESSIONS, session_dates
from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.strategies.base import (
    Params,
    SignalSet,
    StrategyContext,
    register,
    require_symbol,
)

ENTRY_MODES = ("immediate", "close_confirm", "retest", "momentum")
NQ_SYMBOLS = frozenset({"NQ", "MNQ", "NAS100", "USTEC", "US100", "NDX"})
"""Accepted symbol prefixes (alphanumerics only, upper case): Nasdaq-100
futures, micro futures and the index / index-CFD names brokers use. A
CFD or cash index is accepted as *Nasdaq* data, but the manifest's
contract type still flags that it is not the future."""


def _session_runs(ctx: StrategyContext, session: str) -> list[tuple[int, int]]:
    """(first, last) bar index of each occurrence of `session`."""
    mask = ctx.session_mask(session)
    dates = session_dates(ctx.cal, session)
    starts = np.flatnonzero(mask & ~np.r_[False, mask[:-1] & (dates[1:] == dates[:-1])])
    out = []
    for s in starts.tolist():
        e = s
        while e + 1 < ctx.n and mask[e + 1] and dates[e + 1] == dates[s]:
            e += 1
        out.append((s, e))
    return out


@register(
    "orb_conditional",
    version="1",
    defaults={
        "session": "ny_cash",
        "range_minutes": 15,
        "entry_mode": "immediate",
        "valid_minutes": 120,
        "retest_bars": 6,
        "momentum_body_atr": 0.15,
        "momentum_close_frac": 0.3,
        "buffer_ticks": 1,
        "stop": "opposite",
        "sides": "both",
    },
    grid={"range_minutes": [5, 15, 30], "entry_mode": list(ENTRY_MODES)},
    description=(
        "P836-ORB: opening range of the first 5/15/30 minutes of the NY cash "
        "session; immediate stop / close-confirmation / break-and-retest / "
        "momentum-confirmed entries; stop at the opposite side (or midpoint); "
        "decision-time conditions attached as annotations."
    ),
    optional_aux=("es",),
)
def orb_conditional(ctx: StrategyContext, p: Params) -> SignalSet:
    require_symbol(ctx, NQ_SYMBOLS, "P836-ORB")
    b = ctx.bars
    mode = str(p["entry_mode"])
    if mode not in ENTRY_MODES:
        raise ValueError(f"unknown entry_mode {mode!r}")
    window = SESSIONS[p["session"]]
    minute = (
        ctx.cal.ny_minute if window.zone.endswith("New_York") else ctx.cal.london_minute
    )
    tf_minutes = max(1, b.timeframe_seconds // 60)
    rm = int(p["range_minutes"])
    if rm % tf_minutes:
        raise ValueError("range_minutes must be a multiple of the bar timeframe")
    expected = rm // tf_minutes
    tick = ctx.tick() * int(p["buffer_ticks"])
    pd = ctx.prior_day("ny_17")
    rel_vol = ctx.tod_relative_volume(20) if b.has_real_volume else None
    aux = ctx.aligned_aux("es") if "es" in ctx.aux else None
    valid = max(1, (int(p["valid_minutes"]) * 60) // b.timeframe_seconds)
    session_end = ctx.session_end(p["session"])
    out = SignalSet()
    runs = _session_runs(ctx, p["session"])
    prev_close = math.nan
    for start, last in runs:
        this_prev_close, prev_close = prev_close, float(b.close[last])
        if int(minute[start]) != window.start_minute:
            continue  # first bar missing: no clean range
        range_last = start + expected - 1
        if (
            range_last > last
            or int(minute[range_last]) != window.start_minute + rm - tf_minutes
        ):
            continue  # incomplete opening range: skip rather than guess
        hi = float(b.high[start : range_last + 1].max())
        lo = float(b.low[start : range_last + 1].min())
        datr = float(pd.daily_atr[range_last])
        if not math.isfinite(datr) or datr <= 0 or hi <= lo:
            continue
        mid = (hi + lo) / 2.0

        def notes(
            i: int,
            direction: int,
            s: int = start,
            h: float = hi,
            low: float = lo,
            pc: float = this_prev_close,
            d: float = datr,
        ) -> tuple[tuple[str, float], ...]:
            gap = (float(b.open[s]) - pc) / d if math.isfinite(pc) else math.nan
            items = [
                ("orb.range_atr", (h - low) / d),
                ("orb.gap_atr_aligned", direction * gap),
                (
                    "orb.breakout_minute",
                    float(int(minute[i]) + tf_minutes - window.start_minute),
                ),
            ]
            if rel_vol is not None:
                rv = rel_vol[s : s + expected]
                items.append(
                    (
                        "orb.range_rel_volume",
                        float(np.mean(rv)) if np.isfinite(rv).all() else math.nan,
                    )
                )
            if aux is not None:
                a0, a1 = aux[s], aux[i]
                items.append(
                    (
                        "orb.aux_momentum_aligned",
                        (
                            direction * math.log(a1 / a0)
                            if np.isfinite(a0) and np.isfinite(a1) and a0 > 0 and a1 > 0
                            else math.nan
                        ),
                    )
                )
            return tuple(items)

        def stop_for(
            direction: int, h: float = hi, low: float = lo, m: float = mid
        ) -> float:
            if p["stop"] == "mid":
                return m - direction * tick
            return (low - tick) if direction == 1 else (h + tick)

        sides = [
            d for d in (1, -1) if p["sides"] in ("both", "long" if d == 1 else "short")
        ]
        if mode == "immediate":
            if not ctx.can_decide(range_last):
                continue
            for d in sides:
                out.signals.append(
                    Signal(
                        range_last,
                        d,
                        "stop",
                        stop_price=stop_for(d),
                        entry_price=(hi + tick) if d == 1 else (lo - tick),
                        valid_bars=valid,
                        tag=f"orb{rm}_immediate_{'long' if d == 1 else 'short'}",
                        oco_group=f"orb{range_last}",
                        annotations=notes(range_last, d),
                    )
                )
            continue
        # Close-based modes: the first bar after the range that closes outside it.
        horizon = min(last, range_last + valid)
        for i in range(range_last + 1, horizon + 1):
            c = float(b.close[i])
            d = 1 if c > hi else -1 if c < lo else 0
            if d == 0 or d not in sides:
                continue
            if not ctx.can_decide(i):
                break
            if mode == "momentum":
                body = abs(c - float(b.open[i])) / datr
                span = float(b.high[i] - b.low[i])
                outer = (
                    (
                        (float(b.high[i]) - c) / span
                        if d == 1
                        else (c - float(b.low[i])) / span
                    )
                    if span > 0
                    else 1.0
                )
                if body < float(p["momentum_body_atr"]) or outer > float(
                    p["momentum_close_frac"]
                ):
                    break  # the first break was not a momentum break: no trade today
            tag = f"orb{rm}_{mode}_{'long' if d == 1 else 'short'}"
            if mode == "retest":
                level = (hi + tick) if d == 1 else (lo - tick)
                out.signals.append(
                    Signal(
                        i,
                        d,
                        "limit",
                        stop_price=stop_for(d),
                        entry_price=level,
                        valid_bars=min(
                            int(p["retest_bars"]),
                            ctx.valid_bars_until(i, int(session_end[i])),
                        ),
                        tag=tag,
                        annotations=notes(i, d),
                    )
                )
            else:
                out.signals.append(
                    Signal(
                        i,
                        d,
                        "market",
                        stop_price=stop_for(d),
                        tag=tag,
                        annotations=notes(i, d),
                    )
                )
            break
    return out
