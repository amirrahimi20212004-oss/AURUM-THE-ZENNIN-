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
        "raw_p": 2.3e-09, "bonferroni_30": 7e-08}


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
        "what_was_NOT_used":
            "no instrument was selected for performance. Both cuts "
            "are structural -- an asset class and a calendar -- so "
            "there is no ranking to shrink and no set size to tune. "
            "P824's cheapest-21 and P825's top-10% both died because "
            "they were fitted; these are not",
    }
