"""P827 — what thirty-four reference instruments were worth.

THE SHORT VERSION
-----------------
The brief asked what information source contains more predictive
power than the opening range. Thirty-six candidate sources were
inventoried, thirteen were reachable in data, thirty-four reference
instruments were loaded, three hundred and seventeen strictly causal
cross-market features were built, and all of them were measured
against four targets on a held-out period with session-clustered
inference and two kinds of placebo.

The answer is that the opening range wins, and nothing else is close.
Not treasuries, not credit, not the dollar, not the European session,
not sector rotation. On the target that pays -- the trade's net R --
the entire family produces ZERO features clearing a Bonferroni bar,
on every one of the thirteen sources.

WHAT LOOKED LIKE A DISCOVERY AND WAS NOT
----------------------------------------
The first scan found execution cost spectacularly predictable: one
hundred and fourteen of three hundred and seventy-five features
clearing Bonferroni, the best at |t| = 24.13, where a pure-noise
family reaches 4.54. It would have been the headline.

It was the denominator. Cost in R is

    spread in price  /  stop width

and the stop width IS the opening range, which the trader is looking
at when the decision is taken. The rank correlation between cost in R
and the stop width is -1.0000 -- not approximately, exactly, on all
sixteen instruments -- and the spread in basis points turns out to be
a per-instrument CONSTANT in this panel, so cost carries no
independent variation at all. Project the observable stop width out
and the one hundred and fourteen hits become four, at a maximum |t|
of 4.54, which is precisely the placebo ceiling.

The same divisor runs through the magnitude target, and the same
correction applies, though there it leaves something behind.

This is the programme's recurring failure -- a quantity standing on
both sides of a comparison -- found for the tenth time since P819,
and the first time in the TARGETS rather than the features.

WHAT IS ACTUALLY THERE
----------------------
One real thing, and it is not new. Cross-market morning range
forecasts how big today's move will be in basis points: thirty-six
features clear Bonferroni at up to |t| = 6.03. But the instrument's
own opening range forecasts the same quantity at |t| = 7.71, and
once it is projected out, thirty-seven surviving cross-market
features become TWO, at |t| = 4.27 and 3.80, sitting on the noise
boundary. Run the projection the other way and the opening range
still reaches |t| = 4.22, so the ordering is not an artefact of
which went first.

Volatility co-moves across markets. That has been known for forty
years. It is true here and it is worth nothing here, because the
cheapest, closest and best measurement of it is already the first
thirty minutes of the instrument being traded.
"""

from __future__ import annotations

# --- Q1: the inventory --------------------------------------------
INVENTORY = {
    "sources_named_by_brief": 36,
    "MEASURABLE": 19, "PROXY": 7, "CONSTRUCTED": 4, "UNAVAILABLE": 6,
    "probed_and_absent": {
        "VIX": "VIX, ^VIX, VIXY, UVXY, VXX all 404 or 400",
        "DXY": "DXY, UUP, USDX all 404",
        "yield_curve": "TLT is the long end alone; no 2y or 10y",
        "market_internals": "TICK, TRIN, advance-decline not served",
        "dealer_positioning": "needs a venue feed",
        "gamma_exposure": "needs an option chain with open interest",
    },
    "note": ("a 404 rather than a 401 means the endpoint answered and "
             "the key authenticated, so these are clean negatives"),
}

# Two references the vendor nominally serves but effectively does not.
UNSERVED = {"JP225USD": 0.007, "HK33HKD": 0.071}

LAYER = {
    "references": 34, "sources": 13, "sessions": 2821,
    "features_built": 337, "features_measured": 317,
    "dense_features": 299,
    "span": "2016-01-04 to 2026-09-29",
    "causality": ("nothing reads a bar stamped at or after 10:00 "
                  "Eastern on the decision day; the window filters "
                  "are half-open on the right"),
}

PANEL = {"trades": 36862, "instruments": 16, "sessions": 2654,
         "split": "2023-07-12", "universe": "P826 deployable: no FX, "
                                            "no FOMC"}

# --- Q2, Q3, Q4, Q6: content, after every confound is removed ------
# Targets rank-demeaned within instrument (kills composition),
# measured in BOTH R and basis points (kills the divisor), inference
# clustered on the session (kills the replication).
CONTENT = {
    # target        max|t|  hits  bar
    "outcome_R":    (3.64,   0,  3.76),
    "outcome_bp":   (2.95,   0,  3.76),
    "direction_R":  (2.86,   0,  3.76),
    "direction_bp": (3.06,   0,  3.76),
    "magnitude_R":  (4.16,   2,  3.76),
    "magnitude_bp": (6.03,  36,  3.76),
    "opening_range_itself": (19.94, 80, 3.76),
}

