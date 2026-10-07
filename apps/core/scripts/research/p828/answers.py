"""P828 — is the bottleneck information, or is it action?

THE SHORT VERSION
-----------------
Neither, at the margin. The brief's hypothesis -- that the same
information acted on differently would produce materially better
outcomes -- is testable and was tested on 1,936 trading rules across
71,363 sessions. The incumbent is already at or very near the best
of them, every apparent improvement is either inside its own noise
band or a look-ahead, and the one lever that moves anything
materially moves it in a direction that has nothing to do with
prediction or action quality: how much is risked per trade.

THE TWO RESULTS THAT SETTLE IT
------------------------------
1. ORACLE REGRET IS NOISE. Choosing, per session, with hindsight, the
   best of 1,936 actions earns +3.55114 R against the incumbent's
   +0.01361 R -- a regret of +3.55 R per session that looks like an
   enormous unexploited opportunity. The identical calculation on
   shuffled outcomes earns +3.55903 R. The hindsight ceiling is
   100.2% reproducible on data with no edge in it at all. Per-trade
   regret, the quantity the brief's Phase 5 asks to rank, measures
   the width of the action space and nothing else.

2. THE BEST ACTION IN THE GRID WAS A LOOK-AHEAD. The fit-period best
   of all 1,392 well-populated policies was micro + struct + close,
   and it held up out of sample at +0.10777 R -- eight times the
   incumbent, at the 99.6th percentile of held-out means. The `micro`
   entry takes the break only when the break BAR CLOSES in the outer
   third of its range, while filling at the range edge, intrabar.
   The close is five minutes in the future at the moment of the fill.

   Timed honestly -- read the close, enter at the next bar's open --
   the effect vanishes to the last decimal:

       selection, edge fills (look-ahead)   +0.09948 R   t +6.53
       cost of waiting one bar              -0.08579 R   t -17.05
       honest, next-open fills              +0.01397 R   t +0.91
       the incumbent                        +0.01361 R   t +1.06

   The signal is real: a bar closing hard in the break direction does
   predict continuation, at t +6.53. And the price you must pay to
   act on it is -0.08579 R, which is 100% of what it is worth. That
   is not a backtesting artefact once corrected; it is a measurement
   of an efficient market, taken directly.

WHAT DOES GENERALISE
--------------------
Action choice generalises in a way information does not. The rank
correlation between the fit-period and held-out means of all 1,392
policies is +0.9734. P827's intermarket features had essentially
zero fit-to-test transfer. So the brief's framing is half right:
actions ARE more learnable than predictions. The catch is what is
learnable about them -- that trailing stops lose 0.44 to 0.92 R,
that waiting for confirmation costs 0.09 R, that a half-width stop
loses 0.11 R. The grid is learnable because most of it is bad, and
the incumbent already sits at the top of it.
"""

from __future__ import annotations

# --- the incumbent, reconstructed and reconciled -------------------
INCUMBENT = {
    "rule": ("30-minute opening range, stop order at the edge, stop at "
             "1.5x the range width, target at 1R, exit at the close"),
    "universe": "P826's 16 non-FX instruments, no FOMC days",
    "reconciliation": 0.99724,
    "reconciliation_note": (
        "16,278 of 16,323 trades reproduced exactly. Of the 45 that "
        "do not, 32 are sessions where ONE bar touches both range "
        "edges and a five-minute bar carries no evidence about which "
        "came first -- the panel resolves those by the bar's own "
        "close direction, which this engine adopts, leaving a "
        "residual of one session in five hundred. The other 13 are a "
        "DELIBERATE divergence: this engine refuses to credit the "
        "entry bar's favourable excursion to a trade filled intrabar, "
        "and the panel credits it. The engine is the stricter of the "
        "two and the difference costs the incumbent 0.00018 R"),
    "held_out": {"mean_R": 0.01343, "t": 1.05, "trades": 11814,
                 "days": 797},
}

ACTION_SPACE = {"entry": 11, "stop": 11, "exit": 16, "size": 9,
                "filter": 8, "simulated_on_tape": 1936,
                "full_space": 139392, "sessions": 71363}

