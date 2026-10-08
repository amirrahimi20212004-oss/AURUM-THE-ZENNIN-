"""P834 Phases 3 to 8 — regimes, concentration, stability, placebo,
capital acquisition, and the forced ranking.

Everything below is computed on the EVIDENCE-GRADE population: the 15,
30 and 60-minute ranges on the five-minute tape plus the five-minute
range re-measured on the one-minute tape, for the instruments whose
spread P831 measured on the one-second tape. 365,987 trades across
4,696 sessions and 31 instruments.

The population's own expectancy is the first number that matters:

    +0.00140 R per trade, day-clustered t +0.36, design effect 8.69

A session can carry up to 124 correlated trades here -- 31 instruments
times four range lengths -- so the design effect is far above the 3.15
this programme measured on a sixteen-instrument panel and the 3.47
P830 measured on ETFs. Ignoring it would turn t +0.36 into t +1.07,
which is still nothing, but the habit is what matters.
"""

from __future__ import annotations

POPULATION = {
    "trades": 365987, "sessions": 4696, "instruments": 31,
    "net_r": 0.00140, "clustered_t": 0.36, "design_effect": 8.69,
    "se": 0.00384,
    "what_it_means": "the ORB family as a whole has no measurable "
                     "expectancy once friction is charged and the "
                     "resolution artefact is removed",
}

# ------------------------------------------------------------- Phase 3
REGIMES = {
    "available": 6, "unavailable": 1,
    "unavailable_detail": "macro_event_day. P804 established that "
                          "Aurum holds no event calendar -- the "
                          "vault's economics datasets carry release "
                          "VALUES, not a per-instrument release "
                          "calendar -- and inventing the dates would "
                          "be fabrication. Reported unavailable, never "
                          "as absent of effect",
    "percentiles_are_trailing": (
        "every bucket is the rank of today's value among the "
        "instrument's previous 250 sessions, never a full-sample "
        "percentile. A full-sample percentile is a label that can only "
        "be computed after the fact being used to choose trades, which "
        "is the same mistake the two resolution controls had just "
        "finished removing"),
    "buckets": {
        "realised_volatility": ((0, 0.01294, 1.98), (1, 0.00274, 0.43),
                                (2, -0.00642, -0.97), (3, -0.01207, -1.70),
                                (4, 0.00144, 0.18)),
        "atr": ((0, 0.00833, 1.29), (1, 0.00184, 0.28),
                (2, -0.00731, -1.08), (3, -0.00258, -0.34),
                (4, -0.00035, -0.04)),
        "opening_range_width": ((0, 0.00102, 0.17), (1, 0.00421, 0.75),
                                (2, -0.00420, -0.75), (3, 0.00924, 1.51),
                                (4, -0.00675, -0.89)),
        "trend_strength": ((0, 0.01059, 1.59), (1, -0.00274, -0.43),
                           (2, 0.00700, 1.12), (3, -0.01139, -1.81),
                           (4, -0.00086, -0.12)),
        "overnight_gap": ((0, -0.02071, -3.07), (1, -0.00433, -0.68),
                          (2, 0.00267, 0.42), (3, 0.00361, 0.54),
                          (4, 0.02102, 2.69)),
        "day_of_week": ((0, 0.00156, 0.18), (1, 0.01121, 1.33),
                        (2, -0.02456, -2.86), (3, -0.00150, -0.17),
                        (4, 0.01729, 2.02)),
    },
    "the_only_monotone_one": (
        "the overnight gap. Smallest quintile -0.02071 R at t -3.07, "
        "largest +0.02102 R at t +2.69, and the three middle buckets "
        "ordered in between. A 0.042 R spread across the partition, "
        "which is thirty times the population's own expectancy"),
    "the_built_in_placebo": (
        "day of week. Wednesday reads -0.02456 R at t -2.86 and Friday "
        "+0.01729 R at t +2.02, on a partition with no mechanism "
        "anyone would defend. It is the calibration for every other "
        "regime cell here: a five-bucket split of this population "
        "produces t's near 3 for free, and the overnight-gap pattern "
        "is only slightly stronger than the weekday one"),
    "none_clears": "the best regime cell in the whole family is the "
                   "largest overnight-gap quintile at t +2.24, against "
                   "a family-wise ceiling of +3.06. No regime cell "
                   "clears",
}

