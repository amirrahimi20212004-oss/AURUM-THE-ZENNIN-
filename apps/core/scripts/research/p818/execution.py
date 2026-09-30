"""P818 Phase 12 — what the rule is worth once the world is allowed to
go wrong.

Eight failure modes, each re-walked rather than subtracted. That
distinction is the whole point of this module: a delay does not remove
a fixed amount from every trade, it changes *which* trades exist and
where they enter, and the difference between modelling that properly
and charging an average is large enough to reverse a deployment
decision. P816 measured a one-bar delay at a third of the edge; a
subtraction would have called it a rounding error.

**What the eight are, and which are cheap lies.** Slippage, spread
widening and latency are price effects and are modelled exactly.
Partial and missed fills are probabilistic and are drawn from a fixed
seed, so a comparison between scenarios is a comparison of scenarios
rather than of random draws. Outages and feed interruptions are the
two that cannot be honest: their real frequency depends on a broker
this programme has never connected to, so they are run at a declared
rate and reported as a sensitivity rather than as a measurement.

**Tolerance, not a verdict.** The output that matters is not whether a
candidate survives one scenario but the cost at which it dies, because
that number can be checked against a broker's published fee schedule
before a single dollar is risked.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import engine as eng


@dataclass(frozen=True)
class Frictions:
    """One world the rule might have to trade in."""
    name: str
    entry_delay_bars: int = 0       # fills arrive this many bars late
    slippage_bps: float = 0.0       # each side, on top of the base cost
    open_spread_mult: float = 1.0   # extra cost on the first bars
    open_spread_bars: int = 3
    partial_fill_prob: float = 0.0  # got half the size
    missed_fill_prob: float = 0.0   # got nothing
    outage_prob: float = 0.0        # the session never happened
    feed_gap_prob: float = 0.0      # blind from entry; exit at the close
    latency_next_open: bool = False  # fill at the next bar's open


SCENARIOS = (
    Frictions("ideal"),
    Frictions("base slippage", slippage_bps=0.5),
    Frictions("one-bar delay", entry_delay_bars=1),
    Frictions("two-bar delay", entry_delay_bars=2),
    Frictions("next-open latency", latency_next_open=True),
    Frictions("wide at the open", open_spread_mult=3.0),
    Frictions("partial fills 20%", partial_fill_prob=0.20),
    Frictions("missed fills 10%", missed_fill_prob=0.10),
    Frictions("outages 2%", outage_prob=0.02),
    Frictions("feed gaps 3%", feed_gap_prob=0.03),
    Frictions("realistic", entry_delay_bars=1, slippage_bps=0.5,
              open_spread_mult=2.0, partial_fill_prob=0.10,
              missed_fill_prob=0.05, outage_prob=0.01, feed_gap_prob=0.02),
    Frictions("pessimistic", entry_delay_bars=2, slippage_bps=1.5,
              open_spread_mult=3.0, partial_fill_prob=0.25,
              missed_fill_prob=0.15, outage_prob=0.03, feed_gap_prob=0.05),
)


def walk(sessions, f: Frictions, *, or_bars: int, last_bar: int,
         target: float, stop_model: str, entry_logic: str, floor: float,
         atr_by_day: dict, calib: dict, cost_bps: float,
         seed: int = 818) -> dict:
    """The rule under one friction world. Returns gross, net and what broke."""
    from grid import stop_width
    rng = random.Random(seed)
    gross: list[float] = []
    net: list[float] = []
    skipped = {"outage": 0, "missed": 0, "no_entry": 0, "too_tight": 0,
               "delay_past_close": 0}
    for s in sessions:
        if f.outage_prob and rng.random() < f.outage_prob:
            skipped["outage"] += 1
            continue
        n = len(s)
        if or_bars >= n:
            continue
        hi, lo, orvol, avv = eng._or_stats(s, or_bars)
        if hi - lo < floor:
            skipped["too_tight"] += 1
            continue
        got = eng.find_entry(s, or_bars, min(last_bar, n - 1), entry_logic,
                             hi, lo, avv)
        if got is None:
            skipped["no_entry"] += 1
            continue
        if f.missed_fill_prob and rng.random() < f.missed_fill_prob:
            skipped["missed"] += 1
            continue
        i, fill, d, start = got
        # A delay moves both the fill price and the exposure window.
        bump = f.entry_delay_bars + (1 if f.latency_next_open else 0)
        if bump:
            j = i + bump
            if j >= n:
                skipped["delay_past_close"] += 1
                continue
            fill = s.o[j]
            start = j
        if start >= n:
            skipped["delay_past_close"] += 1
            continue
        atr = atr_by_day.get(s.day)
        if not atr:
            continue
        s_or = (fill - (lo if d > 0 else hi)) * d
        if s_or < floor:
            skipped["too_tight"] += 1
            continue
        w = stop_width(stop_model, s_or, atr, orvol, calib)
        if w < floor:
            skipped["too_tight"] += 1
            continue
        if f.feed_gap_prob and rng.random() < f.feed_gap_prob:
            # Blind from the entry: no stop, no target, out at the close.
            r = (s.c[-1] - fill) * d / w
        else:
            rmax, rmin = eng.runners(s, start)
            r, _why, _xb = eng.resolve(fill, d, w, target, rmax, rmin,
                                       s.c[-1])
        size = 0.5 if (f.partial_fill_prob
                       and rng.random() < f.partial_fill_prob) else 1.0
        # Cost in R is the burden — entry over stop width — times the
        # cost in basis points. Widening applies only near the open,
        # which is where the rule does most of its trading.
        c = cost_bps + 2.0 * f.slippage_bps
        if f.open_spread_mult != 1.0 and i < f.open_spread_bars:
            c *= f.open_spread_mult
        burden = fill / w / 1e4
        gross.append(r * size)
        net.append(r * size - c * burden * size)
    if len(gross) < 30:
        return {"name": f.name, "n": len(gross), "usable": False}
    from stats import from_sums
    g = from_sums(len(gross), sum(gross), sum(x * x for x in gross))
    nt = from_sums(len(net), sum(net), sum(x * x for x in net))
    return {"name": f.name, "usable": True, "n": len(gross),
            "gross": round(g["mean"], 5), "t": round(g["t"], 3),
            "net": round(nt["mean"], 5), "net_t": round(nt["t"], 3),
            "skipped": skipped}


def tolerance(sessions, *, or_bars, last_bar, target, stop_model,
              entry_logic, floor, atr_by_day, calib,
              grid=(0, 0.5, 1, 2, 3, 4, 6, 8, 12, 16, 24)) -> dict:
    """The cost in basis points at which this candidate stops making money.

    Reported as a number rather than a pass or a fail, because the
    number can be checked against a real fee schedule and a pass
    cannot.
    """
    base = walk(sessions, Frictions("probe"), or_bars=or_bars,
                last_bar=last_bar, target=target, stop_model=stop_model,
                entry_logic=entry_logic, floor=floor,
                atr_by_day=atr_by_day, calib=calib, cost_bps=0.0)
    if not base.get("usable"):
        return {"ran": False}
    rows = []
    dies_at = None
    for c in grid:
        r = walk(sessions, Frictions("probe"), or_bars=or_bars,
                 last_bar=last_bar, target=target, stop_model=stop_model,
                 entry_logic=entry_logic, floor=floor,
                 atr_by_day=atr_by_day, calib=calib, cost_bps=c)
        rows.append({"cost_bps": c, "net": r.get("net"),
                     "t": r.get("net_t")})
        if dies_at is None and (r.get("net") or -1) <= 0:
            dies_at = c
    return {"ran": True, "gross": base["gross"], "rows": rows,
            "dies_at_bps": dies_at}
