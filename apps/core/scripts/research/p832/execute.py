"""P832 — an execution simulator where cost is a fill price, not a deduction.

Why this module exists, and what it fixes
-----------------------------------------
P831 measured entry slippage as the signed distance from the trigger
level to the close of the second in which price crossed it, found
0.8652 bp against the 0.1734 the programme had been charging, and
deducted the difference. That took the edge to zero and produced
verdict D.

That deduction has a problem. For a long breakout, the gap from the
trigger level to the close of the triggering second is positive
largely BECAUSE PRICE KEPT GOING -- which is the continuation the
strategy exists to capture. A stop order resting at the level fills
at the level, not one second later. So part of that 0.8652 bp is
post-trigger drift, and charging it as an adverse cost deducts the
signal and the cost in one move.

This is the programme's recurring failure mode wearing new clothes:
a quantity appearing on both sides of a comparison. It has now been
sighted in P819 (four times), P820, P821 (three times), P822, P826,
P827's targets, and -- if this module is right -- P831's slippage.

THE FIX IS STRUCTURAL, NOT A CORRECTION FACTOR
----------------------------------------------
Nothing here deducts a slippage figure. Instead:

  1. An order is placed at a level.
  2. It fills, or does not, at a price determined by an explicit
     convention and the actual one-second tape.
  3. The trade's stop and target are anchored TO THAT FILL.
  4. The trade is then run forward on the same price path.

A worse fill is therefore punished the way reality punishes it -- the
whole bracket shifts into the path, so the stop sits closer to price
and the target further -- rather than by subtracting a number. And a
fill that is worse because price ran away cannot be charged twice,
because the run-away is in the path that the trade is then exposed
to.

Resolution is one-second where one-second exists
------------------------------------------------
The entry and the first sixty-plus minutes resolve on the one-second
tape, which removes the intrabar ambiguity that P828 had to handle
with a conservative convention. After the one-second window ends at
11:00 the trade hands off to five-minute bars and the conservative
convention resumes there, because a five-minute bar reports its high
and low but not their order.

What this costs in sample size
------------------------------
The one-second archive runs from 2025-09 for CME futures and 2026-04
for the rest, so this milestone has roughly two thousand trades
rather than the panel's thirty-seven thousand, and all of them are
recent. Every execution result here is a statement about 2026
microstructure. That is a hard limit of the vendor's archive and it
is stated with each result rather than buried.
"""

from __future__ import annotations

TARGET_R = 1.0
LAST_BAR = 77              # the five-minute bar the rule times out on


def find_trigger(c1, h1, l1, el, lo_idx, level: float, d: int):
    """The first second at or after `lo_idx` whose range contains `level`.

    Returns the index, or None if the level is never reached inside the
    one-second window.
    """
    n = len(el)
    for i in range(lo_idx, n):
        if d > 0 and h1[i] >= level:
            return i
        if d < 0 and l1[i] <= level:
            return i
    return None


