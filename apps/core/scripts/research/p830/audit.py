"""P830 — auditing one number, and the arithmetic that governs it.

THE NUMBER
----------
The incumbent rule returns about +0.0135 R per trade at t near +1.06
on the held-out period. Four milestones have failed to improve it
from information (P827), from action (P828), from portfolio and
capital geometry (P828) and from survival (P829). The question is no
longer how to improve it. The question is whether it is there.

THE ARITHMETIC THAT GOVERNS EVERYTHING ELSE
-------------------------------------------
A trade-level standard error is wrong here, and wrong by a large
factor. Sixteen instruments trade the same session and move together,
so the sixteen trades on one day are not sixteen observations. The
ratio between the honest standard error and the naive one is the
DESIGN EFFECT, and it decides every number in a power analysis.

With 36,852 trades and a per-trade standard deviation near 0.77, the
naive standard error is 0.0040 and the naive t for +0.0135 would be
about +3.4. The observed t is +1.06. The gap is the design effect, and
it is measured here rather than assumed, because a power analysis
built on the naive n would conclude the question is nearly settled
when it is not.

WHAT WOULD ACTUALLY SETTLE IT
-----------------------------
More of the same panel adds days slowly: 2,654 sessions over eleven
years. But there is a sample this programme has never touched. P826's
universe selection ran on a twenty-eight-instrument panel of CFDs and
futures and explicitly recorded that it carried no ETFs. Fifteen
equity ETFs are cached from 2008, which is:

  fifteen instruments no rule was ever fitted to, and
  eight years before the panel's history even starts

Nothing about the incumbent -- the thirty-minute range, the 1.5x
stop, the 1R target, the close exit, the no-FX and no-FOMC rules --
was chosen with any knowledge of them. That makes them a replication
rather than a robustness check, and a replication is the only thing
that can answer this brief.

THE FROZEN RULE
---------------
Nothing is swept. Nothing is chosen. The rule is exactly as P828
left it, including both of P828's corrections -- the entry bar's
favourable excursion withheld, and the structural stop guarded -- and
P830's cost model, which converts every friction term to basis points
of price at the stop width it was measured on.
"""

from __future__ import annotations

from math import erf, erfc, sqrt

# The rule, frozen. Any deviation here invalidates the audit.
RULE = {"or_bars": 6, "stop_mult": 1.5, "target_r": 1.0,
        "last_bar": 77, "entry": "immediate",
        "exclusions": ("FX", "FOMC days")}

# The claim under audit, as the brief states it.
CLAIM = {"edge_R": 0.0135, "t": 1.06}

# What the edge has to clear to be worth anything. P824 measured the
# execution floor; P828 measured the cost model actually applied.
THRESHOLDS = {
    "zero": 0.0,
    "measured_cost": 0.01306,
    "execution_floor": 0.00470,
    "prop_futures_floor": 0.01293,
    "deployment": 0.0200,
}


def phi(z: float) -> float:
    """Standard normal CDF."""
    return 0.5 * (1.0 + erf(z / sqrt(2.0)))


def two_sided_p(t: float) -> float:
    return erfc(abs(t) / sqrt(2.0))


def z_for(p: float) -> float:
    """Inverse normal by bisection; no scipy in this programme."""
    lo, hi = -12.0, 12.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def design_effect(day_series: list[float], n_trades: int,
                  trade_sd: float) -> dict:
    """How much the day clustering costs, measured not assumed.

    The honest standard error is the one computed on day means. The
    naive one treats every trade as independent. Their ratio squared
    is the design effect: the factor by which the effective sample
    size is smaller than the trade count.
    """
    n_days = len(day_series)
    m = sum(day_series) / n_days
    sd_days = sqrt(sum((x - m) ** 2 for x in day_series) / (n_days - 1))
    se_clustered = sd_days / sqrt(n_days)
    se_naive = trade_sd / sqrt(n_trades)
    deff = (se_clustered / se_naive) ** 2 if se_naive > 0 else 0.0
    return {"n_trades": n_trades, "n_days": n_days,
            "trade_sd": trade_sd, "day_sd": sd_days,
            "se_naive": se_naive, "se_clustered": se_clustered,
            "inflation": se_clustered / se_naive if se_naive else 0.0,
            "design_effect": deff,
            "effective_n": n_trades / deff if deff > 0 else 0.0,
            "trades_per_day": n_trades / n_days}


def power_at(effect: float, se: float, alpha: float = 0.05,
             one_sided: bool = True) -> float:
    """Probability of detecting `effect` given this standard error."""
    if se <= 0:
        return 0.0
    crit = z_for(1.0 - alpha) if one_sided else z_for(1.0 - alpha / 2.0)
    return 1.0 - phi(crit - effect / se)


