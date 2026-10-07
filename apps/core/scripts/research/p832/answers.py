"""P832 — EXECUTION REALITY DISCOVERY. Is the bottleneck prediction or
execution?

THE SHORT ANSWER
----------------
Execution was over-charged. Correcting it moves the edge from
P831's -0.00884 R to +0.00442 R -- across zero -- and the remaining
constraint is statistical, which is where P830 already placed it.

So the answer to the brief's question is: the bottleneck is
PREDICTION, or more precisely statistical power. But only just. The
execution band is 77% as wide as the statistical band, so calling
execution a non-issue would be as wrong as P831 calling it decisive.

WHAT P831 GOT WRONG, AND IT IS A DOUBLE COUNT
---------------------------------------------
P823 established that a round trip crosses the effective spread ONCE:
half on the way in, half on the way out. P831 charged that full
spread, and then charged 0.8652 bp of measured entry slippage on top
of it.

A resting stop order's fill IS the level plus half the spread. The
mean adverse fill distance for such an order, measured here on 2,007
trades, is 0.2938 bp -- and the mean measured half-spread across the
same instruments is 0.2938 bp. The same number, necessarily, because
that is the quantity the convention computes.

So P831's 0.8652 bp decomposes:

    0.2938 bp   the entry half-spread. ALREADY inside the spread
                term. Charging it again is a double count.
    0.5940 bp   the excess a CHASING order pays over a resting one.
                Real, and an implementation choice rather than a
                market cost.

That is the programme's recurring failure mode in its eighth
sighting -- a quantity on both sides of a comparison -- and this time
it was in the cost model rather than the signal.

WHAT WAS CHECKED AND DID NOT HOLD
---------------------------------
Before finding the double count, a different suspicion was tested and
refuted. P831 measured the fill gap as the distance to the close of
the triggering second, and for a long breakout that distance is
positive partly because price KEPT GOING -- which is the continuation
the strategy exists to capture. The worry was that P831 had deducted
the signal.

It had not. Re-running every trade with the bracket anchored to the
actual fill -- so a worse fill shifts the stop and target into the
price path instead of being subtracted -- costs 0.00850 R against
P831's 0.01017 R deduction. The arithmetic of the deduction was
sound. The error was in what it was being added to.

THE METHOD, AND WHY IT IS DIFFERENT
-----------------------------------
Nothing in this milestone deducts a slippage figure. An order is
placed, it fills (or does not) at a price set by an explicit
convention and the actual one-second tape, the stop and target are
anchored TO THAT FILL, and the trade is run forward on the same path.
A worse fill is punished the way reality punishes it. A fill that is
worse because price ran away cannot be charged twice, because the
run-away is in the path the trade is then exposed to.

THE SAMPLE, AND WHAT IT CANNOT SAY
----------------------------------
2,007 trades, 245 sessions, 16 instruments -- every trade the
one-second archive can reach. Its gross alpha is +0.04151 R against
the full panel's +0.02298, because the archive is recent and P831
established the recent era is the strongest. So the LEVELS here are
not transferable and nothing below treats them as if they were. What
transfers is the relative cost of each execution choice in basis
points, which the burden identity converts at each trade's own stop
width.
"""

from __future__ import annotations

# ---------------------------------------------------------- Phase 1
DECOMPOSITION = {
    "p831_charged_bp": 0.8652,
    "reproduced_here_bp": 0.8878,
    "components": {
        "entry_half_spread_bp": 0.2938,
        "chasing_excess_bp": 0.5940,
        "pessimistic_excess_bp": 1.4338,
    },
    "the_double_count": (
        "the entry half-spread is already inside the round-trip "
        "spread charge P823 established. P831 charged it twice and "
        "added the chasing excess as though it were unavoidable"),
    "what_the_deduction_was_worth": {
        "p831_deduction_r": 0.01017,
        "bracket_anchored_cost_r": 0.00850,
        "reading": "the deduction's arithmetic was right; what it was "
                   "added to was not",
    },
}

# ---------------------------------------------------------- Phase 2
TIMING = {
    "question": "does waiting improve economics?",
    "answer": "no, and it is not close",
    "paired_against_resting_stop_r": {
        "next_second_open": -0.00391, "delay_1s": -0.00619,
        "delay_5s": -0.00756, "delay_15s": -0.00930,
        "delay_30s": -0.00302,
    },
    "reading": "every delay is worse than filling at the level, the "
               "cost is roughly flat after the first second, and the "
               "30-second figure recovering to -0.00302 is noise "
               "rather than a floor -- the sequence is not monotone "
               "and 245 sessions cannot resolve 0.003 R",
}

