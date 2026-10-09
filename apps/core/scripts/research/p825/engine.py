"""P825 — the Edge Concentration Engine, and what it found instead.

THE QUESTION
------------
If Aurum trades only its strongest opportunities, does the existing
edge become sufficient to produce reliable payouts?

THE ANSWER IS NO, AND THE REASON IS THAT THE CONCENTRATION IS NOT
REAL IN THE SENSE THE QUESTION ASSUMES.

WHY THE OBVIOUS ANSWER IS A TAUTOLOGY
-------------------------------------
Ranked by what they actually returned, the top 10% of trades average
+0.991 R and the bottom 10% average -1.029 R: a spread of 2.02 R, and
the single most impressive-looking number in this programme. It is
also worthless. The ranking is only knowable afterwards, and any
heavy-tailed record produces it.

The control settles it. Running the same geometry with the direction
chosen at RANDOM -- P822's forced-both-sides population -- produces a
concentration curve within about one percentage point of the
strategy's at every level:

    share of trades reaching    strategy    random side
    50% of the curve's peak        17.8%          17.0%
    75%                            26.8%          25.6%
    90%                            34.0%          32.8%
    100%                           49.6%          48.7%

and the strategy's Gini over gains is 0.2589 against the null's
0.2761 -- very slightly LESS concentrated than no information at all.
Concentration is a property of the return distribution. It is not a
property of this strategy, and it is not something to exploit.

WHAT A USABLE RANKING ACTUALLY GIVES
------------------------------------
Ranked by a forecast that existed before the trade, the top 10%
average +0.0263 R and the bottom 10% -0.0657 R: a spread of 0.092 R,
twenty-two times smaller than the ex-post spread and the only part of
it that can be traded. Note the asymmetry -- the model identifies bad
trades (t -5.94) far better than good ones (t +2.42).

AND IT DOES NOT SURVIVE
-----------------------
On the double holdout, keeping the top 10% gives +0.03102 R at
t +1.85, the best of seven bands tried. Three tests kill it:

  placebo       shuffling the ranking WITHIN instrument produces a
                95th percentile of +0.03770 against the real +0.03102.
                p = 0.1247.
  multiplicity  raw p 0.0320, Bonferroni over the seven bands 0.2237.
  stability     leave-one-year-out moves it between +0.01682 and
                +0.04149.

Selecting any small slice of a heavy-tailed distribution produces a
high mean by chance. That is what the placebo measures, and the real
selection does not beat it.

THE STATES CARRY NOTHING
------------------------
Fifteen state definitions, each with its best level chosen on an
early period and reported on a later one: six are still positive out
of sample and NONE reaches t = 2. The mean shrinkage is negative, and
`on_alignment`, chosen as the best level in sample, came back at
t -2.97 -- a textbook winner's-curse reversal.

THE PAYOUT NULL NOBODY COMPUTED
-------------------------------
Every payout figure from P816 onward was quoted without a null. A
funded-account challenge is close to symmetric -- 10% profit against
10% maximum drawdown -- and a driftless series with the same variance
clears it often. Measured directly by shifting the daily returns to
exactly zero mean: the null P(payout) is 25% to 40% depending on the
band.

So P822's 36.33%, and P824's 45.70%, were mostly BARRIER GEOMETRY.
Only the lift over the null means anything, and this module reports
both numbers everywhere.

WHAT DID SURVIVE, AND IT IS NOT CONCENTRATION
---------------------------------------------
Q4's decomposition found FX losing 0.02448 R per trade across 33,287
trades at t -5.51, against index, metal and energy together making
+400 R. Dropping FX is a single pre-specified hypothesis, not a swept
parameter, and on the double holdout it takes the UNFILTERED universe
from -0.00536 R (t -1.02) to +0.01341 R (t +1.92) -- without any
trade-level selection at all.

It is also far more stable than the concentration band: no single
instrument drop turns it negative, and every leave-one-year-out stays
positive. The edge is concentrated by ASSET CLASS, which is a
property of the universe, not by trade quality, which is what the
brief asked about.
"""

from __future__ import annotations

CONCENTRATION = {
    "ex_post_spread_top_bottom_decile": 2.01927,
    "ex_ante_spread_top_bottom_decile": 0.09199,
    "ratio": 2.01927 / 0.09199,
    "curve_peak_share": 0.496,
    "null_curve_peak_share": 0.487,
    "gini_gains": 0.2589,
    "null_gini_gains": 0.2761,
    "verdict": "distributional, not informational",
}