# ------------------------------------------------------------- Phase 4
CONCENTRATION = {
    "sessions": 4696,
    "total_sum_r": -2.21,
    "note_on_shares": (
        "the sum of session means is -2.21 R, so a 'share of the "
        "total' would be a ratio to approximately zero and would read "
        "as -10,478%. The sums are reported instead"),
    "by_session": {
        0.01: {"days": 47, "top_sum": 34.60, "rest_sum": -36.81,
               "rest_mean": -0.00792},
        0.05: {"days": 235, "top_sum": 137.21, "rest_sum": -139.42,
               "rest_mean": -0.03125},
        0.10: {"days": 470, "top_sum": 231.39, "rest_sum": -233.60,
               "rest_mean": -0.05528},
        0.20: {"days": 939, "top_sum": 364.12, "rest_sum": -366.33,
               "rest_mean": -0.09751},
        0.50: {"days": 2348, "top_sum": 499.46, "rest_sum": -501.66,
               "rest_mean": -0.21366},
    },
    "reading": "the best 10% of sessions make +231 R and the other 90% "
               "lose -234 R. That is not a concentrated edge, it is a "
               "symmetric distribution with no centre: the top decile "
               "and the rest cancel to within 1% of each other at "
               "every cut",
    "by_instrument_best": (("SOXL", 0.03356, 3.17),
                           ("US2000/USD", 0.03371, 3.11),
                           ("XAU/USD", 0.02724, 2.69),
                           ("XPT/USD", 0.02403, 2.20),
                           ("GDX", 0.01340, 1.71)),
    "by_instrument_worst": (("SPY", -0.03446, -3.89),
                            ("SLV", -0.01601, -1.95),
                            ("SI.F", -0.01830, -1.77),
                            ("ES.F", -0.01708, -1.51),
                            ("QQQ", -0.00986, -1.17)),
    "the_symmetry_that_settles_it": (
        "SPY's -3.89 is more extreme than SOXL's +3.17. With 31 "
        "instruments and no edge anywhere, the extremes of the "
        "distribution are what you see, and the worst is further from "
        "zero than the best"),
    "cumulative_selection": {
        1: (0.03371, 3.11, 0.00057, 0.15),
        2: (0.03364, 4.08, -0.00027, -0.07),
        3: (0.03129, 4.85, -0.00113, -0.29),
        5: (0.02673, 4.67, -0.00236, -0.62),
        10: (0.01873, 4.00, -0.00536, -1.36),
    },
    "cumulative_reading": "picking the best k instruments IN SAMPLE "
                          "gives t +4.85 at k=3 while the other 28 sit "
                          "at t -0.29. That is the signature of "
                          "selection, not of concentration: the "
                          "complement does not merely fail to share "
                          "the effect, it goes slightly negative, "
                          "which is what happens when a fixed total is "
                          "split by rank",
}

# ------------------------------------------------------------- Phase 5
STABILITY = {
    "years_positive": 9, "years_total": 19,
    "by_year": ((2008, 0.03665, 1.76), (2009, -0.02092, -1.05),
                (2010, 0.01322, 0.68), (2011, -0.00925, -0.49),
                (2012, 0.00054, 0.03), (2013, -0.00585, -0.32),
                (2014, -0.00633, -0.37), (2015, -0.01719, -0.94),
                (2016, -0.00685, -0.40), (2017, -0.01862, -1.29),
                (2018, -0.00728, -0.45), (2019, 0.01805, 1.17),
                (2020, 0.00190, 0.12), (2021, 0.00771, 0.60),
                (2022, 0.02052, 1.18), (2023, 0.00768, 0.56),
                (2024, -0.00028, -0.02), (2025, 0.01183, 0.86),
                (2026, -0.02194, -1.34)),
    "reading": "nine of nineteen years positive, no year reaching "
               "|t| = 2, and the most recent year the second-worst in "
               "the sample. A coin flip with a 19-year run length",
    "soxl_30_median_stop_bp": 481.14,
    "soxl_30_stop_rank": "1 of 43, widest in the study",
    "soxl_30_trades_per_year": ((2010, 31), (2011, 129), (2012, 59),
                                (2013, 12), (2014, 14), (2015, 63),
                                (2016, 104), (2017, 99), (2018, 195),
                                (2019, 217), (2020, 229), (2021, 246),
                                (2022, 249), (2023, 245), (2024, 242),
                                (2025, 240), (2026, 174)),
    "soxl_30_years_positive": 14, "soxl_30_years": 17,
    "soxl_30_by_year": ((2010, 0.06630, 0.61), (2011, 0.04986, 0.80),
                        (2012, 0.28156, 3.32), (2013, 0.12143, 0.77),
                        (2014, 0.11712, 0.62), (2015, -0.06716, -0.68),
                        (2016, 0.07934, 1.21), (2017, 0.22089, 3.74),
                        (2018, 0.06916, 1.39), (2019, 0.02666, 0.66),
                        (2020, 0.01214, 0.26), (2021, 0.02281, 0.56),
                        (2022, 0.04119, 0.94), (2023, -0.01044, -0.24),
                        (2024, 0.05594, 1.33), (2025, 0.02578, 0.63),
                        (2026, -0.04365, -0.98)),
    "soxl_reading": (
        "fourteen of seventeen years positive is the best temporal "
        "record anything in this programme has produced. It is also "
        "front-loaded: 2012 (+0.282) and 2017 (+0.221) carry two "
        "t-statistics above 3 on 59 and 99 trades, and the four years "
        "2023-2026 average +0.0069 R. The early years are the thin "
        "ones -- 2013 has twelve trades and 2014 fourteen -- because "
        "SOXL's five-minute tape is sparse before 2018"),
}

