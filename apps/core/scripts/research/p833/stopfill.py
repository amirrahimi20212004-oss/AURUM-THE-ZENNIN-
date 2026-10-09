"""P833 — what a stop order actually gets, and the three prices for it.

The quantity this module exists to settle
-----------------------------------------
P832 ranked stop-exit slippage as the widest remaining uncertainty
that any available action could close: a band of 0.02199 R against a
statistical band of 0.02822 R. Every figure the programme has quoted
for it rested on the exits visible inside a one-second window ending
at 11:00 -- which is 14% of them, and the fast 14%, because a stop hit
early is a stop hit in a moving market.

P831 charged 0.6388 bp after a selection correction. P832 measured
2.1661 bp on 132 visible exits and treated it as an upper bound. Both
were extrapolations across the same hole in the data. This module
works on the afternoon tape, where the other 86% live.

THREE PRICES, NOT ONE
---------------------
A stop exit has three distinguishable prices and conflating them is
how a slippage figure goes wrong:

  TRIGGER      the stop level itself. Where the resting order becomes
               a market order. Known in advance, never paid.

  FIRST        the first price at which a trade could actually occur
  EXECUTABLE   after the trigger. Two cases, and they are
               economically different:

               * TRADED THROUGH -- the breaching second opened on the
                 favourable side of the stop and crossed it during
                 the second. Price was available AT the level, so the
                 first executable price IS the level and what the
                 order pays beyond it is the spread.
               * GAPPED THROUGH -- the second opened already beyond
                 the stop. No price at the level existed in that
                 second. The first executable price is the open, and
                 the distance from the stop to it is a true gap that
                 no order type can avoid.

  REALIZED     the first executable price plus the half-spread the
  FILL         market order crosses to get out.

Separating the gap from the spread matters because they have
different remedies. A spread is a cost of trading that instrument. A
gap is a cost of holding a stop at that level, and it is the only
part a stop-limit order could decline to pay -- at the price of not
exiting at all, which in a barrier problem is worse.

SIGNS
-----
`adverse` is positive when the fill is worse than the stop, for
either direction: adverse = dir * (stop - fill). A long exits by
selling, so filling below its stop is adverse; a short exits by
buying, so filling above its stop is adverse. The R cost is
adverse / risk, by the same burden identity the rest of the
programme uses.
"""

from __future__ import annotations

TIME_EXIT_S = 6 * 3600 + 25 * 60        # 15:55 Eastern, from the bell


def classify(cross: dict, stop: float, d: int) -> str:
    """TRADED or GAPPED, by where the breaching second opened."""
    o = cross["o"]
    # A long's stop is below: gapped means the second opened at or
    # under it. A short's is above: gapped means at or over.
    if d > 0:
        return "gapped" if o <= stop else "traded"
    return "gapped" if o >= stop else "traded"


def prices(cross: dict, stop: float, d: int, spread_bp: float) -> dict:
    """The three prices, and the adverse distance of each from the stop.

    `spread_bp` is the instrument's measured effective spread in basis
    points of price; half of it is crossed on the way out.
    """
    kind = classify(cross, stop, d)
    half = 0.5 * spread_bp * abs(stop) / 1e4
    first = cross["o"] if kind == "gapped" else stop
    realized = first - d * half
    out = {
        "case": kind,
        "trigger": stop,
        "first_executable": first,
        "realized_fill": realized,
        # The decomposition. gap_adverse is zero whenever price was
        # available at the level.
        "gap_adverse": d * (stop - first),
        "spread_adverse": half,
        "total_adverse": d * (stop - realized),
        # The two bounds the tape supports, for comparison with the
        # earlier milestones' figures.
        "to_close_adverse": d * (stop - cross["c"]),
        "to_extreme_adverse": d * (stop - (cross["l"] if d > 0
                                           else cross["h"])),
    }
    return out


def cost_r(adverse: float, risk: float) -> float:
    """Adverse distance converted to R by the burden identity."""
    return adverse / risk if risk > 0 else 0.0


def outcome(ex: dict, d: int, risk: float, spread_bp: float) -> dict:
    """One trade's exit, fully costed. Returns None if unusable.

    Three exit routes:
      * resolved in the morning window -- handled by P832 and not
        re-costed here, flagged so it is never double counted
      * a barrier breached in the afternoon -- priced as above
      * no barrier by 15:55 -- a time exit at the last price, which
        still crosses the half-spread but cannot gap
    """
    if ex.get("resolved_am"):
        return {"route": "morning", "kind": ex["resolved_am"]}
    cross = ex.get("cross")
    fill, stop = ex.get("fill"), ex.get("stop")
    if fill is None or stop is None:
        return None
    half = 0.5 * spread_bp * abs(fill) / 1e4
    if cross is None:
        # Time exit. R from the last price, less the exit half-spread.
        last = ex["last_c"]
        gross = d * (last - fill) / risk
        return {"route": "time", "kind": "time",
                "r_gross": gross,
                "r_net": gross - cost_r(half, risk),
                "exit_cost_r": cost_r(half, risk),
                "at_s": ex.get("last_s")}
    if cross["kind"] == "target":
        # A target is a LIMIT order: it fills at the target or not at
        # all, so it crosses no spread and cannot gap against you.
        return {"route": "afternoon", "kind": "target",
                "r_gross": 1.0, "r_net": 1.0, "exit_cost_r": 0.0,
                "at_s": cross["at_s"]}
    p = prices(cross, stop, d, spread_bp)
    tot = cost_r(p["total_adverse"], risk)
    return {"route": "afternoon", "kind": "stop",
            "r_gross": -1.0, "r_net": -1.0 - tot,
            "exit_cost_r": tot,
            "gap_r": cost_r(p["gap_adverse"], risk),
            "spread_r": cost_r(p["spread_adverse"], risk),
            "to_close_r": cost_r(p["to_close_adverse"], risk),
            "to_extreme_r": cost_r(p["to_extreme_adverse"], risk),
            "case": p["case"], "at_s": cross["at_s"],
            "gap_bp": 1e4 * p["gap_adverse"] / abs(fill),
            "total_bp": 1e4 * p["total_adverse"] / abs(fill),
            "to_close_bp": 1e4 * p["to_close_adverse"] / abs(fill),
            "to_extreme_bp": 1e4 * p["to_extreme_adverse"] / abs(fill)}
