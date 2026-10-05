"""P826 — where ORB information survives, and where it dies.

THE SHAPE OF THE ANSWER
-----------------------
Two exclusions, both structural, neither fitted to a performance
ranking, and together they are the whole of the deployable universe.
No instrument was chosen for being good. Instruments were chosen for
NOT having the properties that destroy the edge, which is a different
and much more durable kind of selection.

WHY FX DIES: THE BURDEN IDENTITY
--------------------------------
The opening range sets the R unit, and friction is a fixed number of
basis points. So an instrument whose 30-minute range is a small
fraction of its price pays more R for the same spread. P820 wrote the
identity; P826 measures it across the panel:

    rank correlation of (opening range / price) with cost:  -0.996

That is as close to deterministic as a cross-section gets, and it is
arithmetic rather than a discovery. What the arithmetic does is sort
the universe:

    class     OR / price     cost R     gross R      net R
    energy        75.3 bp    0.00858   +0.01103   +0.00245
    metal         50.8 bp    0.01047   +0.01885   +0.00838
    index         46.1 bp    0.01094   +0.02707   +0.01613
    FX            15.0 bp    0.02204   -0.00245   -0.02448

FX's opening range is a third the width of everyone else's relative
to price, so it pays twice the friction. But that is only part of it,
and the honest split against the class that works is:

    FX net deficit against index    -0.04061 R
      from gross                    -0.02951 R   (73%)
      from cost                     -0.01110 R   (27%)

So FX is BOTH, and mostly the first. Its gross alone is -0.00245 at
t -0.55 -- indistinguishable from zero, not negative -- while every
other class carries a gross edge between +0.011 and +0.027. The
structural measure explains the cost quarter of the problem
exactly and the gross three quarters not at all.

A FAILED MECHANISM, RECORDED
----------------------------
The first attempt measured "does a real 09:30 auction exist" as the
overnight gap over ATR, on the reasoning that a continuously traded
instrument has no open and therefore no auction. The sort came back
inverted, and the numbers gave it away before the interpretation did:
within FX, gap/ATR ran from 0.6601 to 0.0027, a 240-fold spread
between near-identical instruments. `on_gap_abs` is already a
fraction of price while `vol_atr14` is absolute, so their ratio is
proportional to 1/price and nothing else -- multiply each FX ratio by
its price and they all collapse to about 0.37. The sort was ranking
instruments by inverse price level, and because price tracks asset
class it reproduced the FX split while looking like a mechanism.

WHY FOMC DAYS DIE
-----------------
Thirty regime cells were cut and twenty-five are positive. Exactly
one is significantly negative, and it is the one with an obvious
mechanism: an opening-range breakout taken between 09:30 and 10:00 on
a day whose structure is owned by a 14:00 announcement.

    FOMC day      -0.15426 R   t -5.86   1,213 trades
    every other day +0.01684 R  t +3.93  34,367 trades

One cell of thirty is a multiplicity problem, and this one pays its
debt: the raw p is 2.3e-09 and survives Bonferroni over all thirty
cuts at 7e-08.
"""

from __future__ import annotations

FX = ("AUD/JPY", "AUD/USD", "EUR/CHF", "EUR/GBP", "EUR/JPY", "EUR/USD",
      "GBP/JPY", "GBP/USD", "NZD/USD", "USD/CAD", "USD/CHF", "USD/JPY")

TRADE = ("BCO/USD", "ES.F", "GC.F", "NAS100/USD", "NATGAS/USD", "NQ.F",
         "SI.F", "SPX500/USD", "US2000/USD", "US30/USD", "WTICO/USD",
         "XAG/USD", "XAU/USD", "XCU/USD", "XPD/USD", "XPT/USD")

EXCLUDE_DAYS = ("FOMC announcement days",)

CLASS_TABLE = {
    "energy": {"or_price_bp": 75.3, "cost": 0.00858, "gross": 0.01103,
               "net": 0.00245, "t": 0.23, "n": 6776},
    "metal": {"or_price_bp": 50.8, "cost": 0.01047, "gross": 0.01885,
              "net": 0.00838, "t": 1.37, "n": 15637},
    "index": {"or_price_bp": 46.1, "cost": 0.01094, "gross": 0.02707,
              "net": 0.01613, "t": 2.64, "n": 15662},
    "fx": {"or_price_bp": 15.0, "cost": 0.02204, "gross": -0.00245,
           "net": -0.02448, "t": -5.51, "n": 33287},
}
ETF_NOTE = ("the 28-instrument panel carries no ETFs; QQQ and SPY "
            "exist only in the one-second execution lab, so the ETF "
            "row the brief asks for is unavailable rather than "
            "estimated")

MECHANISM = {
    "rank_corr_or_price_vs_cost": -0.996,
    "rank_corr_or_price_vs_net": 0.630,
    "rank_corr_or_price_vs_gross": 0.314,
    "within_class_net": {"index": 0.943, "metal": 0.286, "fx": 0.126},
    "reading": "the burden identity explains the cost side almost "
               "exactly and is arithmetic; the gross side is not "
               "explained by any structural variable in the panel",
}

