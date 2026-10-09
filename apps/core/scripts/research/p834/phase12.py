"""P834 Phases 1 and 2 — instrument and timeframe discovery.

What ran
--------
The pre-registered grid: 52 canonical instruments x four five-minute
opening-range lengths, plus 28 instruments with a one-minute tape at a
one-minute range. 236 cells were counted before the first was run; the
cache served 193 of them, 574,523 trades across 43 instruments. Nine
instruments produced nothing -- DE30/EUR, EU50/EUR, HK33/HKD,
JP225/USD, UK100/GBP, CORN/USD, SOYBN/USD, SUGAR/USD and WHEAT/USD --
because the cache holds no 09:30-Eastern session for them. They are
reported absent, never as absent of effect.

What the two controls took away
-------------------------------
`resolution.py` and `onesec.py` are the substance of this phase, and
they were not in the plan. They had to be run because the Phase 2
ladder came out monotone in the number of BARS making up the range
rather than in its length, and the two cells that looked like an edge
were the two that occupy a single bar of their own tape.

Before the controls:

    OR  1m   gross +0.07343 R   net +0.03617 R   t  +6.55
    OR  5m   gross +0.03609 R   net +0.02050 R   t  +6.88
    OR 15m   gross +0.00571 R   net -0.00083 R   t  -0.31
    OR 30m   gross +0.01027 R   net +0.00260 R   t  +1.10
    OR 60m   gross +0.00541 R   net +0.00452 R   t  +2.39

After them:

    OR  1m   net +0.00911 R   corrected, unverified
    OR  5m   net -0.00187 R   21 cells re-measured, 22 unmeasurable
    OR 15m   net -0.00083 R   stands
    OR 30m   net +0.00260 R   stands
    OR 60m   net +0.00452 R   stands

The ladder is flat. The entire "shorter range is better" pattern that
P811 and P818 both reported was the entry bar being used twice -- once
to choose the direction and once to score it.

The family after the controls
-----------------------------
    stands                129 cells   15, 30 and 60-minute ranges
    re-measured            21 cells   5-minute range on the 1m tape
    unmeasurable           22 cells   5-minute range, no finer tape
    corrected-unverified   21 cells   1-minute range

Of the 193, 113 are evidence-grade: a spread P831 measured on the
one-second tape AND a bar count the resolution control cleared. The
other 80 are reported in full and excluded from the ranking, because a
cell whose verdict rests on a borrowed spread or on an uncorrected
look-ahead is not evidence.

The ranking, on discovery alone as pre-registered
-------------------------------------------------
    cell            n     net R      t  disc t   val R   hold R  ann R
    SOXL 60      2409   0.04061   3.81    3.40  +0.055  -0.003   5.75
    SOXL 30      2548   0.03987   3.04    3.32  +0.018  +0.018   5.98
    GDX  60      4165   0.02009   2.54    3.01  -0.011  +0.005   4.40
    GDX  30      4435   0.02264   2.28    2.47  -0.017  +0.027   5.29
    XPT/USD 15   2282   0.02190   1.17    1.69  +0.047  -0.044   4.54
    XPD/USD 15   1572   0.01560   0.69    1.66  +0.034  -0.045   2.23
    US2000/USD 30 2645  0.03937   2.80    1.62  +0.001  +0.091   9.47
    SOXL 15      2589   0.03502   2.26    1.56  +0.057  +0.009   5.33

The pre-registered winner is SOXL at a sixty-minute range, and it
FAILS the pre-registered transfer bar: validation +0.055 R, holdout
-0.003 R. The bar was "positive on validation AND on holdout, chosen
on discovery alone", and it is not met.

One cell does meet it: SOXL at a thirty-minute range, second on
discovery at t +3.32, positive on validation (+0.018) and on holdout
(+0.018). It is the only candidate the ranking produces and it goes to
the placebo in Phase 6 as the single thing worth testing.

Four facts about the ranking that bear on reading it
----------------------------------------------------
1. Fourteen of the 21 one-minute cells have NO discovery data at all.
   The one-minute tape begins 2021-01-04 for them, which is the first
   day of validation, so the pre-registered ranking cannot rank them.
   Their t-statistics are in-sample over the two later splits, which
   is why US2000/USD and IWM at a one-minute range top the flagged
   table and mean nothing.

2. Instrument coverage is not era coverage. SOXL starts 2010 and
   US2000/USD 2016; GDX, GLD, HYG and the ETFs start 2008. A cell's
   discovery split is whatever of 2008-2020 its tape covers, so the
   discovery t's are not computed on a common period.

3. Nothing here is day-clustered yet. Instruments share sessions and
   P830 measured a design effect of 3.47 on ETFs; this programme
   measured 3.15 on a sixteen-instrument panel. A cell's OWN t needs
   no correction -- it takes at most one trade per session, verified
   on all 193 cells -- but the pooled ladder figures above are
   inflated and are not evidence.

4. The friction charge is the P831/P832/P833 chain: the round-trip
   spread measured per instrument on the one-second tape, no separate
   entry slippage because a resting stop's fill IS the half-spread
   already inside it, and 0.3107 bp per trade for the stop exit.
"""

