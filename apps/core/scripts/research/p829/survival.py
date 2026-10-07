"""P829 — survival, and the one reason it looks like a discovery.

THE PREMISE, AND A CORRECTION TO IT
-----------------------------------
The brief says most realised value comes from trades that survive
until later in the session, and that time exits beat the nominal
target. The second half is right and the first half is not quite.
P828's exit sweep, held out:

    time_60m      +0.02376 R   <- the BEST exit in the menu
    target_1.5R   +0.01952 R
    time_240m     +0.01843 R
    target_1R     +0.01343 R   <- the incumbent
    close         +0.01513 R

Time exits do beat the nominal target. But the best of them is the
SHORTEST one. "Hold for an hour and go home" beats both "take one R"
and "hold to the close". So the thing to explain is not survival to
the close; it is why the first hour is worth more than the rest of
the session.

THE TRAP THAT MAKES THIS MILESTONE HARD
---------------------------------------
Phase 3 asks for expectancy given survival to five, fifteen, thirty
and sixty minutes. That quantity RISES WITH CERTAINTY on any data
whatsoever, because a trade that has survived has not hit its stop.
Conditioning on survival is conditioning on the absence of the loss.
The curve is arithmetic, not evidence.

The same applies to Phase 1: "early deaths contribute the losses" is
true by definition of death. And to Phase 2: the hazard rate falls
with elapsed time for any process that drifts away from a barrier,
including a driftless one.

So every curve here is reported beside the same curve computed on a
null that keeps everything except the thing being claimed:

  BAR SHUFFLE    the trade's own post-entry bar returns, reordered at
                 random. Identical volatility, identical marginal
                 distribution, identical barriers; only the ORDER is
                 destroyed. If a hazard or conditional-EV curve
                 matches this, the shape is a property of the barrier
                 geometry and the return distribution, not of
                 anything the market did in sequence.
  SIGN FLIP      each bar return's sign flipped at random. Keeps the
                 magnitudes and the arrival of volatility, removes
                 all drift. This is the driftless benchmark the
                 programme has used since P807.

A deviation from those two is the finding. The level is not.

WHAT IS KNOWN WHEN
------------------
P828 established the cost of acting on a bar's close: the decision
lands at the NEXT bar's open, and that delay cost -0.08579 R on the
one occasion it was measured, which was 100% of what the signal was
worth. Every in-trade feature here is therefore stamped with the bar
whose close produced it, and every conditional exit executes one bar
later. The adverse extreme of the execution bar is charged and its
favourable extreme is not credited, which is P828's other correction.
"""

from __future__ import annotations

import random

# Checkpoints in five-minute bars: 5, 10, 15, 20, 30, 45, 60, 90,
# 120, 180, 240 minutes after the fill.
CHECKPOINTS = (1, 2, 3, 4, 6, 9, 12, 18, 24, 36, 48)
CHECK_MIN = tuple(c * 5 for c in CHECKPOINTS)

# Phase 1's five classes, by the bar the trade died on. A trade that
# never dies is a survivor; one that reaches its target is a winner,
# and the two are measured separately because the brief's premise is
# precisely that the second is rare.
CLASSES = ("immediate_death", "early_death", "mid_life",
           "session_survivor", "target_winner")
IMMEDIATE_BARS = 1       # dead on the entry bar or the next
EARLY_BARS = 6           # dead inside the first half hour
MID_BARS = 24            # dead inside the first two hours


def classify(why: str, bar: int) -> str:
    """Which survival class this resolved trade belongs to."""
    if why == "target":
        return "target_winner"
    if why != "stop":
        return "session_survivor"
    if bar <= IMMEDIATE_BARS:
        return "immediate_death"
    if bar <= EARLY_BARS:
        return "early_death"
    if bar <= MID_BARS:
        return "mid_life"
    return "session_survivor"


def bar_returns(p) -> list[float]:
    """Post-entry bar closes as returns off the fill, in price.

    The path's own close series, differenced. Shuffling these and
    rebuilding a price path is what makes the null exact rather than
    modelled: no volatility has to be estimated and no distribution
    has to be assumed.
    """
    out, prev = [], p.entry
    for c in p.c:
        out.append(c - prev)
        prev = c
    return out


class Synthetic:
    """A path rebuilt from reordered or sign-flipped bar returns.

    Carries the same interface the evaluator needs. The highs and
    lows of the original bars cannot be carried over honestly -- a
    reordered sequence has no bars -- so the synthetic path is
    resolved on CLOSES only, and the real path is resolved the same
    way when the two are compared. That makes the comparison exact
    at the cost of ignoring intrabar touches in BOTH arms, which is
    the right trade: an intrabar touch the null cannot have would
    otherwise show up as a finding.
    """

    __slots__ = ("c", "d", "entry", "n")

    def __init__(self, entry: float, d: int, rets: list[float]):
        self.entry, self.d, self.n = entry, d, len(rets)
        px, out = entry, []
        for r in rets:
            px += r
            out.append(px)
        self.c = out


def resolve_on_closes(path, risk: float, target_r: float,
                      last: int | None = None):
    """Stop, target or time-out, decided on bar CLOSES only.

    Used for both the real and the synthetic arms so the two are
    comparable. The stop is checked first on each bar, which is the
    programme's convention everywhere.
    """
    if risk <= 0 or path.n == 0:
        return None
    n = path.n if last is None else min(last, path.n)
    d, e = path.d, path.entry
    for j in range(n):
        r = (path.c[j] - e) * d / risk
        if r <= -1.0:
            return -1.0, "stop", j
        if r >= target_r:
            return target_r, "target", j
    return (path.c[n - 1] - e) * d / risk, "close", n - 1


def shuffled(path, rng: random.Random) -> Synthetic:
    rets = bar_returns(path)
    rng.shuffle(rets)
    return Synthetic(path.entry, path.d, rets)


def sign_flipped(path, rng: random.Random) -> Synthetic:
    rets = [r if rng.random() < 0.5 else -r for r in bar_returns(path)]
    return Synthetic(path.entry, path.d, rets)


def checkpoint_state(path, risk: float, target_r: float):
    """Per-checkpoint in-trade state, each stamped with its own bar.

    At checkpoint k the following are known AT THE CLOSE OF BAR k and
    not before: whether the trade is still open, how far it has gone
    in its favour, how far against, and where it stands now. A
    decision taken on this state executes at bar k+1's open.

    `alive` is deliberately the first field, because every other
    field is conditional on it and reading them without it is how
    the survival trap gets made.
    """
    out = {}
    res = resolve_on_closes(path, risk, target_r)
    death = res[2] if res and res[1] in ("stop", "target") else None
    dead_why = res[1] if res else None
    mfe = mae = 0.0
    for j in range(path.n):
        r = (path.c[j] - path.entry) * path.d / risk
        if r > mfe:
            mfe = r
        if r < mae:
            mae = r
        if j + 1 in CHECKPOINTS:
            alive = death is None or j < death
            out[j + 1] = {
                "alive": alive,
                "mfe": mfe, "mae": mae, "r_now": r,
                "why": None if alive else dead_why,
            }
    for k in CHECKPOINTS:
        if k not in out:
            # the session ended before this checkpoint
            out[k] = None
    return out, res