def mde(se: float, power: float = 0.80, alpha: float = 0.05,
        one_sided: bool = True) -> float:
    """The smallest effect detectable at this power."""
    crit = z_for(1.0 - alpha) if one_sided else z_for(1.0 - alpha / 2.0)
    return (crit + z_for(power)) * se


def days_needed(effect: float, day_sd: float, power: float = 0.80,
                alpha: float = 0.05, one_sided: bool = True) -> float:
    """Sessions required to reach this power against this effect."""
    if effect <= 0:
        return float("inf")
    crit = z_for(1.0 - alpha) if one_sided else z_for(1.0 - alpha / 2.0)
    return ((crit + z_for(power)) * day_sd / effect) ** 2


def posterior(obs: float, se: float, prior_mean: float,
              prior_sd: float) -> dict:
    """Normal-normal conjugate update, with the prior stated.

    The prior is the argument, not a hidden assumption. A programme
    that has tried and failed to find an edge thirty times should not
    carry a prior centred on the edge it hopes for, and saying so in
    the function signature is cheaper than arguing about it later.
    """
    if se <= 0 or prior_sd <= 0:
        return {}
    w_obs = 1.0 / (se * se)
    w_pri = 1.0 / (prior_sd * prior_sd)
    post_var = 1.0 / (w_obs + w_pri)
    post_mean = (obs * w_obs + prior_mean * w_pri) * post_var
    post_sd = sqrt(post_var)
    return {"prior_mean": prior_mean, "prior_sd": prior_sd,
            "observed": obs, "se": se,
            "post_mean": post_mean, "post_sd": post_sd,
            "shrinkage": (1.0 - post_mean / obs) if obs else 0.0}


def p_above(post: dict, threshold: float) -> float:
    """P(edge > threshold) under the posterior."""
    if not post:
        return 0.0
    return 1.0 - phi((threshold - post["post_mean"]) / post["post_sd"])


# ===================================================================
# THE AUDIT'S FINDINGS
# ===================================================================
# Every number below was measured in this milestone. Nothing is
# inherited and nothing is asserted.

# --- the replication -----------------------------------------------
# Fifteen equity ETFs, 2008-2026, running the frozen rule. P826
# recorded that the 28-instrument panel "carries no ETFs", so no
# parameter was ever chosen with reference to them.
REPLICATION = {
    "instruments": 15, "span": "2008-2026",
    "trades": 63274, "sessions": 4584,
    "net_R": 0.00576, "t": 1.06,
    "ci_95": (-0.00491, 0.01643),
    "trade_sd": 0.7348, "day_sd": 0.3685,
    "share_of_the_audited_claim": 0.43,
    "note": ("the t is identical to the panel's +1.06 and the effect "
             "is 43% of the size, because the ETF sample has 1.7x the "
             "sessions"),
}

# How independent is it, honestly. Four of the fifteen track markets
# the panel already trades through another vehicle.
INDEPENDENCE = {
    "all_15": (0.00576, 1.06, 4584),
    "pre_2016_era_untouched": (-0.00121, -0.14, 1997),
    "no_panel_analogue_11": (0.01221, 2.21, 4584),
    "no_analogue_and_pre_2016": (0.00932, 1.02, 1997),
    "has_a_panel_analogue_4": (-0.00851, -1.17, 4584),
    "2016_onward": (0.01114, 1.64, 2587),
    "analogues": {"SPY": "ES.F / SPX500", "QQQ": "NQ.F / NAS100",
                  "GLD": "GC.F / XAU", "SLV": "SI.F / XAG"},
    "the_uncomfortable_pattern": (
        "the era no milestone has examined gives -0.00121 R at "
        "t -0.14; the era examined thirty times gives +0.01114 R at "
        "t +1.64. That is either a regime difference or a rule shaped "
        "by the data it was found in, and this audit cannot separate "
        "them"),
}

# --- Phase 1: power ------------------------------------------------
# The design effect is the number that governs everything else. A
# trade-level standard error would say the question is nearly settled.
POWER = {
    "etf_design_effect": 3.47,
    "etf_se_inflation": 1.86,
    "etf_effective_n": 18224,
    "etf_trades": 63274,
    "panel_observed": (0.01125, 1.59),
    "power_to_detect_0135": 0.602,
    "mde_at_80pct": 0.01763,
    "mde_note": ("the minimum detectable effect at 80% power is LARGER "
                 "than the claim being audited"),
    # sessions, not trades: a session is the unit the standard error
    # is computed on and sixteen instruments share one
    "sessions_for_80pct": {0.0135: 4607, 0.00576: 25309, 0.00445: 42404},
    "years_for_80pct": {0.0135: 18, 0.00576: 100, 0.00445: 168},
}

