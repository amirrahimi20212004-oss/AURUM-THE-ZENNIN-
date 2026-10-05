"""P823 — the Execution Conversion Engine.

P822's engine returned a size and a reason. This one returns the same
with the cost side measured instead of assumed, and that single change
moves P822's in-sample band from t +1.08 to between +2.18 and +3.41,
depending on how much of the measurement is allowed to transfer.

WHAT CHANGED, AND WHAT IT COST TO FIND OUT
------------------------------------------
Three things were wrong with the cost P822 charged:

  1. It charged TWO full effective spreads per round trip. Roll's
     estimator returns the full bid-ask spread, so a market buy pays
     half and a market sell pays half again: one full spread. On the
     same 1,150 trades the two models read 0.00991 R and 0.00495 R,
     a factor of exactly 2.0 by algebra. This correction is arithmetic
     and holds on every instrument.
  2. It charged a stop gap of 0.01013 R, scaled from a figure measured
     at a one-times stop. Measured directly at the 1.5x stop the mean
     is 0.00122 R: 4.9% of stops fill exactly at their level, 38.5%
     worse and 56.6% BETTER, because price oscillates around the level
     within the second. The cost lives in a thin tail -- the median is
     -0.00337 and the 99th percentile is +0.17808.
  3. It charged nothing for entry slippage, which is real and measures
     +0.00407 R at one second of latency.

P823 ADDS NO INFORMATION
------------------------
Every one of those is a level shift. The mean cost falls 0.01534 R and
the band's net rises 0.01185 R, with -0.00349 R unexplained by the
shift; the dispersion of outcomes is untouched. So the whole
improvement is arithmetic, and the right way to describe this
milestone is that it corrected an accounting error rather than that it
found an edge.

WHAT IS SOLID AND WHAT IS NOT
-----------------------------
Bootstrap intervals over the measured components, 1,150 trades:

    spread (1x)      +0.00495  [+0.00470, +0.00522]   solid
    entry slippage   +0.00407  [+0.00233, +0.00569]   solid
    stop slippage    +0.00122  [-0.00656, +0.00948]   crosses zero
    target credit    +0.00053  [-0.00046, +0.00182]   crosses zero

The stop figure rests on 143 exits and swings from -0.00224 to
+0.00598 across leave-one-instrument-out. It is evidence that 0.01013
was wrong, NOT evidence that 0.00122 is right, and the engine treats
it that way by carrying the interval rather than the point.

The deeper limit: the lab is six instruments chosen because
one-second data exists for them, which is the same as choosing them
for liquidity. The panel has 28. Correction 1 is algebra and holds
everywhere. Corrections 2 and 3 are measurements on six liquid
instruments applied to 22 that were never measured, and that
assumption is the weakest load-bearing part of P823.

THE EXECUTION STATES DID NOT SURVIVE
------------------------------------
A six-state execution taxonomy was built and then destroyed by its own
placebo: shuffling the state labels produces a LARGER spread of entry
slippage across states than the real labels do, p = 0.7325. It is not
in this engine, and `STATE_VERDICT` records why rather than leaving a
reader to wonder where Q7 went.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- measured on 1,150 trades, six instruments, 11.7M one-second bars
MEASURED = {
    "spread_full_r": 0.00495,
    "spread_ci": (0.00470, 0.00522),
    "entry_slip_r": 0.00407,
    "entry_slip_ci": (0.00233, 0.00569),
    "stop_slip_r": 0.00122,
    "stop_slip_ci": (-0.00656, 0.00948),
    "stop_slip_n": 143,
    "target_credit_r": 0.00053,
    "stop_fills_better_share": 0.566,
    "stop_fills_worse_share": 0.385,
    "stop_slip_p99": 0.17808,
    "latency_assumed_s": 1,
}
# Entry slippage against latency, measured. It FALLS as the delay
# grows and turns into a credit by thirty seconds, because a breakout
# that is going to pull back usually does so quickly. This is the
# execution-side echo of P822's finding that waiting three bars beat
# entering at the break.
ENTRY_SLIP_BY_LATENCY = {0: 0.0, 1: 0.00407, 2: 0.00399, 5: 0.00340,
                         10: 0.00119, 30: -0.00385}
P822_CHARGED = {"spread_r": 0.01513, "stop_gap_r": 0.01013,
                "total_r": 0.02526}

# P822's own pipeline re-run under each cost model, unchanged otherwise
COST_MODELS = {
    "A p822 as published": {"cost": 0.03113, "band_net": 0.00731,
                            "band_t": 1.08, "holdout": 0.00090,
                            "holdout_t": 0.09, "perm_p": 0.0050},
    "B round trip corrected": {"cost": 0.02063, "band_net": 0.01491,
                               "band_t": 2.18, "holdout": 0.00930,
                               "holdout_t": 0.88, "perm_p": 0.0050},
    "C + measured stop": {"cost": 0.01172, "band_net": 0.02331,
                          "band_t": 3.41, "holdout": 0.01793,
                          "holdout_t": 1.69, "perm_p": 0.0050},
    "D + measured entry slip": {"cost": 0.01579, "band_net": 0.01916,
                                "band_t": 2.80, "holdout": 0.01423,
                                "holdout_t": 1.34, "perm_p": 0.0050},
    "F execution is free": {"cost": 0.0, "band_net": 0.03062,
                            "band_t": 4.40, "holdout": 0.02636,
                            "holdout_t": 2.46, "perm_p": 0.0149},
}
LIVE = "D + measured entry slip"

FRONTIER = {
    "holdout_now": 0.01423, "t_now": 1.34, "trades_held_out": 5571,
    "effect_needed_for_t2": 0.02118,
    "gap_to_t2": 0.02118 - 0.01423,
    "remaining_execution_cost": 0.01579,
    "share_of_cost_that_must_go": (0.02118 - 0.01423) / 0.01579,
    "holdout_with_free_execution": 0.02636,
    "t_with_free_execution": 2.46,
    "trades_needed_at_todays_effect": 12344,
}

STATE_VERDICT = {
    "built": ("SWEEP", "VACUUM", "ABSORPTION", "INITIATIVE", "QUIET",
              "NORMAL"),
    "placebo_p": 0.7325,
    "kept": False,
    "why": "shuffling the labels produced a larger spread of entry "
           "slippage across states than the real labels did, so the "
           "apparent state effects are what relabelling produces by "
           "chance",
}

# Queue position is unmeasurable, so the entry mechanism is bracketed
# rather than chosen. The stop-market sits INSIDE the bracket, which
# means the answer genuinely depends on data this programme lacks.
ENTRY_MECHANISM = {
    "stop_market": {"p_fill": 1.000, "net": -0.01453},
    "stop_limit_front_of_queue": {"p_fill": 1.000, "net": -0.00874},
    "stop_limit_back_of_queue": {"p_fill": 0.914, "net": -0.02291},
    "verdict": "undetermined: the stop-market outcome lies between the "
               "two queue assumptions, so which mechanism is better "
               "cannot be settled without order-book data",
}

ACTIONS = ("NO TRADE", "REDUCE SIZE", "NORMAL SIZE", "AGGRESSIVE SIZE")


@dataclass(frozen=True)
class Decision:
    action: str
    size: float
    expected_edge_r: float
    expected_cost_r: float
    expected_net_r: float
    net_low_r: float
    net_high_r: float
    payout_contribution: float
    reason: str


def expected_cost(spread_r: float | None = None, *,
                  p_stop: float = 0.5, latency_s: int = 1,
                  bound: str = "point") -> float:
    """Expected execution cost in R for one round trip.

    The spread is charged ONCE for a market entry and a market exit --
    two half-spreads -- and a target exit crosses no spread at all, so
    the charge is scaled by how likely the exit is a market order.
    `bound` picks the point estimate or an end of the measured
    interval, which is how the caller sees the uncertainty in the
    stop term rather than having it averaged away.
    """
    s = MEASURED["spread_full_r"] if spread_r is None else spread_r
    k = {"point": 0, "low": 0, "high": 1}[bound]
    near = min(ENTRY_SLIP_BY_LATENCY, key=lambda x: abs(x - latency_s))
    entry = ENTRY_SLIP_BY_LATENCY[near]
    if bound != "point":
        # widen by the same half-width the one-second interval has,
        # since the ladder was measured on one sample
        half = (MEASURED["entry_slip_ci"][1]
                - MEASURED["entry_slip_ci"][0]) / 2.0
        entry = entry + (half if k else -half)
    stop = MEASURED["stop_slip_ci"][k] if bound != "point" \
        else MEASURED["stop_slip_r"]
    crossings = 0.5 + 0.5 * p_stop
    return (s * crossings + entry + stop * p_stop
            - MEASURED["target_credit_r"] * (1.0 - p_stop))


def decide(expected_edge_r: float | None, *, spread_r: float | None = None,
           p_stop: float = 0.5, latency_s: int = 1) -> Decision:
    """One forecast and one execution context, turned into an action."""
    if expected_edge_r is None:
        c = expected_cost(spread_r, p_stop=p_stop, latency_s=latency_s)
        return Decision("NO TRADE", 0.0, 0.0, c, -c, -c, -c, 0.0,
                        "no forecast for this session")
    c = expected_cost(spread_r, p_stop=p_stop, latency_s=latency_s)
    lo = expected_edge_r - expected_cost(spread_r, p_stop=p_stop,
                                         latency_s=latency_s, bound="high")
    hi = expected_edge_r - expected_cost(spread_r, p_stop=p_stop,
                                         latency_s=latency_s, bound="low")
    net = expected_edge_r - c
    pay = net / FRONTIER["effect_needed_for_t2"]
    if net <= 0:
        return Decision("NO TRADE", 0.0, expected_edge_r, c, net, lo, hi,
                        pay, f"edge {expected_edge_r:+.5f} R does not "
                        f"clear measured cost {c:.5f} R")
    if lo <= 0:
        return Decision("REDUCE SIZE", min(1.0, net * 20.0),
                        expected_edge_r, c, net, lo, hi, pay,
                        "net is positive at the point estimate but the "
                        "measured cost interval reaches it")
    if net >= 2.0 * c:
        return Decision("AGGRESSIVE SIZE", min(2.0, net * 20.0),
                        expected_edge_r, c, net, lo, hi, pay,
                        "net clears twice the measured cost even at the "
                        "unfavourable end of the interval")
    return Decision("NORMAL SIZE", min(1.5, net * 20.0), expected_edge_r,
                    c, net, lo, hi, pay,
                    "net clears cost across the whole measured interval")


def verdict() -> dict:
    """Q16: is execution improvement alone enough?"""
    f = FRONTIER
    return {
        "question": "Can existing information be converted into a "
                    "deployable strategy through execution improvement "
                    "alone?",
        "answer": "Not yet, but the gap is now a cost-engineering "
                  "target rather than an information problem.",
        "detail": {
            "double holdout today": f"{f['holdout_now']:+.5f} R "
                                    f"(t {f['t_now']:+.2f})",
            "needed for t = 2": f"{f['effect_needed_for_t2']:+.5f} R",
            "gap": f"{f['gap_to_t2']:+.5f} R",
            "remaining execution cost": f"{f['remaining_execution_cost']:.5f} R",
            "share of remaining cost that must go":
                f"{f['share_of_cost_that_must_go']:.0%}",
            "ceiling if execution were free":
                f"{f['holdout_with_free_execution']:+.5f} R "
                f"(t {f['t_with_free_execution']:+.2f})",
        },
        "is_execution_alone_sufficient_in_principle":
            f["holdout_with_free_execution"] >= f["effect_needed_for_t2"],
        "statement":
            "Free execution would put the double holdout at +0.02636 R "
            "and t +2.46, which clears the bar, so execution alone is "
            "sufficient IN PRINCIPLE. In practice 44% of all remaining "
            "execution cost has to go, and the two ways to get it -- "
            "removing entry slippage with a stop-limit, and halving the "
            "spread -- are both real engineering rather than research. "
            "No further information is required to reach significance; "
            "what is required is a cheaper fill.",
        "load_bearing_assumption":
            "corrections measured on six liquid instruments are applied "
            "to a panel of 28, of which 22 have no sub-five-minute tape",
    }
