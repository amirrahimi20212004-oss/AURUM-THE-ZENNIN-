"""P829 — survival is the most predictable thing here, and worth nothing.

THE SHORT VERSION
-----------------
The brief's premise is inverted, the brief's question has a clean
answer, and the answer closes the search.

  PREMISE. "Target winners are rare" and "most value comes from
  trades that simply survive" are both false on this panel. Target
  winners are 24.4% of trades and supply 72.6% of all gross
  winnings. Session survivors are 63.5% of trades, average -0.16175 R
  at t -14.74, and supply 61.5% of all gross losses. Surviving to the
  close is a LOSING outcome.

  WHY TIME EXITS STILL BEAT THE TARGET. They do, and not because they
  hold survivors longer. A sixty-minute exit gains +0.11997 R per
  trade by disposing of survivors and avoiding deaths, and loses
  -0.11636 R by cutting target winners short. The net, +0.00361 R, is
  the residual of two flows thirty times its own size.

  SURVIVAL IS PREDICTABLE. Held-out AUC 0.6858 from the opening range
  alone, against 0.5245 for profitability -- seven and a half times
  more predictable by |AUC - 0.5|. This is the strongest single
  predictive relationship the programme has ever measured.

  AND IT IS WORTH NOTHING. Every exit conditioned on it returns
  between -0.005 and +0.008 R at p between 0.350 and 1.000.

THE REASON, WHICH IS THE MILESTONE'S REAL CONTRIBUTION
------------------------------------------------------
The stop is 1.5x the opening range and the target is 1R, so R itself
is denominated in the opening range. A wide opening range puts BOTH
barriers out of reach: survival rises from 41.9% in the narrowest
quintile to 83.5% in the widest, and mean |R| falls from 0.814 to
0.485 across the same quintiles. Mean SIGNED R runs +0.024, +0.032,
+0.031, +0.023, -0.005 -- flat and non-monotone.

So predicting survival is predicting that the day's move will be
small relative to barriers the rule set from that same quantity. It
is a forecast about the rule's own denominator. It carries no sign,
and sign is the only thing that pays.

THE PRESCRIPTION, TESTED AND REFUTED
------------------------------------
If the obstacle were the scaled denominator, a stop at a fixed number
of basis points would decouple them. P828 swept eleven stop policies
and all eleven were scaled; a fixed distance was untested. It was
tested here and it does not help: 90 bp, the best of five widths on
the fit period, returns -0.00172 R against the scaled stop at
t -0.26, p = 0.890. Tighter fixed stops are catastrophic -- 20 bp
returns -0.28058 R at t -19.90.

The quintile spread does widen, 0.03995 R scaled to 0.06486 R fixed,
but the pattern is non-monotone and one cell in ten reaching t +2.04
is what a search of that size produces on nothing.
"""

from __future__ import annotations

PANEL = {"trades": 36852, "instruments": 16, "held_out": 11810,
         "split": "2023-07-12",
         "universe": "P826 deployable: no FX, no FOMC",
         "convention_note": (
             "Phases 1-6 resolve on bar CLOSES, because a reordered "
             "sequence of bar returns has no bars and therefore no "
             "intrabar extremes; crediting the real arm with touches "
             "the null cannot have would manufacture a finding out of "
             "the comparison. The one surviving candidate is then "
             "re-measured INTRABAR, which is the honest absolute "
             "number and the weaker one")}

# --- Phase 1: the premise, inverted --------------------------------
PREMISE = {
    "target_winner_share": 0.244,
    "target_winner_share_of_gross_winnings": 0.726,
    "survivor_share": 0.635,
    "survivor_mean_R": -0.16175, "survivor_t": -14.74,
    "survivor_share_of_gross_losses": 0.615,
    "survivor_share_of_gross_winnings": 0.274,
    "verdict": ("both halves of the brief's premise are false, and the "
                "second is backwards"),
}

CLASSES = {
    # class: (n, share, mean R, share of wins, share of losses)
    "immediate_death": (10, 0.001, -1.01178, 0.000, 0.003),
    "early_death": (281, 0.024, -1.01115, 0.000, 0.076),
    "mid_life": (1137, 0.096, -1.00924, 0.000, 0.306),
    "session_survivor": (7495, 0.635, -0.16382, 0.274, 0.615),
    "target_winner": (2887, 0.244, +0.99041, 0.726, 0.000),
}