FOMC = {"on_day": -0.15426, "on_day_t": -5.86, "on_day_n": 1213,
        "other_days": 0.01684, "other_t": 3.93, "other_n": 34367,
        "regime_cells": 30, "cells_positive": 25,
        "cells_significantly_negative": 1,
        "raw_p": 2.31e-09, "bonferroni_30": 6.94e-08,
        "day_shuffle_placebo_p": 0.0025,
        "day_shuffle_null_p95": 0.00209, "real_gain": 0.00533}

# The candidate, measured on the double holdout: fitted on one set of
# instruments in the early period, applied to DIFFERENT instruments in
# the late one.
MEASURED = {
    "all 28": {"inst": 28, "n": 22279, "mean": -0.00536, "t": -1.02,
               "p_payout": 0.3433, "null": 0.3962, "lift": -0.0530,
               "ruin": 0.640},
    "no FX": {"inst": 16, "n": 12258, "mean": 0.01341, "t": 1.92,
              "p_payout": 0.4998, "null": 0.3640, "lift": 0.1358,
              "ruin": 0.357},
    "no FOMC": {"inst": 28, "n": 21610, "mean": -0.00204, "t": -0.38,
                "p_payout": 0.3688, "null": 0.3902, "lift": -0.0215,
                "ruin": 0.612},
    "no FX, no FOMC": {"inst": 16, "n": 11885, "mean": 0.01804,
                       "t": 2.56, "p_payout": 0.5543, "null": 0.3405,
                       "lift": 0.2138, "ruin": 0.307,
                       "p_pass": 0.612, "p_withdraw_given_pass": 0.906,
                       "null_ruin": 0.488, "risk": 0.0025,
                       "median_days_to_pass": 46,
                       "median_days_to_payout": 55},
}

STABILITY = {
    "leave_one_instrument_range": (0.01475, 0.02021),
    "drops_turning_negative": 0, "instruments": 16,
    "worst_drop": {"instrument": "NAS100/USD", "mean": 0.01475,
                   "t": 2.02},
    "leave_one_year": {"2023": (0.01848, 2.42), "2024": (0.01404, 1.67),
                       "2025": (0.01779, 2.11), "2026": (0.02138, 2.65)},
}

# Ranking instruments by how well they did does not transfer. Third
# milestone running: P824's cheapest-21 spiked and died, P825's
# top-10% failed its placebo, and here the whole set-size curve is
# reported rather than a chosen point.
RANKED_CURVE = {4: 0.27, 6: -0.95, 8: -1.11, 10: -0.40, 12: -0.51,
                14: 0.43, 16: 0.96, 18: 1.09, 20: 0.60, 22: 1.35,
                24: -0.07, 26: -0.54, 28: -1.02}

PLACEBOS = {
    "universe": {"real": 0.01804, "draws": 24, "null_mean": -0.00107,
                 "null_p95": 0.01053, "p": 0.0400,
                 "caveat": "0.0400 is the RESOLUTION FLOOR at 24 "
                           "draws, (0+1)/(24+1): no draw beat the "
                           "real value, so the p cannot go lower "
                           "without more draws. The margin is the "
                           "better statistic -- +0.01804 against a "
                           "95th percentile of +0.01053"},
    "fomc_days": {"real_gain": 0.00533, "null_p95": 0.00209,
                  "p": 0.0025},
}


def deployable() -> dict:
    """Q10: what to trade tomorrow, and why."""
    return {
        "trade": list(TRADE),
        "exclude_instruments": list(FX),
        "exclude_days": list(EXCLUDE_DAYS),
        "why_exclude_fx":
            "its opening range is 15.0 bp of price against 46-75 bp "
            "for every other class, so it pays 0.02204 R of friction "
            "against 0.0086-0.0109; and its gross edge is -0.00245 at "
            "t -0.55 while every other class carries +0.011 to "
            "+0.027. Against index the deficit is 73% gross and 27% "
            "cost",
        "why_exclude_fomc":
            "an opening-range breakout taken at 09:30 on a day owned "
            "by a 14:00 announcement: -0.15426 R at t -5.86 on 1,213 "
            "trades, the only significantly negative cell of thirty, "
            "surviving Bonferroni over all of them at 7e-08",
        "measured":
            "the double holdout gives +0.01804 R at t +2.56 on 11,885 "
            "trades, P(payout) 55.43% against a 34.05% zero-edge null, "
            "P(ruin) 30.7% against 48.8%. This is the first result in "
            "the programme to clear t = 2 out of sample",
        "stability":
            "0 of 16 leave-one-instrument-out drops turn it negative "
            "(+0.01475 to +0.02021) and every leave-one-year-out stays "
            "positive (+0.01404 to +0.02138), three of four clearing "
            "t = 2",
        "what_was_NOT_used":
            "no instrument was selected for performance. Both cuts "
            "are structural -- an asset class and a calendar -- so "
            "there is no ranking to shrink and no set size to tune. "
            "P824's cheapest-21 and P825's top-10% both died because "
            "they were fitted; these are not",
    }
