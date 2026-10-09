"""P911 execution — one trade, walked bar by bar, with explicit costs.

The primary tape (HistData M1) carries BID bars only, so the bar series
is treated as the mid and every fill pays half the round-trip spread on
the executable side. Conventions (P804/P818's, kept):
* A market entry at bar k fills at that bar's OPEN plus half a spread
  (long) / minus (short). Signals see bars < k only (rules.View).
* Exposure starts with bar k itself: the fill is at its open, so the
  whole bar happens after the fill.
* A stop triggers when the bar's low (long) / high (short) reaches it and
  fills at the stop or at a worse bar open (gap-through), then pays half
  a spread plus `stop_slip`.
* A limit target fills at the target or a better open, minus half a
  spread (conservative: the bid must clear the level).
* A bar touching both stop and target resolves as the STOP: a minute bar
  does not reveal the order, and assuming the good one invents money.
* The time exit is a market order at the open of `exit_bar`.
* One spread per round trip (half in, half out); never two (P823/P832).
R = initial monetary risk = |entry fill - stop| in price units.
Costs are passed in price units; `cost_px` converts a bp scenario.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Trade:
    direction: int          # +1 long, -1 short
    entry_bar: int
    stop: float | None      # absolute price level, or None if stop_dist
    target: float | None    # price level or None
    exit_bar: int           # forced market exit at this bar's open
    stop_dist: float | None = None  # stop this far from the actual fill


@dataclass(frozen=True)
class Cost:
    name: str
    rt_bp: float            # round-trip spread, bp of price
    stop_bp: float          # extra slippage on stop fills, bp of price


SCENARIOS = {
    "gross": Cost("gross", 0.0, 0.0),
    "optimistic": Cost("optimistic", 0.3, 0.0),
    "base": Cost("base", 1.0, 0.5),
    # conservative round trip is instrument-specific (Dukascopy 2015-16
    # median quoted spread, discovery period): see COST_CONS_BP
    "conservative": Cost("conservative", float("nan"), 1.0),
}
COST_CONS_BP = {"US500": 1.9, "US100": 2.6, "GER40": 0.9}


def cost_px(c: Cost, price: float, inst: str):
    rt = COST_CONS_BP[inst] if c.name == "conservative" else c.rt_bp
    return rt * 1e-4 * price / 2.0, c.stop_bp * 1e-4 * price


def resolve(s, t: Trade, half=0.0, stop_slip=0.0):
    """Returns dict(r, pnl_px, entry, exit, reason, bars, risk) or None."""
    o, h, l = s.o, s.h, s.l  # noqa: E741
    d = t.direction
    entry = o[t.entry_bar] + d * half
    stop = t.stop if t.stop_dist is None else entry - d * t.stop_dist
    risk = (entry - stop) * d
    if risk <= 0:
        return None
    exit_px = reason = None
    j = t.entry_bar
    for j in range(t.entry_bar, t.exit_bar):
        if d > 0:
            hit_stop, hit_tgt = l[j] <= stop, t.target is not None and h[j] >= t.target
        else:
            hit_stop, hit_tgt = h[j] >= stop, t.target is not None and l[j] <= t.target
        if hit_stop:
            fill = min(stop, o[j]) if d > 0 else max(stop, o[j])
            exit_px, reason = fill - d * (half + stop_slip), "stop"
            break
        if hit_tgt:
            fill = max(t.target, o[j]) if d > 0 else min(t.target, o[j])
            exit_px, reason = fill - d * half, "target"
            break
    if exit_px is None:
        j = t.exit_bar
        exit_px, reason = o[j] - d * half, "time"
    pnl = (exit_px - entry) * d
    return {"r": pnl / risk, "pnl_px": pnl, "entry": entry, "exit": exit_px,
            "reason": reason, "bars": j - t.entry_bar + 1, "risk": risk}