# Every source, on the only target that pays. Thirteen sources, zero
# hits, and the spread between the best and worst source is smaller
# than the spread between two placebo draws.
BY_SOURCE_ON_OUTCOME = {
    "dollar": (73, 3.64), "equity_index": (24, 3.19),
    "treasuries": (8, 3.13), "sector_rotation": (24, 3.11),
    "size_breadth": (8, 3.07), "emerging": (8, 2.96),
    "metals": (24, 2.81), "foreign_session": (30, 2.77),
    "energy_ref": (30, 2.50), "leveraged_risk": (16, 2.10),
    "softs": (33, 2.00), "risk_on_risk_off": (21, 0.90),
}

# --- the cost deflation -------------------------------------------
COST = {
    "first_reading": {"max_t": 24.13, "hits": 114, "of": 375},
    "rank_corr_cost_R_vs_stop_width": -1.0000,
    "instruments_where_exactly_minus_one": 16,
    "variance_of_log_spread_bp_within_instrument": 0.0000,
    "variance_of_log_stop_bp_within_instrument": 0.2680,
    "share_of_log_cost_variance_from_the_divisor": 1.000,
    "panel_spread_construction": (
        "2.0 x per-instrument bp, measured by P820 for six "
        "instruments and set to their median 0.3312 bp for the other "
        "twenty-two, so 22 of 28 carry the same assumed 0.6624 bp; "
        "the 2.0 is P823's double count, corrected here to 1.0"),
    "after_projecting_out_the_observable_stop_width":
        {"max_t": 4.54, "hits": 4, "placebo_ceiling": 4.54},
    "verdict": ("cost in R is the opening range upside down and "
                "carries no independent information; any milestone "
                "treating it as measured market data was reading a "
                "constant divided by a geometry term"),
}

# --- the placebos, and why there are two of them -------------------
# Shuffling each feature independently destroys the family's internal
# correlation and so inflates the largest statistic a null family can
# reach. That is the conservative choice when claiming something IS
# there, and the WRONG one when claiming nothing is: an inflated
# ceiling hides a real effect. The correct control for this milestone
# permutes the session labels once and applies that one permutation to
# every feature, keeping three hundred mostly-redundant "how big was
# this morning" features as correlated as they really are.
#
# The gap is not cosmetic. On net outcome the independent null's 95th
# percentile is 3.95 and the correlation-preserving one's is 3.72,
# which is the difference between a comfortable negative and a
# marginal one.
PLACEBO = {
    # target        real   corr-null 95th   p        indep-null 95th
    "net_outcome":  (3.64,      3.72,       0.0675,      3.95),
    "direction":    (2.86,      3.66,       0.5650,      4.03),
    "magnitude_bp": (6.04,      3.68,       0.0000,      3.73),
    "reps": 400,
    "note": ("net outcome is centred within instrument over the whole "
             "panel. Centring over the test period alone instead -- "
             "which lets the test set choose its own zero -- moves the "
             "statistic to 3.86 and the p to 0.0275, across the 0.05 "
             "line. A result that turns on which centring window was "
             "used is not a result, and both are reported rather than "
             "the flattering one"),
}

# --- Q5: can the weak features combine? ---------------------------
COMBINATION = {
    "baseline_held_out": (0.01236, 0.97),
    "best": {"k": 1, "keep": 0.25, "mean_R": 0.05428, "t": 2.14},
    "placebo_reps": 40,
    "placebo_median_t": 1.77, "placebo_p95_t": 2.65,
    "placebo_max_t": 2.72,
    "pipeline_p": 0.225,
    "note": ("the winning K was 1 -- a single feature at the most "
             "aggressive keep-share, after twenty-four grid points of "
             "search. That is what a search finding noise looks like, "
             "and the pipeline placebo agrees"),
}

# --- Q10: the incumbent against the challengers --------------------
INCREMENTAL = {
    "target": "the day's absolute move, in basis points of price",
    "own_opening_range_t": 7.71,
    "best_cross_market_t": 6.07,
    "best_cross_market": "GLD_rng_ow",
    "cross_market_hits_raw": 37,
    "cross_market_hits_after_own_OR_projected_out": 2,
    "survivors": {"USDCHF_rng_prev": 4.27, "AUDUSD_rng_prev": 3.80},
    "reverse_check_own_OR_after_GLD_projected_out": 4.22,
    "net_outcome": {"own_OR_t": 3.91, "cross_raw_t": 3.86,
                    "cross_raw_hits": 1,
                    "cross_after_own_OR_t": 3.17,
                    "cross_after_own_OR_hits": 0},
}

