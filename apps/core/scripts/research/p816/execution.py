"""P816 execution realism — what the backtest is quietly assuming.

Phase 6 asks for the degradation between research assumptions and a
live account. Most of it cannot be obtained by adjusting the finished
results, because the frictions change *which trades happen*, not only
what they pay. A missed fill removes a trade. A one-bar delay changes
the entry price, which changes the risk, which changes every R on that
trade and its cost burden with it. So the tape is re-walked once per
scenario rather than adjusted afterwards.

Seven frictions, each measured separately and then together:

* **entry slippage** — a resting stop order becomes marketable on
  touch and fills at or worse than the level;
* **stop slippage** — the same on the way out, and worse, because a
  stop-out is by definition a moment when the book is moving away;
* **the gapped stop** — a bar that *opens* beyond the stop fills at
  its open, which the backtest does not charge;
* **missed fills** — price that ticks through the level by a hair may
  not fill a resting order at all; the trade simply does not happen;
* **delayed entry** — the order fills a bar late, at the next bar's
  open, which is what a manual or a polling execution path gives;
* **outages** — a contiguous block of sessions is lost to a data feed,
  a platform restart or a machine reboot;
* **the whole set at once**, because frictions do not arrive
  separately.

The output is a single number the deployment decision needs and does
not currently have: **realistic deployment expectancy**, as distinct
from research expectancy.
"""

from __future__ import annotations

import random
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p815"))

from orb30 import CUTOFF_BAR, MIN_STOP, OR_BARS, TARGET_R


@dataclass(frozen=True, slots=True)
class Frictions:
    """One execution scenario. Every field is in price cents unless noted."""

    name: str = "research assumptions"
    entry_slip_cents: float = 0.0
    stop_slip_cents: float = 0.0
    honest_gapped_stop: bool = False
    # a touch shallower than this many cents past the level does not fill
    min_penetration_cents: float = 0.0
    delay_bars: int = 0
    # fraction of sessions lost to an outage, in contiguous blocks
    outage_share: float = 0.0
    outage_block_days: int = 3


SCENARIOS = [
    Frictions("research assumptions"),
    Frictions("entry slip 1c", entry_slip_cents=1.0),
    Frictions("entry slip 2c", entry_slip_cents=2.0),
    Frictions("stop slip 1c", stop_slip_cents=1.0),
    Frictions("stop slip 2c", stop_slip_cents=2.0),
    Frictions("honest gapped stops", honest_gapped_stop=True),
    Frictions("miss fills under 1c penetration", min_penetration_cents=1.0),
    Frictions("miss fills under 2c penetration", min_penetration_cents=2.0),
    Frictions("one bar late", delay_bars=1),
    Frictions("outage 5% of sessions", outage_share=0.05),
    Frictions("outage 15% of sessions", outage_share=0.15),
    Frictions("realistic: 1c each way, honest gaps, 1c penetration",
              entry_slip_cents=1.0, stop_slip_cents=1.0,
              honest_gapped_stop=True, min_penetration_cents=1.0),
    Frictions("pessimistic: 2c each way, honest gaps, 2c penetration, "
              "one bar late, 5% outage",
              entry_slip_cents=2.0, stop_slip_cents=2.0,
              honest_gapped_stop=True, min_penetration_cents=2.0,
              delay_bars=1, outage_share=0.05),
]