# Why a sixty-minute exit works: a near-cancellation, not a discovery.
TIME_EXIT_DECOMPOSITION = {
    "target_winners_cut_short": (2021, -0.11636),
    "survivors_disposed_of": (7460, +0.08633),
    "deaths_avoided": (774, +0.03363),
    "net": +0.00361,
    "note": ("the net is the residual of two flows thirty times its "
             "size, which is a reason to distrust its stability "
             "before any statistic is computed"),
}

# --- Phase 2: the hazard, against a bar-shuffled null --------------
# The real process kills trades FASTER than a reordering of itself
# through the first hour, and at the same rate after three. That is
# genuine path structure -- adverse resolution clusters early -- and
# it lives entirely in the losses.
HAZARD_EXCESS = {5: -0.0002, 10: +0.0006, 15: +0.0011, 20: +0.0029,
                 30: +0.0039, 45: +0.0041, 60: +0.0044, 90: +0.0016,
                 120: +0.0010, 180: -0.0002, 240: -0.0007}
HAZARD_ANSWER = ("a trade becomes statistically hard to kill after "
                 "about three hours, when the real hazard converges "
                 "on the null's. Peak danger is 45 to 60 minutes in")

# --- Phase 3: conditional expectancy, and its sign -----------------
# The quantity the brief asks to rank. It FALLS with survival, and
# falls below its own null, because a trade still open has not
# reached its target -- it is selected for being slow.
CONDITIONAL_EV = {
    # minute: (real, bar-shuffled, real minus shuffled)
    5: (+0.00995, +0.00866, +0.00129),
    30: (+0.00315, +0.00894, -0.00579),
    60: (+0.00111, +0.00941, -0.00830),
    120: (+0.00176, +0.00499, -0.00324),
    240: (+0.00286, -0.00325, +0.00611),
}

# The survivor class alone, from the fill to the close. Monotone.
SURVIVOR_DRIFT = {5: -0.00524, 30: -0.01368, 60: -0.02325,
                  120: -0.06319, 240: -0.14830, "close": -0.17237}

# --- the hindsight ceiling -----------------------------------------
# What survival knowledge would be worth if it were free. It is not.
HINDSIGHT = {
    "incumbent": {"payout": 0.5224, "null": 0.3408, "lift": 0.1816,
                  "ruin": 0.3264, "mean_R": 0.01606},
    "without_mid_life_deaths": {"payout": 0.9988, "null": 0.3160,
                                "lift": 0.6828, "ruin": 0.0008,
                                "mean_R": 0.12529},
    "note": ("mid-life deaths are 9.6% of trades and 30.6% of losses. "
             "Removing them with hindsight gives a near-certain "
             "payout. That is the ceiling on survival knowledge and "
             "it is why the prediction question was worth asking"),
}

# --- Phase 5: survival versus prediction ---------------------------
AUC = {
    "survived_to_close": 0.6858, "died_any_stop": 0.5755,
    "reached_target": 0.5419, "net_positive": 0.5245,
    "best_feature_for_survival": "or_rel",
    "ratio_of_predictability": 7.6,
    "target_correlations_with_net_R": {
        "died": -0.5082, "survived": -0.3168, "reached_target": +0.7404},
    "verdict": ("survival is not a different question from outcome, it "
                "is the outcome coarsened -- and the coarse version is "
                "far more predictable, which is exactly why it pays "
                "nothing"),
}

# --- the mechanism -------------------------------------------------
MECHANISM = {
    # or_rel quintile: (survive, target, died, mean |R|, mean R, t)
    1: (0.419, 0.376, 0.205, 0.8140, +0.02416, +0.88),
    2: (0.531, 0.304, 0.165, 0.7344, +0.03208, +1.34),
    3: (0.654, 0.235, 0.111, 0.6423, +0.03087, +1.45),
    4: (0.733, 0.188, 0.079, 0.5791, +0.02327, +1.14),
    5: (0.835, 0.120, 0.045, 0.4847, -0.00454, -0.23),
    "statement": ("survival rises with the opening range because both "
                  "barriers are multiples of it; |R| falls for the "
                  "same reason; signed R is flat. Survival is a scale "
                  "forecast about the rule's own denominator"),
}

# --- Phase 6: every exit that used it ------------------------------
CONDITIONAL_EXITS = {
    # minute of the decision: (best feature, gain R, t, p)
    5: ("mae", -0.00455, +0.45, 0.983),
    10: ("mae", -0.00503, +0.00, 1.000),
    15: ("mae", -0.00435, -0.00, 1.000),
    30: ("slope", -0.00049, +0.27, 0.967),
    60: ("range", +0.00761, +0.97, 0.417),
    120: ("range", -0.00049, +0.03, 1.000),
    180: ("range", +0.00115, +0.22, 0.767),
    "note": "decided on bar k's close, executed at bar k+1's open",
}