from __future__ import annotations

RAN = {
    "cells_precounted": 236, "cells_served": 193, "trades": 574523,
    "instruments": 43,
    "absent": ("DE30/EUR", "EU50/EUR", "HK33/HKD", "JP225/USD",
               "UK100/GBP", "CORN/USD", "SOYBN/USD", "SUGAR/USD",
               "WHEAT/USD"),
    "absent_note": "no 09:30-Eastern session in the cache. Reported "
                   "absent, never as absent of effect",
}

LADDER_BEFORE = {1: 0.03617, 5: 0.02050, 15: -0.00083, 30: 0.00260,
                 60: 0.00452}
LADDER_AFTER = {1: 0.00911, 5: -0.00187, 15: -0.00083, 30: 0.00260,
                60: 0.00452}

FAMILY = {"stands": 129, "remeasured": 21, "unmeasurable": 22,
          "corrected_unverified": 21, "evidence_grade": 113}

RANKED = (
    {"cell": "SOXL/60", "n": 2409, "net_r": 0.04061, "t": 3.81,
     "disc_t": 3.40, "val_r": 0.05506, "hold_r": -0.00276,
     "sharpe_like": 0.0776, "annual_r": 5.754, "years": (2010, 2026),
     "transfer": "FAILS -- holdout negative"},
    {"cell": "SOXL/30", "n": 2548, "net_r": 0.03987, "t": 3.04,
     "disc_t": 3.32, "val_r": 0.01799, "hold_r": 0.01849,
     "sharpe_like": 0.0601, "annual_r": 5.975, "years": (2010, 2026),
     "transfer": "PASSES -- the only cell that does"},
    {"cell": "GDX/60", "n": 4165, "net_r": 0.02009, "t": 2.54,
     "disc_t": 3.01, "val_r": -0.01080, "hold_r": 0.00525,
     "sharpe_like": 0.0393, "annual_r": 4.404, "years": (2008, 2026),
     "transfer": "FAILS -- validation negative"},
    {"cell": "GDX/30", "n": 4435, "net_r": 0.02264, "t": 2.28,
     "disc_t": 2.47, "val_r": -0.01694, "hold_r": 0.02743,
     "sharpe_like": 0.0342, "annual_r": 5.285, "years": (2008, 2026),
     "transfer": "FAILS -- validation negative"},
    {"cell": "XPT/USD/15", "n": 2282, "net_r": 0.02190, "t": 1.17,
     "disc_t": 1.69, "val_r": 0.04703, "hold_r": -0.04380,
     "sharpe_like": 0.0246, "annual_r": 4.543, "years": (2016, 2026),
     "transfer": "FAILS -- holdout negative"},
    {"cell": "XPD/USD/15", "n": 1572, "net_r": 0.01560, "t": 0.69,
     "disc_t": 1.66, "val_r": 0.03419, "hold_r": -0.04502,
     "sharpe_like": 0.0174, "annual_r": 2.230, "years": (2016, 2026),
     "transfer": "FAILS -- holdout negative"},
    {"cell": "US2000/USD/30", "n": 2645, "net_r": 0.03937, "t": 2.80,
     "disc_t": 1.62, "val_r": 0.00130, "hold_r": 0.09058,
     "sharpe_like": 0.0544, "annual_r": 9.466, "years": (2016, 2026),
     "transfer": "passes, but ranks seventh on discovery"},
    {"cell": "SOXL/15", "n": 2589, "net_r": 0.03502, "t": 2.26,
     "disc_t": 1.56, "val_r": 0.05678, "hold_r": 0.00860,
     "sharpe_like": 0.0444, "annual_r": 5.333, "years": (2010, 2026),
     "transfer": "passes, but ranks eighth on discovery"},
)

CAVEATS = (
    "fourteen of the 21 one-minute cells have no discovery data at "
    "all -- their tape begins on the first day of validation -- so "
    "the pre-registered ranking cannot rank them and their "
    "t-statistics are in-sample",
    "a cell's discovery split is whatever of 2008-2020 its own tape "
    "covers, so the discovery t's are not computed on a common period",
    "a cell's own t needs no cluster correction: it takes at most one "
    "trade per session, verified on all 193 cells. The POOLED ladder "
    "figures are not day-clustered and are not evidence",
    "friction is the P831/P832/P833 chain: measured round-trip spread, "
    "no separate entry slippage, 0.3107 bp per trade for the stop exit",
)
