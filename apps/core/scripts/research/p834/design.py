"""P834 — THE PRE-REGISTRATION. Written and committed before any result.

Why this file exists before the others
--------------------------------------
This milestone is a search. It asks where in the ORB family an edge
lives, across instruments, opening-range lengths and regimes, and a
search over hundreds of cells will always produce a best cell. The
only question that matters is whether that best cell is better than
the best cell a search over noise would have produced.

That comparison is only honest if the family is counted BEFORE the
results are seen. P827 learned this the hard way: a 311-state search
measured against a 62-state null gave p = 0.000 and was
anti-conservative; re-run against its own floor it gave p = 0.080.
So the grid, the splits, the cost model and the family size are fixed
here, in a file with no numbers from the data in it, and the runner is
not permitted to add a cell the count does not already include.

THE MISSION FORBIDS OPTIMISATION, AND THIS IS HOW THAT IS ENFORCED
------------------------------------------------------------------
Everything except the instrument, the opening-range length and the
regime partition is FROZEN at the incumbent's values. No stop
multiple is swept. No target is swept. No entry logic is chosen. No
feature is built. The runner has exactly three axes and they are the
three the brief names.

A ranked table is still produced, because the brief asks where the
edge is concentrated. But ranking is not selecting: the table is
reported whole, the best cell is compared against the family-wise
null, and no cell is called an edge unless it clears that bar on data
it was not chosen on.
"""

from __future__ import annotations

# ---------------------------------------------------------------- the rule
# Every value here is the incumbent's, carried unchanged from P815
# through P833. None is swept in this milestone.
RULE = {
    "entry": "immediate -- the first trade through the opening range "
             "edge, no confirmation, no retest",
    "entry_window": "from the end of the opening range to 15:55 "
                    "Eastern -- see AMENDMENT_1. The incumbent takes "
                    "a break whenever it happens",
    "stop": "1.5 x the opening range width",
    "target": "1.0 R",
    "time_exit": "15:55 Eastern",
    "intrabar": "conservative -- the entry bar's adverse extreme is "
                "charged and its favourable extreme is not credited, "
                "because a bar reports its high and low but not their "
                "order (P828)",
    "ambiguous_bar": "a bar touching both barriers is resolved by its "
                     "own close direction, which is the convention "
                     "P828 established the panel uses",
    "direction": "with the break. The against-the-break variant is "
                 "computed only as the sign-flip null, never as a "
                 "candidate",
}

# ------------------------------------------------------------- the grid
# AXIS 1 -- opening-range length, in minutes. The five the brief names.
# The 1-minute range needs 1-minute bars; the rest run on 5-minute
# bars. No cell mixes resolutions, and the 1-minute row is reported
# separately because its universe and its history are both shorter.
OR_MINUTES = (1, 5, 15, 30, 60)
OR_BARS_5M = {5: 1, 15: 3, 30: 6, 60: 12}
OR_BARS_1M = {1: 1}

# AXIS 2 -- the instrument. Three cached universes, no instrument
# added or dropped on the basis of its result.
#   panel : the 37-instrument five-minute cache, 2016-2026
#   etf   : the 15-instrument five-minute cache, 2008-2026
#   min1  : whatever has a one-minute cache, 2019-2026
# AXIS 3 -- the regime partition, Phase 3 only, and run on the pooled
# series rather than per instrument so it does not multiply the grid.
REGIMES = (
    "realised_volatility_pctile",
    "atr_pctile",
    "opening_range_width_pctile",
    "trend_strength_pctile",
    "overnight_gap_pctile",
    "day_of_week",
    "macro_event_day",
)
REGIME_BUCKETS = 5

# ------------------------------------------------------------ the splits
# Calendar boundaries, identical for every instrument so that no cell
# is split on its own data. Chosen to give the holdout the most recent
# years, because that is the period a deployment decision is about.
SPLITS = {
    "discovery": (None, "2020-12-31"),
    "validation": ("2021-01-01", "2023-12-31"),
    "holdout": ("2024-01-01", None),
}
SPLIT_RULE = ("a cell is ranked on DISCOVERY only. Validation is read "
              "once, to check the ranking transfers. Holdout is read "
              "once, at the end, and never used to choose anything")

# -------------------------------------------------------------- the cost
# P831 measured the effective spread on the one-second tape for 31
# instruments; P832 established that a resting stop order's entry cost
# IS the half-spread already inside that figure, so no separate entry
# slippage is charged; P833 measured the stop exit at 0.3107 bp per
# trade. Instruments with no measured spread are reported GROSS and
# flagged, never given a borrowed number.
COST = {
    "spread": "P831, measured per instrument on the one-second tape. "
              "31 of the 52 instruments have one",
    "entry_slippage": 0.0,
    "entry_note": "zero by construction. P832 showed the resting "
                  "stop's fill is the level plus half the spread, and "
                  "that half is already inside the round-trip spread "
                  "charge. P831 charged it twice",
    "stop_exit_bp_per_trade": 0.3107,
    "stop_exit_note": "P833, measured on 347 valid afternoon stop "
                      "exits. Assembled as P(stop) x E[cost|stop] + "
                      "P(time) x half-spread, not a per-exit mean "
                      "charged per trade",
    "unmeasured_instruments": "reported gross only. A cell whose "
                              "verdict depends on a borrowed spread "
                              "is not evidence",
}