def run_session(s, f: Frictions):
    """The P815 rule under one friction scenario. Returns a dict or a reason.

    The geometry is P815's unchanged; only the fills move. Note that
    entry slippage does not merely subtract - it moves the entry away
    from the level and *toward* the target, which widens the stop
    distance and therefore lowers the cost burden while lowering the R
    on a winner. Both effects are carried rather than netted, because
    the second is the one a naive adjustment would miss.
    """
    if len(s.bars) < 78:
        return "short_session"
    opening = s.bars[:OR_BARS]
    hi = max(b.high for b in opening)
    lo = min(b.low for b in opening)
    if hi - lo < MIN_STOP:
        return "sub_tick_range"

    es = f.entry_slip_cents / 100.0
    ss = f.stop_slip_cents / 100.0
    pen = f.min_penetration_cents / 100.0

    for i in range(OR_BARS, CUTOFF_BAR):
        bar = s.bars[i]
        broke_up = bar.high >= hi
        broke_dn = bar.low <= lo
        if not (broke_up or broke_dn):
            continue
        direction = 1 if broke_up else -1
        level = hi if direction > 0 else lo
        # did price go far enough past the level for a resting order to fill?
        penetration = (bar.high - hi) if direction > 0 else (lo - bar.low)
        if pen > 0 and penetration < pen:
            continue
        fill_bar = i + f.delay_bars
        if fill_bar >= len(s.bars):
            return "no_breakout"
        if f.delay_bars:
            entry = s.bars[fill_bar].open
        else:
            entry = (max(level, bar.open) if direction > 0
                     else min(level, bar.open))
        entry += direction * es
        stop = lo if direction > 0 else hi
        risk = (entry - stop) * direction
        if risk < MIN_STOP:
            return "sub_tick_range"
        target = entry + direction * TARGET_R * risk

        exit_px, reason, exit_bar = None, "", -1
        for j in range(fill_bar, len(s.bars)):
            b = s.bars[j]
            hit_stop = b.low <= stop if direction > 0 else b.high >= stop
            hit_tgt = b.high >= target if direction > 0 else b.low <= target
            if hit_stop:
                px = stop
                if f.honest_gapped_stop:
                    # a bar that opened beyond the stop fills at its open
                    px = min(stop, b.open) if direction > 0 else max(stop, b.open)
                px -= direction * ss
                exit_px, reason, exit_bar = px, "stop", j
                break
            if hit_tgt:
                exit_px, reason, exit_bar = target, "target", j
                break
        if exit_px is None:
            exit_px, reason, exit_bar = s.bars[-1].close, "close", len(s.bars) - 1
        return {
            "symbol": s.symbol, "day": s.day, "direction": direction,
            "entry": entry, "risk": risk,
            "gross_r": (exit_px - entry) * direction / risk,
            "exit_reason": reason, "bars_to_exit": exit_bar - fill_bar + 1,
            "burden": 0.01 / risk,
        }
    return "no_breakout"


def build(panel, f: Frictions, *, seed: int = 816):
    """Every trade the scenario produces, plus what it removed and why."""
    rng = random.Random(seed)
    out, skipped = [], {"short_session": 0, "sub_tick_range": 0,
                        "no_breakout": 0, "outage": 0}
    for symbol, days in panel.items():
        lost: set[str] = set()
        if f.outage_share > 0:
            n_blocks = max(1, int(len(days) * f.outage_share
                                  / max(1, f.outage_block_days)))
            for _ in range(n_blocks):
                start = rng.randrange(max(1, len(days) - f.outage_block_days))
                for k in range(start, min(len(days),
                                          start + f.outage_block_days)):
                    lost.add(days[k].day)
        for s in days:
            if s.day in lost:
                skipped["outage"] += 1
                continue
            r = run_session(s, f)
            if isinstance(r, str):
                skipped[r] += 1
                continue
            r["symbol"] = symbol
            out.append(r)
    return out, skipped


# What no amount of tape can answer, and what would answer it.
UNMEASURABLE = [
    {"risk": "the quoted spread at the moment of the breakout",
     "why_not": "the tape is trade-derived OHLC and carries no quotes at any "
                "resolution the vendor serves",
     "what_would_settle_it": "level-1 NBBO history over 10:00-11:00 Eastern",
     "handled_here_by": "sweeping entry and stop slippage from 0 to 2 cents, "
                        "which brackets any plausible half-spread on these "
                        "instruments"},
    {"risk": "queue position of a resting stop order",
     "why_not": "fill probability at a touched level depends on depth there, "
                "which bars do not record",
     "what_would_settle_it": "level-2 depth, or the trader's own fill log",
     "handled_here_by": "the minimum-penetration scenarios, which delete the "
                        "trades where a resting order most plausibly missed"},
    {"risk": "platform-specific failure modes (NT8 disconnects, order "
             "rejects, rollover handling)",
     "why_not": "these are properties of software that is not yet written",
     "what_would_settle_it": "a paper-traded deployment producing a real "
                             "order log",
     "handled_here_by": "the outage scenarios, which bound the cost of "
                        "losing whole blocks of sessions"},
]
