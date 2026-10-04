"""P820 Phase 2 — structures that pay for movement rather than for a call.

The programme's position after P819 is that the sign of the next move is
unknowable and its size is partly knowable. A rule whose payoff is
linear in the *signed* move cannot use that, which is why the reference
rule's outcome runs the wrong way across predicted magnitude: a bigger
move with a random sign is a faster stop-out half the time.

What can use it is a payoff that is a function of the *unsigned* move.
On a futures or CFD account there are no options, so a symmetric payoff
has to be built out of stop orders, and there is exactly one way:

    **stop and reverse.** Rest a buy-stop above the range and a
    sell-stop below it. Whichever fills, trade it. If it stops out,
    price has by construction travelled back across the range, so the
    opposite order is now live — take it. Repeat to a leg limit.

The payoff of that structure is approximately |move| minus one range
width per reversal, which is a synthetic straddle: it wins on any
session that goes somewhere and loses on sessions that oscillate. That
is the shape the surviving information is about.

Three families are simulated, all off the same bar walk so the
comparison is exact:

* ``first``      -- one leg, the reference rule, kept as the baseline;
* ``reverse``    -- the synthetic straddle above, to a leg limit;
* ``continue``   -- re-enter the SAME side after a stop, which is the
                    natural control: it costs the same number of
                    commissions and makes the opposite bet, so any
                    advantage of ``reverse`` that is really just "more
                    trades" shows up here too.

Conventions follow P804 and P818 exactly. A bar that touches both stop
and target is a stop. A breakout is exposed from its own bar, because
the fill happens at the first touch of the level and everything beyond
it in that bar comes after. Re-entries are exposed from the bar after
the exit, so one bar cannot both close a leg and open the next at a
price the bar never traded through in that order.
"""

from __future__ import annotations

MODES = ("first", "reverse", "continue")


def or_bounds(s, nb: int):
    hi = max(s.h[i] for i in range(nb))
    lo = min(s.l[i] for i in range(nb))
    return hi, lo, hi - lo


def simulate(s, nb: int, last_bar: int, *, stop_mult: float = 1.0,
             target_r: float = 2.0, mode: str = "first",
             max_legs: int = 2) -> dict:
    """Walk one session and return the structure's total R and its legs.

    R is expressed per unit of the *first* leg's risk, so a two-leg day
    that stops once and targets once reads -1 + target_r rather than
    being rescaled; that keeps the number comparable with every R in
    the programme and makes the leg count visible in the arithmetic
    instead of hidden in a denominator.
    """
    n = len(s.c)
    last = min(last_bar, n - 1)
    if last <= nb:
        return {"ran": False}
    hi, lo, w = or_bounds(s, nb)
    if w <= 0:
        return {"ran": False}
    risk = stop_mult * w
    if risk <= 0:
        return {"ran": False}

    total = 0.0
    legs: list[dict] = []
    i = nb
    blocked = 0          # direction forbidden for the next entry, 0 = none
    while i <= last and len(legs) < max_legs:
        d = fill = None
        while i <= last:
            up = s.h[i] >= hi
            dn = s.l[i] <= lo
            # A bar that takes both edges is ambiguous at five minutes.
            # It is resolved against the trade: the side that would have
            # been entered is the one that is NOT taken, matching the
            # stop-wins convention rather than contradicting it.
            if up and dn:
                i += 1
                continue
            if up and blocked != 1:
                d, fill = 1, max(hi, s.o[i])
                break
            if dn and blocked != -1:
                d, fill = -1, min(lo, s.o[i])
                break
            i += 1
        if d is None:
            break

        stop_px = fill - d * risk
        targ_px = fill + d * target_r * risk
        r = reason = None
        j = i
        while j <= last:
            hit_s = (s.l[j] <= stop_px) if d > 0 else (s.h[j] >= stop_px)
            hit_t = (s.h[j] >= targ_px) if d > 0 else (s.l[j] <= targ_px)
            if hit_s:
                r, reason = -1.0, "stop"
                break
            if hit_t:
                r, reason = target_r, "target"
                break
            j += 1
        if r is None:
            r, reason, j = (s.c[last] - fill) * d / risk, "close", last
        total += r
        legs.append({"dir": d, "bar": i, "exit_bar": j, "r": r,
                     "why": reason})

        if mode == "first" or reason != "stop":
            break
        # Re-entry. `reverse` forbids the side just stopped out of, so
        # the next fill is the opposite edge; `continue` forbids the
        # opposite, so it re-takes the same side.
        blocked = d if mode == "reverse" else -d
        i = j + 1

    return {"ran": True, "r": total, "legs": len(legs), "width": w,
            "detail": legs,
            "why": legs[-1]["why"] if legs else "no_entry"}


def burden(s, nb: int, stop_mult: float) -> float | None:
    """R lost per basis point of round-trip cost, per leg.

    The identity from P816: cost in R is entry / stop width / 1e4. It
    is reported per leg because a two-leg structure pays it twice, and
    that is the whole question about whether a straddle can work.
    """
    _hi, _lo, w = or_bounds(s, nb)
    px = s.c[nb - 1]
    if w <= 0 or px <= 0:
        return None
    return px / (stop_mult * w) / 1e4