# ------------------------------------------------------- the family size
# Counted here, before any cell is run. The runner asserts against it.
FAMILY = {
    "axis_1_or_lengths_on_5m": 4,
    "axis_1_or_lengths_on_1m": 1,
    "primary_note": "instruments x opening-range lengths. The exact "
                    "count depends on which instruments the cache "
                    "actually serves, so the runner records it and "
                    "the null is built over the same set -- never "
                    "over a smaller one",
    "regime_cells": len(REGIMES) * REGIME_BUCKETS,
    "why_it_must_be_counted_first": (
        "the maximum of n correlated t-statistics under the null grows "
        "with n. Testing a 233-cell search against a 35-cell null "
        "would flatter it by about half a t-unit, which is the whole "
        "distance between 'significant' and 'not' at these effect "
        "sizes"),
}

# ------------------------------------------------------------ the placebo
PLACEBO = {
    "primary": "correlation-preserving sign flip",
    "primary_detail": (
        "for each replicate, draw a random subset of SESSION DATES and "
        "reverse the trade direction on those dates for EVERY "
        "instrument and every cell at once. Under the null that a "
        "breakout carries no directional information, going with the "
        "break and going against it have the same expectancy, so the "
        "flipped family is a valid null. Flipping by date rather than "
        "by trade preserves the cross-instrument correlation that "
        "makes 52 instruments behave like far fewer -- P829 showed "
        "that destroying it inflates null t's and makes a real effect "
        "look like noise, and P827 showed that shuffling each series "
        "independently does the same in the other direction"),
    "statistic": "the MAXIMUM day-clustered t across the whole family "
                 "in each replicate. The real family's maximum is "
                 "compared against the 95th percentile of that",
    "pipeline": (
        "the second control runs the ENTIRE selection chain on flipped "
        "data: rank on discovery, carry the winner to validation, "
        "report it on holdout. P827 found that any session filter "
        "keeping a quarter of days inflates measured payout to about "
        "80% knowing nothing, so the chain itself has to be shown "
        "harmless before any holdout number means anything"),
    "replicates": 400,
}

# --------------------------------------------------------- the thresholds
# Declared now so the verdict cannot be chosen to fit the result.
DECISION = {
    "A": "No edge exists in ORB. No cell clears the family-wise null "
         "on holdout, and the pooled estimate is indistinguishable "
         "from zero",
    "B": "Small edge exists broadly. The pooled estimate is positive "
         "and clears its own test, but no individual cell stands out "
         "beyond the family-wise envelope",
    "C": "Strong edge exists only in specific instruments. One or "
         "more instrument cells clear the family-wise null and hold "
         "on holdout, and the effect is not shared by the rest",
    "D": "Strong edge exists only in specific regimes. A regime cell "
         "clears the family-wise null and holds on holdout",
    "E": "Strong edge exists only in specific ORB definitions. An "
         "opening-range length clears the family-wise null and holds "
         "on holdout, across instruments rather than within one",
}
BAR = {
    "family_wise": "the cell's discovery t must exceed the 95th "
                   "percentile of the null family maximum",
    "transfer": "the same cell must stay positive on validation AND "
                "on holdout, chosen on discovery alone",
    "economic": "net of measured friction where friction is measured. "
                "A gross-only survivor is reported as unverified",
    "honest_default": "A. The burden is on the data, and thirty-odd "
                      "searches in this programme have not met it",
}


# --------------------------------------------------------- amendments
# An amendment to a pre-registration is a confession, so it is
# recorded rather than applied silently.
AMENDMENT_1 = {
    "what": "the entry window was pre-registered as ending at 11:00 "
            "Eastern and is corrected to 15:55",
    "why": "that was wrong about the incumbent's own rule. P815's "
           "rule is named '30m/2R/11:00' and the 11:00 was read as an "
           "entry deadline. Checked against P822's stored panel, it "
           "is not: an 11:00 cutoff reproduces 21,145 trades and a "
           "15:55 cutoff reproduces 21,875, both agreeing with the "
           "panel on 99.76% of what they produce. The extra 730 "
           "trades are in the panel, so the incumbent takes a break "
           "whenever it happens",
    "what_was_seen_before_amending": (
        "trade counts and agreement rates only. No expectancy, no t, "
        "no result from any cell. The amendment is about what the "
        "incumbent IS, which is a fact about the rule rather than "
        "about the data"),
    "effect_on_the_family": "none. The entry deadline is not an axis "
                            "and is not swept; one value is replaced "
                            "by another",
    "the_alternative_rejected": (
        "running both deadlines as a fourth axis. That would double "
        "the family to buy a parameter the brief explicitly forbids "
        "optimising, so the incumbent's value is matched instead"),
}
