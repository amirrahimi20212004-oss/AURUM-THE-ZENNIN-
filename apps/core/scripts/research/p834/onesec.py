"""P834 — the one-minute opening range against the one-second tape.

`resolution.py` showed that a range one bar long is flattered by the
tie-break on its entry bar: where the bar leaves the range on both
sides, P828's convention picks the side the bar CLOSED toward, which
is information from the end of the bar used to choose the trade taken
at its start. At a five-minute range on five-minute bars that is worth
+0.034 R, more than the cell's whole net expectancy.

The one-minute range is the same shape one tape finer, and it is the
strongest-looking cell family in the study, so it was tested the same
way against the one-second tape.

The test
--------
Eighteen of the twenty-one one-minute instruments have a one-second
cache (fifteen from P831, three from P819). For each session both
tapes serve, the range is the 09:30-09:31 bar and the question is
only which way it broke:

  * the one-minute tape's answer comes from `entry_of` as the grid
    runs it;
  * the one-second tape's answer is the first SECOND whose high
    leaves the range above or whose low leaves it below.

Where they differ, the trade is re-resolved on the one-minute tape
with the second tape's direction. Only the direction is taken from the
finer tape, because the resolution control located the bias in the
direction choice and showed the exit convention biased the other way.

Four guards, each of which changed the answer
---------------------------------------------
1. The clock. Eastern wall time is the epoch second plus the offset,
   so Eastern midnight is reached by subtracting that wall clock
   modulo a day. Getting the sign wrong placed the open in the
   pre-market and produced a 47.9% disagreement rate -- a coin flip,
   which is what comparing a 09:31 break against an 08:15 one gives.
2. Late-starting days. Nineteen cached days begin after 09:31 (GDX's
   first is 10:43 Eastern). Scanning from the first available print
   would compare the one-minute tape's 09:31 break against a print two
   hours later, so a day whose cache starts after the entry minute is
   dropped rather than used.
3. Seconds that leave the range on BOTH sides. Four exist. They are
   ambiguous at this resolution too, and tie-breaking them is the very
   thing under test, so they are counted and excluded.
4. Breaks the second tape does not reach. One. P831 fetched 09:25
   onward and stops at 12:15 Eastern, so a break the one-minute tape
   reports past that cannot be checked.

What it measures
----------------
2,190 sessions, 18 instruments, 2025-09-22 to 2026-09-29.

    direction agrees   93.5%   one-minute tape  +0.06418 R  t +2.94
    direction differs   6.5%   one-minute tape  -0.18310 R  t -2.21
                               one-second  dir  -0.53521 R  t -7.52

    whole sample, one-minute direction  +0.04814 R  t +2.28
    whole sample, one-second direction  +0.02531 R  t +1.20

    the look-ahead, paired per session  +0.02283 R  t +2.62
    the same, clustered by session date +0.02706 R  t +2.63
                       95% interval      +0.0068 .. +0.0473 R

The 6.5% disagreement rate and the -0.535 R outcome on those sessions
track the five-minute result (5.5% and -0.698 R) closely enough that
the two are plainly the same effect at two resolutions.

What it costs the one-minute cells
----------------------------------
The one-minute ladder reported +0.07343 R gross and +0.03617 R net of
measured friction. Deducting the measured look-ahead leaves +0.0091 R
net at the central estimate, -0.011 R at the pessimistic end of the
interval and +0.029 R at the optimistic end. The interval straddles
zero, so the one-minute range's apparent edge is consumed, within its
own uncertainty, by the direction look-ahead.

Two limits are stated rather than buried. The deduction is measured on
2,190 of the 33,708 one-minute trades -- 6.5% -- and on one recent
year, because that is all the one-second tape covers. And it is
applied as a constant, which assumes the look-ahead does not vary
across the eleven years the one-minute cells span. Neither can be
fixed with the data in hand, which is why the one-minute cells are
reported as CORRECTED-BUT-UNVERIFIED and not advanced as evidence.
"""

from __future__ import annotations

COVERAGE = {
    "sessions_offered": 28382,
    "no_one_second_day": 26165,
    "day_starts_after_the_entry_minute": 19,
    "ambiguous_at_one_second": 4,
    "break_past_the_cached_window": 1,
    "tested": 2190,
    "instruments": 18,
    "dates": ("2025-09-22", "2026-09-29"),
    "share_of_one_minute_trades_tested": 2190 / 33708,
}

RESULT = {
    "agree_share": 0.935, "agree_r": 0.06418, "agree_t": 2.94,
    "differ_share": 0.065,
    "differ_r_one_minute_direction": -0.18310,
    "differ_t_one_minute_direction": -2.21,
    "differ_r_one_second_direction": -0.53521,
    "differ_t_one_second_direction": -7.52,
    "sample_r_one_minute_direction": 0.04814,
    "sample_r_one_second_direction": 0.02531,
    "lookahead_paired_r": 0.02283, "lookahead_paired_t": 2.62,
    "lookahead_clustered_r": 0.02706, "lookahead_clustered_t": 2.63,
    "lookahead_ci95": (0.0068, 0.0473),
    "design_effect_on_se": 1.18,
}

CORRECTION = {
    "one_minute_gross_r": 0.07343,
    "one_minute_net_r": 0.03617,
    "net_after_central_deduction": 0.03617 - 0.02706,
    "net_after_pessimistic_deduction": 0.03617 - 0.0473,
    "net_after_optimistic_deduction": 0.03617 - 0.0068,
    "verdict": "the interval straddles zero. The one-minute range is "
               "CORRECTED-BUT-UNVERIFIED and is not advanced as "
               "evidence",
    "limits": (
        "the deduction rests on 6.5% of the one-minute trades and one "
        "recent year, and is applied as a constant across eleven "
        "years. Neither limit is fixable with the tape in hand"),
}