# ---------------------------------------------------------- Phase 3
ORDER_TYPE = {
    "question": "which execution style captures the most signal?",
    "answer": "the plain resting stop order. Nothing beat it per "
              "attempt",
    "per_attempt_r": {
        "resting_stop": 0.03802, "marketable_limit_0.5bp": 0.03725,
        "marketable_limit_0.25bp": 0.03586,
        "marketable_limit_2.0bp": 0.03358, "chasing": 0.03301,
        "marketable_limit_1.0bp": 0.03215, "passive_limit": 0.02474,
        "stop_limit_0.5bp": 0.02466, "pessimistic_bound": 0.02143,
    },
    "why_two_metrics_were_needed": (
        "an order type can change the PRICE you get and WHICH trades "
        "you get. A paired test holds selection fixed and measures "
        "price; a per-attempt mean, scoring a missed trade as zero "
        "because no position was held, measures the two together. "
        "Reporting only the per-fill mean makes a fussy limit order "
        "look profitable: stop_limit_0.5bp has the best per-fill "
        "figure in the whole table at +0.04734 R and the fourth worst "
        "per attempt, because it fills 41% of the time"),
    "the_selection_trap": (
        "the stop-limit thresholds are non-monotone in their "
        "selection effect -- -0.00719, +0.00932, -0.02679, -0.03382 "
        "across 0.25, 0.5, 1.0 and 2.0 bp. A real effect would be "
        "ordered. These are noise, and the +0.00932 that makes "
        "stop_limit_0.5bp look good is the same noise"),
    "passive_limit": (
        "prices perfectly -- a fill gap of exactly zero -- and earns "
        "less than the resting stop, because the 2.1% of breakouts it "
        "never fills are worth about +0.74 R each. Insisting on a "
        "good price misses precisely the trades that do not come back"),
}

# ---------------------------------------------------------- Phases 4-5
GEOMETRY = {
    "question": "which breakouts create the slippage?",
    "fill_gap_bp_by_or_quintile": (0.228, 0.631, 0.910, 0.960, 1.708),
    "fill_gap_R_by_or_quintile": (0.00440, 0.00912, 0.01012, 0.00804,
                                  0.00772),
    "widest_over_narrowest": {"in_basis_points": 7.50, "in_R": 1.75},
    "rank_correlations_with_gap_bp": {
        "or_bp": 0.156, "velocity_60s_bp": 0.139,
        "velocity_10s_bp": 0.117, "accel_bp_s": 0.077,
        "secs_to_trigger": 0.105, "trigger_vol_rel": -0.008,
    },
    "net_R_by_or_quintile": (0.04425, 0.05286, -0.05050, 0.01611,
                             0.04491),
    "reading": "wide ranges and fast approaches produce the worst "
               "fills in basis points, and the net R is unordered "
               "noise across every feature",
}

CONDITIONING = {
    "question": "can bad fills be forecast before entry?",
    "answer": "yes, better than profit can -- and it is worth less "
              "than nothing",
    "auc_bad_fill": {"or_bp": 0.6548, "velocity_60s_bp": 0.6248,
                     "velocity_10s_bp": 0.6212, "accel_bp_s": 0.5948,
                     "secs_to_trigger": 0.5498},
    "benchmark": "P829's best honest AUC on a PROFIT target was "
                 "0.5245. A fill is forecastable at 0.6548",
    "the_denominator_again": (
        "the gap is measured in basis points, and the quantity that "
        "converts basis points to R is the stop width -- which is "
        "1.5x the opening range, the very feature that forecasts the "
        "gap best. Across opening-range quintiles the gap varies "
        "7.50x in basis points and 1.75x in R. Most of the AUC is "
        "the opening range forecasting itself"),
    "economic_test": {
        "skip_widest_0pct": 0.03802, "skip_widest_10pct": 0.02840,
        "skip_widest_20pct": 0.02069, "skip_widest_30pct": 0.01331,
        "skip_widest_40pct": 0.01502, "skip_widest_50pct": 0.01604,
        "reading": "avoiding the forecast-bad fills loses money at "
                   "every threshold, monotonically over the first "
                   "three. This is P829's finding in a new domain: "
                   "the forecastable quantity is the rule's own "
                   "denominator and forecasting it is worth zero",
    },
}

# ---------------------------------------------------------- Phase 6
SHORTFALL = {
    "note": "on P832's recent subsample, whose level is not "
            "transferable. The percentages are",
    "gross_alpha_r": 0.04151,
    "ladder_r": {
        "idealised fill": 0.04151,
        "resting stop (entry half-spread)": 0.03802,
        "chasing (market on signal)": 0.03301,
        "pessimistic fill bound": 0.02143,
        "resting stop + stop-exit slippage": 0.03502,
        "chasing + stop-exit slippage": 0.03002,
    },
    "pct_of_gross_lost": {"resting_stop": 15.6, "chasing": 27.7},
    "avoidable_share": (
        "the 12.1 percentage points between them is an implementation "
        "choice, not a market cost"),
    "stop_exit_excursion_bp": {
        "mean": 2.1661, "median": 0.8134, "p95": 8.186,
        "coverage": "132 of 2,007 trades stopped out inside the "
                    "one-second window, 6.6%, and they are the fast "
                    "ones -- the same selection P831 had to correct "
                    "for, so this is an upper bound",
    },
}

