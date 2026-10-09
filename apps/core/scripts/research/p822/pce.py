"""P822 — the Probability Conversion Engine.

P821 delivered a calibrated forecast and returned NO TRADE on every
session. P822 asks the next question: given a forecast, what turns it
into a payout? The answer this engine encodes is an arithmetic one.

    net per trade = (selection lift) - (spread + stop gap)

Every number in it was measured, and the two sides are almost exactly
equal. On instruments and time periods the model never saw, selecting
the top quartile lifts net R per trade by +0.02132, from -0.02042 to
+0.00090. The friction it has to pay at that band is 0.02526 R, of
which 0.01513 is the effective spread crossed twice and 0.01013 is
what a stop order pays past its level. Information worth 2.13 points
of R meets a bill for 2.53, and the trade lands on zero.

That is the whole finding, and this engine is built to state it rather
than to hide it. `decide()` will size a trade, because the ranking is
real -- a within-instrument permutation of it gives p = 0.0050 -- but
`verdict()` reports that the engine does not clear its own deployment
bar, and the reason is not a missing feature. It is that the measured
headroom out of sample, +0.00090 R against a 0.01513 R spread, is six
per cent of one spread. Nothing in the information layer moves a
number that small. Only a cheaper fill does.

WHAT WOULD CHANGE THE ANSWER
----------------------------
Three quantities, in the order of how much they would move:

  1. The spread. Breakeven is at 1.48x the measured spread IN SAMPLE
     and about 1.06x out of sample. Halving the effective spread --
     direct market access, resting orders instead of crossing, or an
     instrument set chosen for cost rather than for edge -- puts the
     band at roughly +0.0085 R per trade, which is a real number.
  2. The stop gap, 0.01013 R, which is 40% of the bill and is a pure
     function of stop WIDTH: the burden identity says R lost per basis
     point is entry / stop_width / 1e4, so a wider stop shrinks it.
     Q2 found that the widest stops do come closest to breakeven, and
     they get there by this mechanism and no other.
  3. The forecast itself, which would have to roughly double its lift
     to matter as much as either of the above. Nine years and 71,362
     sessions of this programme have not doubled it.

HOW TO READ A SIZE OF ZERO
--------------------------
`decide()` returns zero when predicted net does not clear measured
cost. That is not an error state and not an absence of opinion: it is
the engine saying the forecast is real but too small to pay for
itself, which is the same thing the arithmetic above says, applied to
one session instead of to 71,362.
"""

from __future__ import annotations

from dataclasses import dataclass

# Everything below was measured, not chosen. Sources, in order:
# the Q3 band and the Q8 friction ladder (destruction.json), the Q14
# double holdout (refutation.json), the Q0 chain (identity.json).
BAND_SHARE = 0.25
MEASURED = {
    "band_gross_r": 0.03256,
    "band_net_r": 0.00731,
    "band_net_t": 1.08,
    "spread_r": 0.01513,
    "stop_gap_r": 0.01013,
    "breakeven_spread_multiple_in_sample": 1.48,
    "permutation_p": 0.0050,
    "holdout_net_r": 0.00090,
    "holdout_t": 0.09,
    "holdout_lift_r": 0.02132,
    "holdout_unselected_r": -0.02042,
    "bonferroni_p_over_bands": 0.0350,
}
# A trade must beat its own cost by this much before it is worth
# taking. Zero would mean "take anything with a positive forecast",
# which the holdout says is a coin flip on whether friction was
# estimated correctly that day.
MARGIN_R = 0.0

# P(payout) for the best firm and risk the sweep found, and the risk
# of ruin that comes with it. Both are reported because quoting the
# first without the second is how these accounts are sold.
PAYOUT = {"firm": "FTMO", "risk": 0.005, "p_pass": 0.430,
          "p_withdraw_given_pass": 0.844, "p_payout": 0.3633,
          "p_ruin": 0.618, "median_days_to_payout": 34}


@dataclass(frozen=True)
class Decision:
    """A size multiple, and the arithmetic that produced it."""

    size: float
    forecast_net_r: float
    cost_r: float
    headroom_r: float
    reason: str

    @property
    def trade(self) -> bool:
        return self.size > 0.0


def cost_of(spread_r: float | None = None,
            stop_gap_r: float | None = None,
            spread_multiple: float = 1.0) -> float:
    """Total friction in R. `spread_multiple` stresses the spread."""
    s = MEASURED["spread_r"] if spread_r is None else spread_r
    g = MEASURED["stop_gap_r"] if stop_gap_r is None else stop_gap_r
    return spread_multiple * s + g


def size_from_edge(headroom_r: float, cap: float = 2.0) -> float:
    """Size proportional to the edge that survives cost.

    Q9-Q11 found that at a +-1R payoff kelly(p) = 2p - 1, so Kelly and
    "size proportional to expected net" are the same rule, and the
    Kelly fraction is indistinguishable from the risk-per-trade
    setting once mean size is held constant. There is therefore one
    sizing shape here, not seven, and this is it. The scale of 20 puts
    an edge of 0.05 R at a size of one.
    """
    return min(cap, max(0.0, headroom_r * 20.0))


def decide(forecast_net_r: float | None, *, spread_r: float | None = None,
           stop_gap_r: float | None = None,
           spread_multiple: float = 1.0,
           margin_r: float = MARGIN_R) -> Decision:
    """Turn one forecast into a size, or into a reasoned zero."""
    c = cost_of(spread_r, stop_gap_r, spread_multiple)
    if forecast_net_r is None:
        return Decision(0.0, 0.0, c, -c, "no forecast for this session")
    head = forecast_net_r - c
    if head <= margin_r:
        return Decision(
            0.0, forecast_net_r, c, head,
            f"forecast {forecast_net_r:+.5f} R does not clear "
            f"cost {c:.5f} R")
    return Decision(size_from_edge(head), forecast_net_r, c, head,
                    f"edge of {head:+.5f} R survives cost {c:.5f} R")


def verdict() -> dict:
    """Does the engine clear a deployment bar? State it, do not imply it."""
    m = MEASURED
    bar = {
        "out of sample positive":
            m["holdout_net_r"] > 0,
        "out of sample significant":
            abs(m["holdout_t"]) > 2.0,
        "ranking beats its permutation null":
            m["permutation_p"] < 0.05,
        "survives the multiplicity it was chosen under":
            m["bonferroni_p_over_bands"] < 0.05,
        "transfers to unseen instruments and periods":
            m["holdout_lift_r"] > 0,
        "signal exceeds friction with room to spare":
            m["holdout_net_r"] > m["spread_r"] * 0.25,
        "produces a payout path without a majority chance of ruin":
            PAYOUT["p_ruin"] < 0.5,
    }
    passed = sum(1 for v in bar.values() if v)
    return {
        "criteria": bar,
        "passed": passed,
        "of": len(bar),
        "deployable": passed == len(bar),
        "headroom_as_share_of_one_spread":
            m["holdout_net_r"] / m["spread_r"],
        "statement":
            "The information is real, it transfers, and it is worth "
            "+0.02132 R per trade on data the model never saw. The "
            "friction it must pay is 0.02526 R. Conversion fails by "
            "the difference, and the difference is friction, not "
            "information.",
    }