# --- Q7, Q8, Q9: robustness ---------------------------------------
# Selection on eight instruments in the early period, applied to the
# OTHER eight in the late period.
ROBUST = {
    "net": {"sign_agreement": "8/10", "best_apply_t": 2.69,
            "persistence": "8/10",
            "caveat": ("four of the ten are the same reference "
                       "instrument and five are the same quantity -- "
                       "morning range -- so ten is not ten")},
    "direction": {"sign_agreement": "5/10", "best_apply_t": 1.40,
                  "persistence": "6/10",
                  "caveat": "a coin flip gives 5/10"},
    "magnitude": {"sign_agreement": "9/10", "best_apply_t": 3.10,
                  "persistence": "6/10"},
}

# --- Q11: the payout, and the control nobody had run yet ----------
# P825 established that a driftless series clears a symmetric prop
# challenge twenty-five to forty per cent of the time, so a payout
# probability must be read against a zero-edge null. P827 adds the
# other half, and it is the larger one: a session FILTER that keeps a
# quarter of days inflates the measured payout to eighty per cent
# whether or not it knows anything, because fewer trading days means
# fewer chances to breach a drawdown limit before reaching a target.
#
# A zero-edge null controls for the series. Only a pipeline placebo
# controls for the selection.
PAYOUT = {
    "unfiltered": {"payout": 0.550, "null": 0.339, "ruin": 0.309},
    "best_filter": {"payout": 0.8964, "null": 0.3728, "ruin": 0.0696,
                    "t": 2.14, "k": 1, "keep": 0.25},
    "noise_filters": {"reps": 25, "median": 0.8024, "p95": 0.9544,
                      "max": 0.9612, "median_lift": 0.4480,
                      "p95_lift": 0.6264, "max_lift": 0.6300},
    "p_payout": 0.280, "p_lift": 0.360,
    "verdict": ("a filter that knows nothing beats the real one more "
                "than a quarter of the time; the first noise draw "
                "alone reached 91.64% at +55.16% lift"),
}

# --- Q12: the grand ranking ---------------------------------------
# Flat, because the quantity being ranked is noise. The incumbent is
# first on a single feature; the challengers have 299 between them.
RANKING = (
    ("the instrument's own opening range", 1, 3.91, 0),
    ("dollar", 73, 3.64, 0),
    ("equity_index", 24, 3.19, 0),
    ("treasuries", 8, 3.13, 0),
    ("sector_rotation", 24, 3.11, 0),
    ("size_breadth", 8, 3.07, 0),
    ("emerging", 8, 2.96, 0),
    ("metals", 24, 2.81, 0),
    ("foreign_session", 30, 2.77, 0),
    ("energy_ref", 30, 2.50, 0),
    ("leveraged_risk", 16, 2.10, 0),
    ("softs", 33, 2.00, 0),
    ("risk_on_risk_off", 21, 0.90, 0),
)

# --- Q13: what would refute this ----------------------------------
# None of the four is reachable with the data in hand, and that is
# the useful part: the milestone's own limits are its next brief.
REFUTATION = {
    "a real time-varying spread": (
        "the panel's spread is a per-instrument constant, so cost "
        "could not be studied here even in principle. The one-second "
        "tape supports six instruments; a session-by-session spread "
        "on those six would make the cost question answerable for "
        "the first time"),
    "VIX, the yield curve, market internals": (
        "absent from this vendor, and the three a practitioner would "
        "reach for first -- the largest untested hypothesis here"),
    "an option book": (
        "gamma and dealer positioning are the only candidates with a "
        "mechanism that would act ON the opening range rather than "
        "alongside it"),
    "intraday rather than daily resolution": (
        "every reference is collapsed to one number per session, so a "
        "feature that mattered only in the last five minutes before "
        "10:00 would be averaged away"),
}

ANSWER = (
    "The single most valuable source of predictive information "
    "available to Aurum is the instrument's own opening range. It is "
    "also the only one. Thirty-four reference instruments across "
    "thirteen economically distinct sources add nothing to direction, "
    "nothing to net outcome, and two features out of two hundred and "
    "ninety-nine to the size of the day's move once the opening range "
    "is accounted for -- which is where a pure-noise family of the "
    "same size already sits."
)