# ---------------------------------------------------------- Phase 7
COUNTERFACTUAL = {
    "setup": "take only the trades that reach target at the idealised "
             "fill. Perfect foresight, unattainable, computed to "
             "bound what execution costs when prediction is free",
    "winners": 640, "of": 2007, "share": 0.319,
    "still_wins": {"idealised": 1.000, "resting_stop": 0.992,
                   "chasing": 0.975, "pessimistic": 0.966},
    "per_trade_r": {"idealised": 0.93096, "resting_stop": 0.91995,
                    "chasing": 0.89676, "pessimistic": 0.87815},
    "reading": "with prediction perfect, chasing costs 0.03421 R per "
               "trade and flips 2.5% of certain winners into losers. "
               "That is the CEILING on what execution can destroy, "
               "and it is 3.7% of a perfect-foresight edge. Execution "
               "is not capable of destroying a large edge; it is only "
               "capable of destroying a marginal one",
}

# ------------------------------------------------- Phases 8-9, transferred
PANEL = {
    "basis": "P831's full deployable panel -- 36,862 trades, 2,654 "
             "sessions -- with measured spreads and the CME "
             "commission, re-costed under each execution model",
    "models_r": {
        "P831 as published": {"extra_bp": 0.8652, "net": -0.00884,
                              "t": -1.23, "p": 0.2194},
        "resting stop order": {"extra_bp": 0.0, "net": 0.00442,
                               "t": 0.61, "p": 0.5388},
        "chasing on signal": {"extra_bp": 0.5940, "net": -0.00469,
                              "t": -0.65, "p": 0.5153},
        "pessimistic bound": {"extra_bp": 1.4338, "net": -0.01756,
                              "t": -2.44, "p": 0.0148},
        "resting stop, no stop slippage": {"extra_bp": 0.0,
                                           "net": 0.01422, "t": 1.98,
                                           "p": 0.0482},
    },
    "challenge_best_lift": {
        "P831 as published": -0.040, "resting stop order": 0.066,
        "chasing on signal": -0.019, "pessimistic bound": -0.071,
        "resting stop, no stop slippage": 0.202,
    },
}

BANDS = {
    "execution_band_r": 0.02199,
    "execution_band_note": "resting stop +0.00442 to pessimistic "
                           "-0.01756",
    "statistical_band_r": 0.02822,
    "statistical_band_note": "1.96 x the session-clustered standard "
                             "error of 0.00720, at the resting-stop "
                             "model",
    "ratio": 0.779,
    "reading": "the statistical band is wider, so prediction is the "
               "larger bottleneck -- but execution is 77% as wide, "
               "which is far from negligible. P831 treated execution "
               "as decisive and that was wrong; treating it as "
               "settled would be wrong too",
}

VERDICT = {
    "decision": "C",
    "statement": (
        "Signal is too small for realistic execution. It is NOT true "
        "that execution destroys it -- correcting P831's double count "
        "and using a resting stop order moves the edge from -0.00884 "
        "to +0.00442 R, across zero. But +0.00442 R at t +0.61 is "
        "indistinguishable from nothing, and the pessimistic fill "
        "bound returns it to -0.01756 R at t -2.44."),
    "the_bottleneck": "prediction, narrowly",
    "why": (
        "the full execution band is 0.02199 R and the statistical "
        "band at the best execution model is 0.02822 R. Execution "
        "cannot be the binding constraint when its entire range "
        "cannot lift the edge to significance -- the resting-stop "
        "model, which is the best available, reaches t +0.61"),
    "what_execution_is_worth": (
        "+0.01326 R, the distance from P831's published figure to the "
        "resting-stop model. That is larger than the edge itself, "
        "which is why P831 reached the opposite verdict, and it is "
        "still not enough to make the strategy deployable"),
    "the_one_thing_that_would_change_it": (
        "stop-exit slippage. Setting it to zero gives +0.01422 R at "
        "t +1.98, p 0.048 -- the only configuration in this "
        "milestone that clears a two-sided 5% test. It rests on 132 "
        "visible stop exits out of 513, all of them early and fast, "
        "so the figure charged is an upper bound and the true one is "
        "unknown. P831 named the same experiment: fetch 11:00-16:00 "
        "at one second"),
}