# ------------------------------------------------------------- Phase 6
PLACEBO = {
    "null": "exact Rademacher sign flip by session date, every "
            "instrument and every cell flipped together, 400 "
            "replicates",
    "family": "223 cells -- the 193 the grid ran plus the 30 regime "
              "buckets that could be built. Not the 113 that came out "
              "evidence-grade: narrowing the family after seeing the "
              "results would lower the ceiling in the direction that "
              "flatters the finding",
    "guard_that_had_to_be_added": (
        "the minimum cell size was written as 10 TRADES and has to be "
        "100 CLUSTERS. Fourteen weekend session dates exist in the "
        "cache, all EUR/CHF or USD/CHF, carrying 22 trades between "
        "them, so a six-bucket day-of-week partition contained a cell "
        "with twelve clusters. Flipping twelve days moves a "
        "twelve-cluster mean a very long way: that one cell returned "
        "t +5.483 in 23% of replicates and was setting the entire "
        "family-wise ceiling by itself. Under day-clustered inference "
        "the cluster count IS the sample size, and the guard has to be "
        "on clusters"),
    "one_sided": {
        "null_median": 2.18, "null_p95": 3.22, "null_max": 4.46,
        "real_max": 3.811, "real_max_cell": "SOXL/60",
        "p": 0.0050,
        "second_seed_p95": 3.055,
        "clears": ("SOXL/60 at t +3.811", "US2000/USD/1 at t +3.246"),
    },
    "two_sided": {
        "null_median": 5.92, "null_p95": 7.29, "null_max": 8.76,
        "real_max_abs": 5.288, "real_cell": "EUR/CHF/60", "p": 0.8055,
        "why_it_matters": (
            "the mirror fact makes a reliably NEGATIVE cell a reliably "
            "positive one traded the other way, so the family's real "
            "extreme is EUR/CHF at a sixty-minute range losing 5.3 "
            "t-units gross. It does not clear: p 0.81"),
        "why_the_null_is_so_much_wider": (
            "friction does not flip. A cell's mean is +/-R minus cost, "
            "so when the flip makes the gross return strongly negative "
            "the cost adds to it and the negative tail reaches much "
            "further than the positive one. The one-sided test is "
            "where the power is, which is why the pre-registration "
            "chose it, and the two-sided figure is reported so the "
            "asymmetry is visible rather than hidden"),
    },
    "pipeline": {
        "replicates": 400,
        "transferred": 92,
        "share": 0.230,
        "winner_holdout_median_r": -0.00211,
        "winner_holdout_p95_r": 0.05313,
        "winner_discovery_t_median": 2.228,
        "winner_discovery_t_p95": 3.228,
        "reading": (
            "the selection chain alone -- rank on discovery, carry the "
            "winner to validation, report it on holdout -- produces a "
            "winner positive on BOTH later splits in 23.0% of "
            "replicates on data with no edge in it. 'It transferred' "
            "is therefore worth about 2 bits, not the comfort it "
            "reads as. P827's finding that any filter keeping a "
            "quarter of days inflates measured payout to 80% knowing "
            "nothing has its exact analogue here"),
    },
}