CONDITIONAL_LEASH = {
    "best_conditional": (+0.01532, +1.53),
    "best_flat_leash": (+0.01728, +1.97, "60 minutes for everyone"),
    "conditioning_worth": -0.00196,
    "pipeline_placebo_p": 0.585,
    "verdict": ("a survival-conditional holding period is WORSE than "
                "the same leash applied to every trade"),
}

# --- the exit menu, intrabar, with a valid family-max null ---------
EXIT_MENU = {
    "fit_choice": "time_240m",
    "fit_choice_held_out": (+0.00499, +0.64, 0.652),
    "hindsight_best": ("time_60m", +0.01027, +1.06, 0.350),
    "null_median_t": +0.92, "null_p95_t": +2.42, "null_max_t": +3.56,
    "bonferroni_t_9_exits": 2.77,
    "payout": {"target_1R": (0.5720, 0.3420, 0.2300, 0.2903, 53),
               "time_240m": (0.5917, 0.3643, 0.2273, 0.3457, 42),
               "close": (0.5740, 0.3650, 0.2090, 0.3777, 40)},
    "payout_note": ("the fit-chosen exit raises the payout probability "
                    "and LOWERS the lift over its own null, while "
                    "raising ruin from 29.0% to 34.6%. It is faster, "
                    "not better"),
}

# A control that was run, found invalid, and is recorded rather than
# discarded -- the same class of error as P828's undersized family.
INVALID_PLACEBO = {
    "what": "permuting the day labels within each instrument",
    "result": "median null t +1.99, p = 0.997",
    "why_invalid": (
        "sixteen instruments on one day move together, so a day mean "
        "has far less variance than sixteen independent trades. "
        "Permuting day labels destroys that correlation at the same "
        "time as the effect, so the null's day means scatter more, "
        "their standard error shrinks and the null t's are inflated"),
    "replacement": (
        "permuting WHICH POLICY produced which outcome, within each "
        "day: every day keeps its own outcomes and its own clustering, "
        "and only the policy identity is destroyed"),
}

# --- the prescription the mechanism implied, and its refutation ----
DECOUPLING = {
    "idea": ("stop denominating the barriers in the thing you can "
             "predict: a stop at a fixed number of basis points "
             "instead of a multiple of the opening range"),
    "untested_before": ("P828 swept eleven stop policies and all "
                        "eleven were scaled -- OR multiples, ATR "
                        "multiples, realised-vol multiples, the "
                        "structural edge. None was a fixed distance"),
    # width: (fit R, test R, t, survive, target, stopped)
    "1.5x OR": (+0.01379, +0.01354, +1.06, 0.490, 0.270, 0.240),
    "20 bp": (-0.27043, -0.28058, -19.90, 0.013, 0.368, 0.620),
    "30 bp": (-0.11199, -0.10757, -7.31, 0.058, 0.429, 0.513),
    "45 bp": (-0.02397, -0.02150, -1.48, 0.179, 0.409, 0.413),
    "60 bp": (+0.00777, +0.00274, +0.20, 0.309, 0.355, 0.336),
    "90 bp": (+0.01794, +0.01182, +0.99, 0.545, 0.234, 0.221),
    "fit_choice": "90 bp",
    "paired_against_scaled": (-0.00172, -0.26, 0.890),
    "quintile_spread": {"scaled": 0.03995, "fixed": 0.06486},
    "verdict": ("decoupling does not unlock the survival forecast. The "
                "scaled denominator was the EXPLANATION, not the "
                "obstacle"),
}

ANSWERS = {
    "why_do_profitable_trades_survive": (
        "They do not. Profitable trades RESOLVE -- 24.4% reach the "
        "target and supply 72.6% of the winnings. The trades that "
        "survive are the ones whose barriers were set too far apart "
        "to reach, and they bleed -0.172 R from the fill to the close, "
        "monotonically, supplying 61.5% of all losses"),
    "can_survival_be_recognised_earlier_than_profitability": (
        "Yes, decisively and by a wide margin. Held-out AUC 0.6858 "
        "against 0.5245, from the opening range alone, before entry"),
    "how_much_economic_value_is_in_survival_intelligence": (
        "None that survives a control. The hindsight ceiling is "
        "enormous -- removing mid-life deaths gives a 99.88% payout -- "
        "and every rule that tries to approach it returns between "
        "-0.005 and +0.008 R at p between 0.350 and 1.000, because "
        "the thing being predicted is a scale and the thing that pays "
        "is a sign"),
}