# --- Phase 2: eras -------------------------------------------------
ERAS = {
    "2008-2011": (0.00424, 0.31, 1002),
    "2012-2015": (-0.00669, -0.58, 995),
    "2016-2019": (0.00650, 0.57, 965),
    "2020-2022": (0.01506, 1.12, 724),
    "2023-2026": (0.01295, 1.22, 898),
    "positive": "4 of 5", "clearing_t_2": "0 of 5",
}

# --- Phase 3: instruments ------------------------------------------
INSTRUMENTS = {
    "positive": "10 of 15",
    "clearing_t_plus_2": 4, "clearing_t_minus_2": 1,
    "best": ("SOXL", 0.04989, 3.76),
    "worst": ("SPY", -0.02825, -2.33),
    "leave_one_out_range": (0.00396, 0.00862),
    "most_influential": ("GDX", 0.00396, 0.70),
    "the_awkward_detail": (
        "SPY and QQQ are the only two ETFs whose spread P820 actually "
        "MEASURED on the one-second tape, and both are negative. The "
        "largest positive edges belong to instruments carrying an "
        "assumed 0.3312 bp"),
}

# --- Phase 4: the friction boundary, and the calibration it needed --
# Roll's estimator on five-minute closes is badly biased upward: the
# quote bounce it is meant to recover is diluted by five minutes of
# real price movement. Six instruments have one-second ground truth,
# so the bias is measured rather than assumed.
FRICTION = {
    "breakeven_extra_bp": 0.406,
    "assumed_bp": 0.3312,
    "roll_5min_raw_range": (2.30, 23.65),
    "calibration_points": 6,
    "calibration_factor_range": (5.3, 21.2),
    "calibration_geomean": 11.3,
    "calibrated_bp_range": (0.204, 2.100),
    "instruments_above_their_own_breakeven": "9 of 15",
    "pooled_under_each_assumption": {
        "assumed_0.3312_bp": (0.00576, 1.06),
        "calibrated_per_instrument": (0.00445, 0.82),
        "raw_5min_roll": (-0.05487, -10.06),
        "flat_1.0_bp": (-0.00394, -0.72),
        "flat_2.0_bp": (-0.01811, -3.33),
    },
    "sensitivity": {0.0: 0.00576, 0.25: 0.00222, 0.5: -0.00133,
                    1.0: -0.00842, 2.0: -0.02259, 4.0: -0.05094},
    "the_binding_constraint": (
        "the friction uncertainty band is 0.00970 R, which is 1.2x "
        "the size of the pooled edge. Whether the edge exists is, "
        "almost exactly, the question of whether the average effective "
        "spread is below three quarters of a basis point -- and 13 of "
        "15 ETFs and 22 of 28 panel instruments have never had theirs "
        "measured"),
}

# --- Phase 5: the posterior ----------------------------------------
POOLED = {"net_R": 0.00780, "se": 0.00432,
          "se_with_30pct_correlation_allowance": 0.00492,
          "t": 1.58,
          "panel": (0.01125, 0.00709),
          "etf": (0.00576, 0.00544)}

# P(edge > threshold), by prior. The prior is an argument, not a
# hidden assumption: a programme with thirty failed searches behind it
# should not carry one centred on the edge it hopes for.
POSTERIOR = {
    "priors": {"sceptical": (0.0, 0.0050),
               "neutral": (0.0, 0.0200),
               "optimistic": (0.0135, 0.0100)},
    "P_gt_0": (0.870, 0.938, 0.978),
    "P_gt_00576_the_replication": (0.304, 0.630, 0.762),
    "P_gt_0135_the_claim": (0.003, 0.099, 0.149),
    "P_survives_flat_1bp": (0.051, 0.312, 0.429),
    "P_gt_0200_deployable": (0.000, 0.004, 0.006),
}

# --- Phase 6: randomisation ----------------------------------------
RANDOMISATION = {
    "sign_flip_p": 0.1432, "sign_flip_p95": 0.00903,
    "bootstrap_ci": (-0.00527, 0.01681), "bootstrap_P_gt_0": 0.850,
    "placebo_direction_randomised": (-0.00962, -3.27),
    "placebo_note": ("randomising the direction leaves only the cost "
                     "drag, at -0.00962 R and t -3.27, which is the "
                     "measure of how much the rule has to overcome"),
}