# ------------------------------------------------------------- Phase 7
CAPITAL = {
    "deployability": {
        "SOXL": "NOT DEPLOYABLE. A 3x leveraged US equity ETF. P816 "
                "established that none of the seven target prop firms "
                "trade US equity ETFs, and P817's probed universe does "
                "not contain it. The strongest cell in the study "
                "cannot be traded at any firm this programme is aiming "
                "at",
        "US2000/USD": "DEPLOYABLE. A CFD at the FX/CFD firms, 2.50 bp "
                      "round turn at retail",
    },
    "frontier": {
        "SOXL/60": {"sessions": 2409, "mean_r": 0.04061,
                    "trades_per_year": 142,
                    "rows": ((0.005, 0.185, 0.017, 0.168, 0.001),
                             (0.010, 0.642, 0.221, 0.421, 0.080),
                             (0.020, 0.694, 0.402, 0.292, 0.301),
                             (0.040, 0.584, 0.408, 0.176, 0.416),
                             (0.080, 0.404, 0.323, 0.081, 0.596),
                             (0.160, 0.446, 0.392, 0.054, 0.554))},
        "SOXL/30": {"sessions": 2548, "mean_r": 0.03987,
                    "trades_per_year": 150,
                    "rows": ((0.005, 0.269, 0.056, 0.214, 0.013),
                             (0.010, 0.644, 0.309, 0.335, 0.203),
                             (0.020, 0.601, 0.391, 0.210, 0.399),
                             (0.040, 0.512, 0.404, 0.108, 0.488),
                             (0.080, 0.361, 0.305, 0.057, 0.639),
                             (0.160, 0.460, 0.427, 0.033, 0.540))},
        "US2000/USD/30": {"sessions": 2645, "mean_r": 0.03937,
                          "trades_per_year": 240,
                          "rows": ((0.005, 0.279, 0.090, 0.189, 0.028),
                                   (0.010, 0.629, 0.354, 0.274, 0.274),
                                   (0.020, 0.566, 0.418, 0.148, 0.434),
                                   (0.040, 0.510, 0.436, 0.074, 0.490),
                                   (0.080, 0.347, 0.318, 0.029, 0.653),
                                   (0.160, 0.479, 0.436, 0.044, 0.521))},
    },
    "columns": ("risk per trade", "pass rate", "zero-drift null",
                "lift", "breach rate"),
    "reading": (
        "conditional on the edge being real, one instrument at 1% risk "
        "buys a funded account: US2000/USD/30 passes 62.9% of the time "
        "against a 35.4% zero-drift null, a lift of +0.274. The "
        "condition is the whole problem. The cell's own t is +2.80 "
        "against a family-wise ceiling of +3.06, and the pipeline "
        "placebo says the transfer that makes it look safe happens by "
        "chance 23% of the time"),
    "the_null_is_the_point": (
        "every one of these frontiers has a zero-drift null between "
        "0.22 and 0.44 at the risk levels that matter. P825's finding "
        "holds: a driftless series clears a symmetric 10%/10% "
        "challenge a third of the time, so a 63% pass rate is a "
        "28-point lift and not a 63-point one"),
}

