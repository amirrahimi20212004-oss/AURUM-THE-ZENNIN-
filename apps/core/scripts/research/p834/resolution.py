"""P834 — the opening-range ladder measures bar resolution, not range.

What this records
-----------------
Phase 2 sweeps the opening range over 1, 5, 15, 30 and 60 minutes with
every other part of the rule frozen. The pooled gross expectancy came
out monotone in the wrong direction for a story about range length:

    OR  1m  +0.07343 R   (one 1-minute bar,  21 cells,  33,708 trades)
    OR  5m  +0.03609 R   (one 5-minute bar,  43 cells, 137,129 trades)
    OR 15m  +0.00571 R   (three 5-minute bars)
    OR 30m  +0.01027 R   (six 5-minute bars)
    OR 60m  +0.00541 R   (twelve 5-minute bars)

The two shortest ranges are the two that occupy a SINGLE BAR of their
own tape, and they are the two that look like an edge. That is the
shape of an artefact, not of an effect, so the ladder was re-run as a
control before any of it was believed.

The control
-----------
Twenty-one instruments have both a one-minute and a five-minute tape.
For each, the 5, 15, 30 and 60-minute ranges were run on BOTH tapes
and compared on the sessions both tapes serve -- the range held fixed,
only the resolution moved.

    range   cells   mean(1m tape - 5m tape)      t   lower on 1m
      5       21            -0.03424          -12.44     21/21
     15       21            -0.00390           -4.29     16/21
     30       21            -0.00210           -2.57     15/21
     60       21            -0.00030           -0.67     11/21

The penalty for seeing the session properly is a near-perfect function
of how few bars make up the range. At one bar it is -0.034 R, which is
larger than the entire net expectancy of the cell. At twelve bars it
is zero.

The mechanism, measured rather than assumed
-------------------------------------------
The exit convention cannot be the cause. `evaluate` checks the stop
before the target, so a bar touching both resolves as a loss, which
makes a COARSER bar more pessimistic, not less. The direction is
wrong.

It is the entry. On 33,699 paired sessions at a five-minute range:

    direction agrees   94.5%   5m tape +0.03526 R   1m tape +0.03887 R
    direction differs   5.5%   5m tape -0.02133 R   1m tape -0.69837 R

On the 5.5% of sessions where the two tapes disagree about which way
the range broke, the one-minute tape loses 0.698 R and the five-minute
tape loses 0.021 R. Those sessions carry 110% of the total gap -- more
than all of it, because on the agreeing 94.5% the coarse tape is
slightly conservative, exactly as the stop-first convention predicts.

Those are the whipsaw sessions: price leaves the range on one side,
comes back, and leaves on the other. The honest trade is the first
break and it loses almost certainly (-0.698 R, t -42.3). The coarse
tape does not have to take it, because a five-minute bar that breaks
both sides does not say which came first, and P828's convention breaks
the tie by the bar's own CLOSE -- five minutes of information that
does not exist at the moment of the break. It picks the surviving side
about as often as a coin would pick the winning one.

So the five-minute opening range read off five-minute bars is not
conservative, as P828's convention was designed to be, and it is not
nearly unbiased. It is systematically flattered by +0.034 R on a cell
whose net expectancy is +0.021 R.

What this costs the study
-------------------------
1. The 5-minute-range cells on the five-minute tape are not evidence.
   Twenty-one of the 43 can be re-measured on the one-minute tape and
   are; the other 22 have no finer tape and are reported unmeasurable.

2. The 1-minute-range cells are a one-bar range on their own tape and
   are structurally identical. They are the strongest-looking cells in
   the whole family and they are the least trustworthy. They are
   tested one level finer, against the one-second tape, in `onesec.py`.

3. The 15, 30 and 60-minute cells stand. At three bars the bias is
   -0.004 R against the coarse tape and at twelve bars it is zero, so
   the five-minute tape is slightly conservative there rather than
   flattering, and no correction is applied in a direction that would
   help.

This is P809's intrabar-resolution problem arriving at a place nobody
had looked: not in the exit, which P809 did check and which is
conservative here, but in the choice of DIRECTION on the entry bar.
It is also the ninth sighting of this programme's recurring failure
mode in a new costume. The quantity on both sides of the comparison is
the entry bar: it is used to decide which way to trade AND to decide
whether that trade worked.
"""

from __future__ import annotations

LADDER_GROSS_R = {1: 0.07343, 5: 0.03609, 15: 0.00571, 30: 0.01027,
                  60: 0.00541}
LADDER_NET_R = {1: 0.03617, 5: 0.02050, 15: -0.00083, 30: 0.00260,
                60: 0.00452}
LADDER_BARS_OF_OWN_TAPE = {1: 1, 5: 1, 15: 3, 30: 6, 60: 12}

CONTROL = {
    5: {"cells": 21, "gap_r": -0.03424, "t": -12.44, "lower_on_1m": 21},
    15: {"cells": 21, "gap_r": -0.00390, "t": -4.29, "lower_on_1m": 16},
    30: {"cells": 21, "gap_r": -0.00210, "t": -2.57, "lower_on_1m": 15},
    60: {"cells": 21, "gap_r": -0.00030, "t": -0.67, "lower_on_1m": 11},
    "paired_cells": 84, "pooled_gap_r": -0.01014, "pooled_t": -5.94,
}

MECHANISM = {
    "paired_sessions": 33699,
    "agree_share": 0.945, "agree_5m_r": 0.03526, "agree_1m_r": 0.03887,
    "differ_share": 0.055, "differ_5m_r": -0.02133,
    "differ_1m_r": -0.69837, "differ_1m_t": -42.32,
    "share_of_gap_from_differing_sessions": 1.10,
    "cause": "P828's tie-break resolves a both-sides entry bar by the "
             "bar's CLOSE direction, which is information from the end "
             "of the bar being used to choose the trade taken at its "
             "start",
    "why_not_the_exit": "`evaluate` checks the stop before the target, "
                        "so a coarser bar resolves more ambiguous bars "
                        "as losses. That biases the coarse tape DOWN, "
                        "which is the opposite of what is seen",
}

STATUS = {
    1: "SUSPECT -- one bar of its own tape, tested against the "
       "one-second tape in onesec.py",
    5: "SUSPECT -- one bar of its own tape. Re-measured on the "
       "one-minute tape for 21 of 43 instruments; the other 22 have no "
       "finer tape and are reported unmeasurable",
    15: "STANDS -- three bars, coarse tape conservative by 0.004 R",
    30: "STANDS -- six bars, coarse tape conservative by 0.002 R",
    60: "STANDS -- twelve bars, no measurable difference",
}