def fill_price(kind: str, c1, h1, l1, o1, i: int, level: float, d: int,
               spread_bp: float, delay_s: int = 0, el=None,
               limit_bp: float = 0.0):
    """The price an order of `kind` actually gets, or None for no fill.

    `d` is +1 for a long. All `_bp` arguments are basis points of
    price. A positive return for a long means a price ABOVE the level,
    which is adverse.

    The conventions, and what each represents:

    * `level` -- the trigger level exactly. What a resting stop order
      gets when there is depth at the level and no gap through it.
      Idealised, and the right baseline to measure everything else
      against.
    * `level_spread` -- the level plus half the instrument's measured
      effective spread. What a market order pays relative to the mid,
      and the honest floor for a stop-market order.
    * `second_close` -- the close of the triggering second. This is
      what P831's deduction amounted to, and it is one second of
      post-trigger drift rather than a fill.
    * `second_extreme` -- the adverse extreme of the triggering
      second. A true pessimistic bound: a market order could fill
      anywhere in that second's range.
    * `next_open` -- the open of the second after the trigger. A
      one-second latency model, which is what P823 was measuring.
    * `delay` -- the close of the second `delay_s` after the trigger.
    * `stop_limit` -- fills at the level only if the triggering
      second's adverse extreme stayed within `limit_bp` of it;
      otherwise the order is not filled and the trade does not happen.
      This is the "do not chase" order.
    * `marketable_limit` -- fills at the better of the level plus
      `limit_bp` and the second's adverse extreme; no fill if the
      whole second was beyond the limit.
    * `passive_limit` -- rests a limit AT the level after the break
      and fills only if price returns to it within the window. Prices
      well, misses often.
    """
    n = len(el) if el is not None else len(c1)
    half = 0.5 * spread_bp * level / 1e4
    lim = limit_bp * level / 1e4

    if kind == "level":
        return level
    if kind == "level_spread":
        return level + d * half
    if kind == "second_close":
        return c1[i]
    if kind == "second_extreme":
        return (h1[i] if d > 0 else l1[i])
    if kind == "next_open":
        return o1[i + 1] if i + 1 < n else c1[i]
    if kind == "delay":
        j = i
        t0 = el[i]
        while j + 1 < n and el[j + 1] <= t0 + delay_s:
            j += 1
        return c1[j]
    if kind == "stop_limit":
        adverse = (h1[i] - level) if d > 0 else (level - l1[i])
        if adverse > lim:
            return None            # price blew through; stand aside
        return level + d * half
    if kind == "marketable_limit":
        cap = level + d * lim
        best = (min(cap, h1[i]) if d > 0 else max(cap, l1[i]))
        # No fill if the entire second traded beyond the limit.
        if d > 0 and l1[i] > cap:
            return None
        if d < 0 and h1[i] < cap:
            return None
        return best
    if kind == "passive_limit":
        # After the break, insist on the level. Fill only if price
        # comes back to it.
        for j in range(i + 1, n):
            if d > 0 and l1[j] <= level:
                return level
            if d < 0 and h1[j] >= level:
                return level
        return None
    raise ValueError(f"unknown fill convention {kind!r}")


def resolve(c1, h1, l1, el, start: int, fill: float, risk: float, d: int,
            sess, bar_after: int):
    """Run the bracket forward: one second first, five minutes after.

    Returns (R, why). The stop and target are anchored to `fill`, so a
    worse fill moves the whole bracket into the price path rather than
    being charged as a fee.
    """
    stop = fill - d * risk
    targ = fill + d * risk * TARGET_R

    # --- the one-second leg -------------------------------------------
    n = len(el)
    for i in range(start, n):
        hit_stop = (l1[i] <= stop) if d > 0 else (h1[i] >= stop)
        hit_targ = (h1[i] >= targ) if d > 0 else (l1[i] <= targ)
        if hit_stop and hit_targ:
            # Both inside one second. The second's own direction
            # decides, which is the convention P828 established the
            # panel uses for an ambiguous bar.
            return ((TARGET_R, "target") if (c1[i] - o1_safe(c1, i)) * d > 0
                    else (-1.0, "stop"))
        if hit_stop:
            return -1.0, "stop"
        if hit_targ:
            return TARGET_R, "target"

    # --- the five-minute leg ------------------------------------------
    h5, l5, c5 = sess.h, sess.l, sess.c
    for j in range(bar_after, min(len(h5), LAST_BAR + 1)):
        hs = (l5[j] <= stop) if d > 0 else (h5[j] >= stop)
        ht = (h5[j] >= targ) if d > 0 else (l5[j] <= targ)
        if hs and ht:
            return -1.0, "stop"          # ambiguous bar: charge the stop
        if hs:
            return -1.0, "stop"
        if ht:
            return TARGET_R, "target"
    last = min(len(c5), LAST_BAR + 1) - 1
    if last < bar_after:
        return None
    return d * (c5[last] - fill) / risk, "time"


def o1_safe(c1, i: int) -> float:
    """The previous second's close, as a stand-in for this one's open."""
    return c1[i - 1] if i > 0 else c1[i]