# --- Phase 7: economics if real ------------------------------------
ECONOMICS = {
    "trades_per_session": 13.8, "sessions_per_year": 252,
    "annual_return_by_risk": {0.0025: 0.0678, 0.005: 0.1356,
                              0.0075: 0.2034, 0.01: 0.2711},
    "on_50k_at_0.25pct": 3389, "on_150k_at_0.25pct": 10168,
    "payout_lift_by_risk": {0.0025: 0.0750, 0.005: 0.0407,
                            0.01: 0.0163},
    "comparison": ("the CFD panel's payout lift at the same risk was "
                   "+23.00%; on the replication it is +7.50%, because "
                   "the edge is 43% of the size"),
}

# --- Phase 8: if false, what explains it ---------------------------
FAILURE_MODES = (
    ("Spread understatement", 0.00970,
     "the leading candidate by a wide margin. The edge dies at 0.406 "
     "extra bp; a flat 1.0 bp gives -0.00394 R; 13 of 15 ETFs and 22 "
     "of 28 panel instruments carry an assumed 0.3312 bp"),
    ("Era-specific effect, or thirty milestones of exposure", 0.01234,
     "pre-2016 gives -0.00121 R, 2016 onward +0.01114 R. A regime "
     "difference and an overfit leave the same fingerprint, and "
     "nothing here can separate them"),
    ("Instrument composition", 0.02072,
     "the four ETFs duplicating panel markets give -0.00851 R, the "
     "eleven others +0.01221 R; dropping GDX alone takes the pooled "
     "edge to +0.00396 R"),
    ("Rule selection across P815 and P818", None,
     "the 30-minute range, the 1.5x stop and the 1R target came from "
     "a 9,450-cell grid. No out-of-sample test undoes that; only a "
     "sample chosen before the grid was run would, and none exists"),
    ("Intrabar resolution", None,
     "five-minute bars cannot order the stop and the target. P828's "
     "conservative convention costs the incumbent 0.00186 R; P809 "
     "bounded the residual but did not remove it"),
)

# --- Phase 9: the verdict ------------------------------------------
VERDICT = {
    "choice": "B -- Evidence supports a possible edge but data is "
              "insufficient",
    "confidence": {"A_real_edge": 0.10,
                   "B_possible_insufficient": 0.70,
                   "C_favours_no_edge": 0.18,
                   "D_cannot_determine": 0.02},
    "why_not_A": (
        "an edge of the audited size, +0.0135 R, has a posterior "
        "probability between 0.3% and 14.9%. The independent "
        "replication returns 43% of it, the minimum detectable effect "
        "at 80% power is LARGER than it, and no era or instrument cut "
        "reaches t = 2 except by multiplicity"),
    "why_not_C": (
        "P(edge > 0) is 87% to 98% under every prior tried, the "
        "replication is positive, 10 of 15 instruments and 4 of 5 eras "
        "are positive, and the bootstrap puts P(>0) at 85%. The "
        "evidence does not favour zero"),
    "why_not_D": (
        "a great deal can be determined. The sign is probably "
        "positive, the magnitude is probably half the claim, the "
        "binding uncertainty is friction rather than sampling, and the "
        "data required to settle it is quantified at a century of "
        "sessions. 'Cannot determine' would understate what was "
        "measured"),
}

ANSWER = (
    "Is the remaining +0.0135 R likely to be real? NOT AT THAT SIZE. "
    "A smaller positive edge probably is: the pooled estimate is "
    "+0.00780 R with a standard error of 0.00492, and P(edge > 0) runs "
    "87% to 98%. But P(edge > 0.0135) is 0.3% to 14.9%, P(edge large "
    "enough to survive a one-basis-point spread) is 5% to 43%, and "
    "P(edge > 0.0200, the level worth deploying) is at most 0.6%. "
    "The binding uncertainty is not sampling -- it is friction. The "
    "edge dies at 0.406 extra basis points of spread, and the band of "
    "plausible spreads is 1.2 times the size of the edge itself."
)

NEXT_EXPERIMENT = {
    "what": ("measure the effective spread on the one-second tape for "
             "the instruments actually traded, not six of them"),
    "why": ("the audit reduces to a single unmeasured quantity. "
            "Settling the edge statistically needs a century of "
            "sessions; settling the spread needs a data fetch. One of "
            "those is available this week"),
    "cost": "a fetch and a rerun of P823's estimator",
    "decisiveness": ("if the average effective spread is above about "
                     "0.74 bp the edge is gone and the programme has "
                     "its answer. If it is below, the edge stands at "
                     "roughly half the audited size and the question "
                     "becomes whether half is worth deploying"),
}