# --- Phase 5: two regrets, and only one of them is real ------------
REGRET = {
    "oracle_best_per_session": 3.57014,
    "oracle_worst_per_session": -2.03512,
    "incumbent": 0.01343,
    "oracle_regret": 3.55670,
    "oracle_regret_on_shuffled_outcomes": 3.56456,
    "share_of_the_ceiling_that_is_noise": 1.002,
    "verdict": ("per-trade hindsight regret is 100.2% reproducible on "
                "outcomes that have been shuffled. It measures the "
                "width of the action space, not an opportunity"),
}

# --- Phase 1: the committed value of each axis, held out -----------
# One policy per axis, chosen on the fit period, applied unchanged,
# paired against the incumbent on the same sessions, clustered by day.
AXES = {
    "stop":  {"chose": "or_1.0", "delta_R": 0.00815, "t": 1.06,
              "random_pick": -0.02416},
    "exit":  {"chose": "time_240m", "delta_R": 0.00500, "t": 0.64,
              "random_pick": -0.13734},
    "entry": {"chose": "immediate", "delta_R": 0.00000, "t": 0.00,
              "random_pick": -0.04406,
              "note": "the fit period picks the incumbent; every "
                      "alternative is worse"},
}
BONFERRONI_T = 3.18      # 34 one-axis policies

# The clearest negatives in the grid, which are findings in their own
# right because they are large, stable and out of sample.
STRONG_NEGATIVES = {
    "trail_2R": (-0.98890, -40.64), "trail_1.5R": (-0.74047, -37.02),
    "trail_1R": (-0.49930, -31.65), "multiclose": (-0.15063, -23.65),
    "vol_1.0": (-0.12949, -8.73), "or_0.5": (-0.12064, -8.39),
    "acceptance": (-0.09349, -19.25), "micro_next": (-0.08663, -16.81),
    "volume_next": (-0.06330, -3.84), "fade": (-0.04480, -1.75),
}

# --- the two artefacts this milestone found in its own grid --------
# Both were the best policy in the grid when found, and both are
# gone. They are recorded because a milestone that publishes only
# its survivors cannot be checked, and because each is a general
# hazard rather than a local slip.
ARTEFACTS = {
    "look_ahead_on_the_break_bar": {
        "policy": "micro + struct + close",
        "apparent_held_out_R": 0.10777,
        "percentile_of_grid": 0.997,
        "what_was_wrong": (
            "the filter reads the break BAR'S CLOSE and the entry "
            "fills at the range edge, intrabar -- five minutes "
            "before that close exists"),
        "selection_value": 0.09948, "selection_t": 6.53,
        "cost_of_waiting_one_bar": -0.08579, "timing_t": -17.05,
        "honest_value": 0.01397, "honest_t": 0.91,
        "incumbent": 0.01361,
        "measured_across": "176 stop x exit combinations, every one "
                           "of which flips from positive to negative",
        "lesson": (
            "the signal is real at t +6.53 and the price of acting "
            "on it is 100% of what it is worth. That is not a bug "
            "once corrected; it is an efficient market measured "
            "directly"),
    },
    "entry_bar_favourable_excursion": {
        "policy": "fade + or_0.5 + target_0.5R",
        "apparent_held_out_R": 0.13780, "apparent_t": 19.97,
        "corrected_held_out_R": -0.08241, "corrected_t": -9.89,
        "what_was_wrong": (
            "a fade SELLS the range high, so the entry bar's "
            "favourable extreme is that bar's LOW -- very likely "
            "printed before price rose to the level being sold. "
            "Crediting it hands the fade the whole downswing that "
            "preceded the breakout it is fading"),
        "cost_to_the_incumbent_of_fixing_it": 0.00186,
        "lesson": (
            "a bar reports its high and its low and not their order. "
            "The adverse extreme must be charged and the favourable "
            "one must not be credited, and the asymmetry only bites "
            "policies whose favourable extreme is far from the fill"),
    },
}

# --- Phase 2: the information ceiling ------------------------------
CEILING = {
    "states_tested": 311,
    "max_mutual_information_mbits": 1.02,
    "best_conditional_gain_R": 0.02483,
    "best_state": "EU50EUR_clv_on",
    "family_max_null_median": 0.01535,
    "family_max_null_p95": 0.02736,
    "p": 0.080,
    "correction": (
        "the first floor used one state and gave p = 0.000; the "
        "second used 62 of the 311 searched, which is WORSE -- a "
        "smaller family has a lower null maximum, so it flatters the "
        "search. Only the full 311-state floor is reported, and it "
        "gives p = 0.080"),
    "verdict": ("ten of twelve own-instrument states produce a "
                "NEGATIVE conditional gain out of sample; the best "
                "state of 311 does not clear its own family's null"),
}