BAND = {
    "best": "keep top 10%",
    "holdout_mean": 0.03102, "holdout_t": 1.85, "n": 2227,
    "placebo_p": 0.1247, "placebo_null_p95": 0.03770,
    "bonferroni_p": 0.2237, "bands_tried": 7,
    "leave_one_year_range": (0.01682, 0.04149),
    "survives": False,
}

PAYOUT_NULL = {
    "keep all": {"observed": 0.3467, "null": 0.3997, "lift": -0.0530},
    "keep top 30%": {"observed": 0.3737, "null": 0.3187, "lift": 0.0550},
    "keep top 10%": {"observed": 0.5417, "null": 0.3833, "lift": 0.1583},
    "keep top 1%": {"observed": 0.5223, "null": 0.2513, "lift": 0.2710},
    "note": "the null is a driftless series with the same variance; "
            "every payout figure quoted in this programme before P825 "
            "was measured against nothing",
}

SOURCE = {
    "fx": {"n": 33287, "mean": -0.02448, "t": -5.51, "total": -815.0},
    "index": {"n": 15662, "mean": 0.01613, "t": 2.64, "total": 252.6},
    "metal": {"n": 15637, "mean": 0.00838, "t": 1.37, "total": 131.1},
    "energy": {"n": 6776, "mean": 0.00245, "t": 0.23, "total": 16.6},
}

DROP_FX = {
    "all_28_holdout": -0.00536, "all_28_t": -1.02, "all_28_n": 22279,
    "no_fx_holdout": 0.01341, "no_fx_t": 1.92, "no_fx_n": 12258,
    "instruments_dropped": 12,
    "leave_one_instrument_range": (0.00976, 0.01588),
    "drops_turning_negative": 0, "instruments_tested": 16,
    "leave_one_year_range": (0.00867, 0.01695),
    "pre_specified": True,
}

STATES = {"tested": 15, "positive_out_of_sample": 6,
          "reaching_t2": 0,
          "worst_reversal": {"state": "on_alignment", "in_sample": -0.00292,
                             "out_of_sample": -0.02479, "t": -2.97}}


def answer() -> dict:
    """The question the brief ends on."""
    return {
        "question": "If Aurum only trades its strongest opportunities, "
                    "does the existing edge become sufficient to "
                    "produce reliable payouts?",
        "answer": "No. The concentration the question assumes is a "
                  "property of the return distribution rather than of "
                  "the strategy, and the trade-level selection that "
                  "would exploit it does not survive its own placebo.",
        "evidence": {
            "concentration matches a random-direction null":
                f"peak at {CONCENTRATION['curve_peak_share']:.1%} of "
                f"trades against "
                f"{CONCENTRATION['null_curve_peak_share']:.1%}",
            "the tradeable spread is 22x smaller than the ex-post one":
                f"{CONCENTRATION['ex_ante_spread_top_bottom_decile']:+.5f} "
                f"against "
                f"{CONCENTRATION['ex_post_spread_top_bottom_decile']:+.5f}",
            "the best band fails its placebo":
                f"p = {BAND['placebo_p']:.4f}",
            "and fails multiplicity":
                f"Bonferroni p = {BAND['bonferroni_p']:.4f}",
            "states carry nothing":
                f"{STATES['positive_out_of_sample']} of "
                f"{STATES['tested']} positive, "
                f"{STATES['reaching_t2']} reaching t = 2",
        },
        "what_did_work": {
            "finding": "dropping FX, a single pre-specified "
                       "asset-class cut, not trade-level selection",
            "holdout": f"{DROP_FX['all_28_holdout']:+.5f} R "
                       f"(t {DROP_FX['all_28_t']:+.2f}) -> "
                       f"{DROP_FX['no_fx_holdout']:+.5f} R "
                       f"(t {DROP_FX['no_fx_t']:+.2f})",
            "stability": f"{DROP_FX['drops_turning_negative']} of "
                         f"{DROP_FX['instruments_tested']} instrument "
                         f"drops turn it negative; every year-drop "
                         f"stays positive",
            "caveat": "t +1.92 still does not clear 2, and halving the "
                      "universe halves the trade count, which a "
                      "challenge expiry cares about",
        },
        "correction_to_the_programme":
            "P(payout) has been reported since P816 without a null. "
            "A driftless series with the same variance reaches 25-40%. "
            "Every payout figure in this programme should be read as a "
            "lift over that, and several of them are negative.",
    }