# ------------------------------------------------------------- Phase 8
VERDICT = {
    "choice": "A",
    "statement": "No edge exists in ORB that this study can defend. No "
                 "cell clears the family-wise null AND holds on "
                 "holdout, and the pooled estimate is "
                 "indistinguishable from zero at +0.00140 R, t +0.36",
    "how_each_option_fared": {
        "A -- no edge": "CHOSEN. The pooled estimate is +0.00140 R at "
                        "t +0.36. One cell clears the family-wise null "
                        "and its holdout is negative; one cell holds "
                        "on holdout and does not clear the null. "
                        "Neither has both, which is what the "
                        "pre-registered bar required",
        "B -- small broad edge": "REJECTED. The pooled estimate does "
                                 "not clear its own test. t +0.36 on "
                                 "365,987 trades over 4,696 sessions",
        "C -- specific instruments": (
            "REJECTED, and it is the closest call. SOXL/60 clears the "
            "one-sided family-wise null at p 0.005 and fails transfer "
            "on a -0.00276 R holdout. SOXL/30 transfers (+0.018 "
            "validation, +0.018 holdout) and misses the ceiling by "
            "0.02 t-units. Neither meets both halves of the bar, the "
            "transfer half is worth 23% under the null, and SOXL "
            "cannot be traded at any target firm"),
        "D -- specific regimes": "REJECTED. The best regime cell is "
                                 "the largest overnight-gap quintile "
                                 "at t +2.24 against a ceiling of "
                                 "+3.06, and the day-of-week placebo "
                                 "reaches |t| 2.86 on a partition with "
                                 "no mechanism",
        "E -- specific ORB definitions": (
            "REJECTED, and it was the leading hypothesis before the "
            "controls. The ladder read +0.036 R at a one-minute range "
            "falling to +0.005 at sixty; after the resolution and "
            "one-second controls it reads +0.009, -0.002, -0.001, "
            "+0.003, +0.005. Flat"),
    },
    "where_the_strongest_evidence_is": (
        "SOXL -- the 3x leveraged semiconductor ETF -- at a thirty to "
        "sixty-minute opening range. It is the only place in the "
        "family where a cell clears the family-wise null (t +3.811 at "
        "sixty minutes, p 0.005), the only place with fourteen "
        "positive years out of seventeen, and it holds +0.040 R net of "
        "measured friction on 2,400 to 2,550 trades. That is the "
        "honest answer to the question as asked.\n\n"
        "It is also not an edge this programme can use, for three "
        "reasons that are independent of each other. SOXL cannot be "
        "traded at any of the seven target firms, so even a real edge "
        "there buys no capital. Its sixty-minute cell fails the "
        "pre-registered transfer bar and its thirty-minute cell fails "
        "the pre-registered significance bar, so whichever one is "
        "named, the other half of the test rejects it. And its "
        "temporal record is front-loaded onto two thin early years -- "
        "2012 on 59 trades and 2017 on 99 -- in a tape that is sparse "
        "before 2018, while 2023 to 2026 average +0.0069 R.\n\n"
        "A 3x leveraged ETF is also exactly where a breakout rule "
        "should look best for a reason that has nothing to do with an "
        "edge: it triples the underlying's moves, so its opening range "
        "is three times as wide, its stop is three times as wide in "
        "basis points, and by P820's burden identity it pays one third "
        "the friction per basis point of spread. SOXL's median stop is "
        "the widest in the study. The cell that looks best is the cell "
        "that pays least to play"),
    "where_orb_fails": (
        "everywhere a mechanism would predict it should work. The "
        "index futures the firms actually fund -- ES.F at t -1.51 and "
        "NQ.F at +0.84 -- and the index ETF the literature was written "
        "about, SPY at t -3.89, the most extreme cell in the "
        "evidence-grade population in either direction. The FX cells "
        "lose gross before any friction: EUR/CHF at a sixty-minute "
        "range is t -5.288"),
    "what_would_change_this": (
        "one thing, and it is cheap. SOXL's five-minute tape is sparse "
        "before 2018 and the two years carrying its result are 2012 "
        "and 2017. A dense tape for SOXL and its siblings (TQQQ, SOXS, "
        "SPXL, UPRO) over 2010-2018 would either put the fourteen "
        "positive years on a real footing or show them to be an "
        "artefact of a thin tape, and that is the only measurement in "
        "this study whose result is not already determined"),
}

RECURRING_FAILURE_MODE = {
    "sighting": 9,
    "where": "the entry bar, used to CHOOSE the trade direction and to "
             "SCORE the trade",
    "cost": "the entire Phase 2 ladder. +0.034 R at a five-minute "
            "range on five-minute bars, +0.027 R at a one-minute "
            "range on one-minute bars",
    "prior_sightings": "four in P819, one in P820, three in P821, one "
                       "each in P822 and P826, once in P827's targets, "
                       "once in P831's cost model",
    "why_it_survived_this_long": (
        "P828's tie-break convention was built to be CONSERVATIVE and "
        "is, on the exit: `evaluate` checks the stop before the "
        "target, so an ambiguous exit bar resolves as a loss. Nobody "
        "checked the entry, where the same convention resolves an "
        "ambiguous bar by the bar's CLOSE -- and a close is the end of "
        "the bar, not its start. The audit stopped one step short of "
        "where the leak was because the first step found conservatism"),
}