# --- Phase 6: state -> action --------------------------------------
# Never a best-action label, which would be the oracle in a
# classifier's clothes. The model learns where one action beats
# another ON THE FIT PERIOD and the switch is then frozen.
STATE_ACTION = {
    "skip":          (0.02364, 2.28, 0.225),
    "exit_later":    (0.01720, 2.38, 0.025),
    "stop_tighter":  (0.01699, 2.11, 0.900),
    "exit_sooner":   (0.01293, 1.48, 0.925),
    "stop_wider":    (0.00628, 2.10, 0.400),
    "entry_delayed": (0.00155, 0.45, 0.225),
    "note": ("values are (held-out gain in R, t, p against a "
             "family-max null over 48 states). One of six reaches "
             "p = 0.025, where six questions need p < 0.0083. And "
             "stop_tighter fires on 100% of sessions, so it is the "
             "stop axis rediscovered, not a state-conditional action"),
}

# --- Phase 7: portfolio --------------------------------------------
PORTFOLIO = {
    "concurrency_payout": {1: 0.4163, 2: 0.4870, 4: 0.5750,
                           8: 0.5833, 16: 0.5733},
    "concurrency_lift": {1: 0.0010, 2: 0.0940, 4: 0.1960,
                         8: 0.1947, 16: 0.2323},
    "concurrency_ruin": {1: 0.5433, 2: 0.4913, 4: 0.3340,
                         8: 0.3840, 16: 0.2890},
    "finding": ("one instrument a day has a payout LIFT of +0.10% -- "
                "nothing. Four has +19.60%. Diversification across "
                "correlated instruments is the second largest lever "
                "found, and it needs no prediction at all"),
    "instrument_selection": {
        "top2": -0.0673, "top4": -0.0547, "top6": 0.0663,
        "top8": 0.0397, "top12": 0.1143, "top16": 0.2323,
        "all28_with_fx": -0.0507},
    "selection_verdict": (
        "ranking instruments by fit-period mean is worse than keeping "
        "all sixteen at every set size. A search over the same set "
        "sizes with SHUFFLED instrument labels reaches a median "
        "payout of 66.20% against the real 57.33%, p = 1.000. "
        "Performance ranking fails for the fourth milestone running"),
}

# --- Phase 8: capital acquisition ----------------------------------
# Rate, not probability -- and with the failed attempts counted.
# `median_days_to_payout` is the median over paths that PAID, so a
# rate built on it is survivorship and ranks 3% risk eleven times
# above 0.25%. Expected days per ATTEMPT is the honest denominator.
CAPITAL = {
    "ladder": {
        # risk: (payout, ruin, attempts/payout, days/payout,
        #        payouts/yr, null/yr, lift/yr)
        0.0025: (0.5657, 0.2888, 1.8, 119, 2.12, 1.27, 0.85),
        0.0050: (0.3505, 0.6495, 2.9, 44, 5.74, 4.37, 1.37),
        0.0075: (0.2857, 0.7143, 3.5, 25, 10.10, 8.48, 1.61),
        0.0100: (0.2418, 0.7583, 4.1, 18, 14.29, 12.17, 2.12),
        0.0150: (0.2298, 0.7703, 4.4, 12, 20.79, 18.35, 2.44),
        0.0200: (0.2595, 0.7405, 3.9, 9, 27.05, 23.65, 3.40),
        0.0300: (0.2465, 0.7535, 4.1, 8, 31.52, 28.02, 3.50),
        0.0500: (0.2318, 0.7683, 4.3, 7, 35.10, 31.91, 3.19),
    },
    "finding": (
        "risk fraction is the largest lever in the milestone and it "
        "carries no information whatsoever. It trades probability "
        "against speed: a quarter of a per cent gives a 56.6% payout "
        "in 1.8 attempts and 119 days; three per cent gives 24.7% in "
        "4.1 attempts and 8 days. Which is better is a fact about "
        "the trader's fee and horizon, not about the strategy"),
    "the_catch": (
        "88.9% of the high-risk rate is reproducible with no edge "
        "(28.02 of 31.52 payouts a year), against 60% at low risk. "
        "Raw rate rises with recklessness because a driftless series "
        "also reaches a barrier, and reaches it faster when the "
        "steps are bigger"),
}