# --- Phase 9: the verdict ------------------------------------------
VERDICT = {
    "primary": "E -- None, with D as the strongest signal and the "
               "weakest value",
    "A_prediction": (
        "REFUTED. Profitability has a best held-out AUC of 0.5245 over "
        "twelve pre-entry states. P827 and P828 reached the same place "
        "from information and from action"),
    "B_information": (
        "REFUTED by P827: 311 states, 1.02 millibits, best conditional "
        "gain p = 0.080. Nothing here changes it"),
    "C_actions": (
        "REFUTED by P828: 1,936 rules, the incumbent at the 100th "
        "percentile of coin-flip policies. P829 adds the exit menu "
        "measured again with a valid family-max null -- the fit choice "
        "at p = 0.652, the hindsight best at p = 0.350"),
    "D_survival": (
        "THE STRONGEST SIGNAL IN THE PROGRAMME AND WORTH ZERO. AUC "
        "0.6858 before entry, against 0.5245 for profit. Every rule "
        "built on it returns between -0.005 and +0.008 R at p between "
        "0.350 and 1.000. The reason is structural and now measured: "
        "survival is a forecast of the rule's own denominator, so it "
        "carries scale and not sign"),
    "E_none": (
        "SUPPORTED at the margin. The incumbent's held-out edge is "
        "+0.01354 R at t +1.06 on 11,810 trades, and three "
        "consecutive milestones have failed to improve it from "
        "information, from action and from survival"),
}

# --- the ranked research directions --------------------------------
# Expected value is in the currency each direction actually moves.
# P(real) is a judgement, stated as one, and anchored on what has
# already been measured rather than on hope.
DIRECTIONS = (
    {"rank": 1,
     "direction": "Stop searching this strategy for edge; price the "
                  "evaluation fee and solve the capital frontier",
     "expected_value": "+23.2 points of payout probability is already "
                       "in hand from risk fraction alone (P828); the "
                       "fee decides which end of the frontier to take",
     "p_real": 0.95,
     "why": ("the risk-fraction and concurrency levers are arithmetic "
             "on a barrier problem, not market claims, so they do not "
             "need a null to be believed -- only a fee to be priced. "
             "No milestone has ever measured the fee"),
     "cost": "a procurement exercise, not research"},
    {"rank": 2,
     "direction": "Reduce friction toward P824's measured floor",
     "expected_value": "up to +0.0053 R per trade, the gap between "
                       "the modelled cost and the one-half-spread "
                       "floor",
     "p_real": 0.80,
     "why": ("P824 measured the floor and found 59% of the gap "
             "closable. Friction reduction is engineering with a "
             "measured target, and it compounds with everything else"),
     "cost": "broker and venue work"},
    {"rank": 3,
     "direction": "Raise statistical power: more instruments, longer "
                  "history, or a finer tape",
     "expected_value": "no new edge, but it would settle whether "
                       "+0.0135 R at t +1.06 is real",
     "p_real": 0.70,
     "why": ("the incumbent's own significance is unestablished. That "
             "is the single most consequential open question and it "
             "is answerable with data rather than cleverness"),
     "cost": "a fetch and a rerun"},
    {"rank": 4,
     "direction": "A different strategy family entirely",
     "expected_value": "unknown by construction",
     "p_real": 0.30,
     "why": ("four milestones have now mapped this rule's information, "
             "action, portfolio and survival structure and found the "
             "incumbent at or near the top of every one. That is "
             "evidence about THIS rule and says nothing about others"),
     "cost": "a new programme"},
    {"rank": 5,
     "direction": "More survival modelling",
     "expected_value": "zero",
     "p_real": 0.05,
     "why": ("not merely unmeasured but understood. Survival is "
             "predictable BECAUSE it is a forecast of the barrier "
             "denominator, and the fixed-stop experiment showed that "
             "decoupling the denominator does not help. The ceiling "
             "exists, the route to it does not"),
     "cost": "none worth paying"},
    {"rank": 6,
     "direction": "More information or action search",
     "expected_value": "zero",
     "p_real": 0.03,
     "why": ("P827 measured 311 states at 1.02 millibits; P828 "
             "measured 1,936 rules and found two look-aheads where it "
             "hoped for an edge. Both searches are closed by "
             "measurement, not by fatigue"),
     "cost": "none worth paying"},
)
