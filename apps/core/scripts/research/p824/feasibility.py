"""P824 — is the remaining execution cost physically removable?

THE ANSWER IS NO, AND THE ARITHMETIC IS SHORT
---------------------------------------------
P823 left a gap of +0.00695 R between what the double holdout delivers
and what t = 2 requires, and suggested execution engineering could
close it. P824 built the floor that engineering runs into.

    double holdout today                 +0.01423 R   (t +1.34)
    double holdout at the physical floor +0.01831 R   (t +1.73)
    what t = 2 requires                  +0.02120 R
    SHORTFALL AT THE FLOOR               -0.00289 R

Driving execution to perfection closes 59% of the gap and stops. The
floor is not a budget that can be squeezed harder; it is one
half-spread on a liquidity-taking entry and one half-spread on the
exits that are market orders, and the only way past it is to rest
instead of cross.

WHY RESTING IS NOT AVAILABLE
----------------------------
P823 reported passive entry as "undetermined" because the stop-market
outcome fell inside its queue bracket. That framing missed the cost
that actually decides it. A resting order at a breakout level does not
get a better price on the same trade -- it gets a DIFFERENT AND WORSE
SET of trades, because it fills when the breakout hesitates and misses
when it runs.

    price improvement from resting       +0.00343 R
    adverse selection it buys            -0.01397 R
    what the 8.6% it misses would have
      returned, taken aggressively       +0.13375 R

Adverse selection is 4.1x the price improvement. It survives a year
split, survives every leave-one-instrument-out (range -0.01742 to
-0.00761, never positive), and beats a placebo that resamples
same-sized subsets at p = 0.0030. Passive execution is not a route to
a cheaper fill for this strategy. It is the single most expensive
thing the strategy could do.

THE COST NOBODY CHARGED
-----------------------
No milestone from P813 to P823 charged commission. At 1% risk on a
50,000 account the position is two or three micro futures contracts,
and a round turn on those is 0.00343 R at retail rates and 0.00823 R
at prop-firm rates. On ES alone retail commission is 0.00654 R, which
is 132% of the entire measured effective spread.

It cannot be engineered away: a tighter venue, a better fill and a
wider stop all leave a fixed fee per contract untouched. Adding it to
the floor:

    spread floor, no commission                     0.00470 R
    + institutional futures commission              0.00566 R
    + retail micro futures commission               0.00813 R
    + prop firm futures commission                  0.01293 R

A prop-firm futures account -- which is the entire point of this
programme -- cannot execute below 0.01293 R per trade, against a
current measured panel cost of 0.01579 R. There is 0.00286 R of
removable cost there against a 0.00695 R gap.

WHAT P824 ALSO DESTROYED
------------------------
Seven stop mechanisms, six entry delays and seven stop locations were
tested, and the best of each looked promising: a trailing stop at
-0.00421 R against -0.01453 for a stop-market, a thirty-second delay
at +0.00121, a three-ATR stop at +0.00233. Read together that is 84
configurations on 1,150 trades.

Chosen on the early period and scored on the late one, the best
configuration went from +0.04341 to -0.02911, and the top five shrank
by -0.06174 R on average. Every one of them is a winner's curse. The
tuning buys +0.00967 R out of sample against the baseline, both still
negative, at t -1.26. None of it is deployable and none of it is in
this module.
"""

from __future__ import annotations

# --- measured, with the evidence grade each one has earned ----------
GAP = {
    "holdout_now": 0.01423, "t_now": 1.34,
    "holdout_at_floor": 0.01831, "t_at_floor": 1.73,
    "required_for_t2": 0.02120,
    "gap_now": 0.02120 - 0.01423,
    "shortfall_at_floor": 0.02120 - 0.01831,
    "share_of_gap_execution_can_close":
        (0.01831 - 0.01423) / (0.02120 - 0.01423),
}

LADDER = {
    0.00: {"p_pass": 0.520, "cost": 0.01579, "holdout": 0.01423, "t": 1.34,
           "p_payout": 0.4570, "p_ruin": 0.524},
    0.25: {"p_pass": 0.528, "cost": 0.01433, "holdout": 0.01511, "t": 1.43,
           "p_payout": 0.4585, "p_ruin": 0.523},
    0.50: {"p_pass": 0.535, "cost": 0.01287, "holdout": 0.01627, "t": 1.54,
           "p_payout": 0.4662, "p_ruin": 0.516},
    0.75: {"p_pass": 0.542, "cost": 0.01142, "holdout": 0.01747, "t": 1.65,
           "p_payout": 0.4723, "p_ruin": 0.506},
    1.00: {"p_pass": 0.546, "cost": 0.00996, "holdout": 0.01831, "t": 1.73,
           "p_payout": 0.4780, "p_ruin": 0.502},
}

ADVERSE_SELECTION = {
    "price_improvement": 0.00343,
    "selection_cost": -0.01397,
    "ratio": 1397 / 343,
    "missed_share": 0.086,
    "missed_would_have_returned": 0.13375,
    "placebo_p": 0.0030,
    "leave_one_out_range": (-0.01742, -0.00761),
    "survives": True,
}

COMMISSION_R = {
    "institutional futures": 0.00096,
    "retail futures (micro)": 0.00343,
    "prop firm (futures)": 0.00823,
    "retail CFD / ETF": 0.0,
}
SPREAD_FLOOR_R = 0.00470

TUNING = {
    "configurations": 84,
    "best_early": 0.04341, "same_config_late": -0.02911,
    "late_t": -1.26, "baseline_late": -0.03878,
    "mean_shrinkage_top5": -0.06174,
    "survives": False,
}

# The panel's 22 non-futures instruments never had their spread
# measured: P822 gave them the MEDIAN of the six that were. Retail CFD
# spreads on FX are routinely wider than the futures equivalent, so
# the cost model is optimistic for 22 of 28 instruments and the true
# gap is likely larger than the one quoted above.
UNMEASURED_INSTRUMENTS = 22
PANEL_INSTRUMENTS = 28


def floor_at(venue: str) -> float:
    return SPREAD_FLOOR_R + COMMISSION_R.get(venue, 0.0)


def decision() -> dict:
    """A, B or C, with the remaining research named."""
    g = GAP
    closable = g["holdout_at_floor"] - g["holdout_now"]
    needed = g["gap_now"]
    return {
        "verdict": "C — COST GAP PARTIALLY REMOVABLE",
        "closable_by_execution_r": closable,
        "gap_r": needed,
        "share_closed": closable / needed,
        "shortfall_r": g["shortfall_at_floor"],
        "why_not_B":
            "execution driven to its physical floor closes 59% of the "
            "gap and stops at t +1.73. The floor is one half-spread in "
            "and one half-spread out, and the only way past it -- "
            "resting instead of crossing -- costs 4.1x what it saves "
            "in adverse selection",
        "why_not_A":
            "59% is not nothing, the selection engine itself survives "
            "every attack at p = 0.0050, and the shortfall of 0.00289 "
            "R is smaller than two of the terms P823 corrected. This "
            "is a near miss, not a dead end",
        "what_would_decide_it": [
            "COMMISSION, which no milestone has charged and which at "
            "prop-firm rates (0.00823 R) is larger than the entire "
            "remaining shortfall. Pricing it properly may flip this "
            "to A on a futures prop account",
            "THE 22 UNMEASURED INSTRUMENTS, which carry the median "
            "spread of the six that were measured. Retail CFD spreads "
            "are wider than that, so the panel cost is optimistic for "
            "79% of the universe",
            "MORE OUT-OF-SAMPLE EVIDENCE: at the floor's effect size, "
            "t = 2 needs about 1.34x the holdout trades currently "
            "available, which is time rather than research",
            "ORDER-BOOK DATA, the one measurement that would settle "
            "whether any passive execution is viable; everything "
            "P823 and P824 could say about it is a bracket",
        ],
        "what_is_NOT_worth_doing": [
            "more parameter search on stops, delays and locations: 84 "
            "configurations were tried and the best shrank by 0.0617 R "
            "out of sample",
            "passive or maker execution: measured, and it costs 4.1x "
            "what it saves",
            "more prediction research: the information side has "
            "survived every test since P822 and is not the binding "
            "constraint",
        ],
    }
