"""P903 — pre-registration of the forced-flow validation programme.

Committed BEFORE any measurement. No return, t-statistic or result of
any kind has been computed on any cell below. An amendment, if one is
ever needed, is appended as AMENDMENT_n with what had been seen at the
time, as P834 did, and is never applied silently.

These are TESTS OF PREDICTABILITY, not trading rules. A cell asks
whether a pre-defined predictor known at time t forecasts a
pre-defined return after t. No entry, stop, target or parameter is
chosen or searched.

Design lessons carried from P834, each of which changed an answer there:
  * no bar may both define the predictor and contribute to the target
    (the entry-bar look-ahead that produced the whole ORB ladder);
  * every conditioning bucket is a TRAILING percentile;
  * inference is clustered by session date, and a cell needs at least
    100 clusters (the guard P834 had to add after a 12-cluster cell set
    the family ceiling);
  * the family is counted before the run and includes every variant;
  * transfer alone is not evidence: P834's pipeline placebo made a
    noise winner "transfer" 23% of the time.
"""

from __future__ import annotations

# ------------------------------------------------------------- common
SPLITS = {
    "discovery": ("2008-01-01", "2016-12-31"),
    "validation": ("2017-01-01", "2020-12-31"),
    "holdout": ("2021-01-01", None),
}
SPLIT_RULE = ("cells are judged on discovery; validation and holdout are "
              "each read once, at the end, and never used to choose")

INSTRUMENTS = {
    "primary": ("ES.F", "NQ.F", "SPY", "QQQ", "IWM", "DIA"),
    "note": "IWM and DIA stand in for RTY and YM, which the vendor does "
            "not serve as futures (P817). ES.F and NQ.F 5-minute tape "
            "from 2008; ETFs 5-minute with volume from 2008",
    "transfer": ("US2000/USD", "US30/USD", "SPX500/USD", "NAS100/USD"),
    "transfer_note": "CFDs from 2016; read on validation and holdout "
                     "only; must show the primary sign",
    "negative_controls": ("GC.F", "SI.F", "GLD", "SLV", "TLT"),
    "negative_note": "markets where the forced participant is absent or "
                     "small; the mechanism predicts NO effect there",
    "resolution_check": ("ES.F 1-minute", "NQ.F 1-minute"),
    "resolution_note": "every primary ES/NQ cell is recomputed on the "
                       "1-minute tape (2016+); a sign change or a loss "
                       "of more than half the effect fails the cell",
}

# Session clock, Eastern time, regular trading hours. Early-close days
# are detected from the tape itself (last bar before 13:05) and every
# window is shifted to end at that day's close.
WINDOWS = {
    "day": ("09:30", "15:30"),          # predictor window for A1/B1
    "close": ("15:30", "16:00"),        # target window
    "pre_close": ("15:00", "15:30"),    # timing gradient
    "placebo_midday": ("11:30", "12:00"),
    "next_open": ("16:00", "10:00+1"),  # overnight + first half hour
}
SEPARATION = ("the predictor window ends at a bar boundary and the "
              "target window starts at that same boundary: the price "
              "at the boundary is the close of the last predictor bar, "
              "and no bar's high, low or close enters both")

NULL = {
    "method": "correlation-preserving date permutation: one random "
              "permutation of target dates, applied to every instrument "
              "at once, breaking the predictor-target link while "
              "keeping cross-instrument correlation",
    "replicates": 1000,
    "seed": 903,
    "statistic": "maximum day-clustered t in the PREDICTED direction "
                 "across the mechanism's primary family",
    "min_clusters": 100,
}

PIPELINE_PLACEBO = {
    "rule": "before ANY real-data cell is read, the full pass/fail "
            "chain below is run on 200 permuted datasets. If more than "
            "5% of them 'validate', the design is tightened and the "
            "change recorded as an amendment, BEFORE real data is read",
    "why": "P834's chain let noise transfer 23% of the time",
}

FRICTION = {
    "source": "P831 spread on the one-second tape; P833 stop-exit cost; "
              "the CLOSE-window spread is measured on P833's "
              "11:00-16:00 one-second tape before any cell is read",
    "hurdle": "the conditional mean return in the predicted direction, "
              "in basis points, over the cell's pre-registered "
              "'strong signal' subset, must exceed one measured round "
              "trip, and remain positive at twice that cost",
}

PASS = (
    "1. a primary cell clears the 95th percentile of its mechanism "
    "family's null maximum on DISCOVERY",
    "2. the same cell has the predicted sign with t >= 1 on VALIDATION "
    "and the predicted sign on HOLDOUT",
    "3. at least two of the mechanism's discriminating predictions hold "
    "(one-sided p < 0.05 each, pre-registered direction)",
    "4. every negative control and placebo window shows no effect "
    "(t < 2 in the predicted direction)",
    "5. the friction hurdle is met",
    "6. the transfer instruments show the predicted sign",
    "7. the 1-minute resolution check holds for ES/NQ",
)

GLOBAL_FAMILY = ("a claim that 'a forced-flow edge exists' must also "
                 "clear the 95th percentile of the null maximum over "
                 "ALL mechanisms' primary cells together (counted "
                 "below), not only its own family's")

# ----------------------------------------------------------- mechanisms
MECHANISMS = {
    "A1": {
        "name": "Leveraged & inverse ETF rebalancing",
        "primary": "slope of r(close window) on r(day window), per "
                   "instrument, predicted > 0",
        "cells": 6,
        "strong_signal_subset": "top two trailing quintiles of |r(day)|",
        "predictions": {
            "P1_dose": "E[r(close) x sign(r(day))] rises monotonically "
                       "across trailing quintiles of |r(day)| "
                       "(one pre-registered linear-trend test)",
            "P2_cross_index": "slope(NQ, QQQ) > slope(ES, SPY): the "
                              "Nasdaq-100 LETF complex is largest "
                              "relative to its index (to be confirmed "
                              "with acquired AUM before reading)",
            "P3_timing": "slope(close) > slope(pre_close) > 0 = "
                         "slope(placebo_midday); and the close window's "
                         "share of daily ETF volume rises with |r(day)|",
            "P4_half_day": "on early-close days the effect moves to the "
                           "final 30 minutes before 13:00 (informational: "
                           "~55 days, below the cluster guard)",
            "P5_era": "slope larger in 2017+ than in 2008-2009, when "
                      "3x funds were new; with AUM data, slope rises "
                      "with Sum L(L-1) x AUM",
            "P6_pressure": "the close-window move partly reverses by "
                           "10:00 next day (price pressure, not "
                           "information)",
        },
        "negative_controls": "GC, SI, GLD, SLV, TLT: slope not > 0",
        "datasets_needed": "owned for P1, P3, P4, P6; LETF daily shares "
                           "outstanding x NAV (public, issuer sites) for "
                           "P2 confirmation and P5's AUM form",
    },
    "B1": {
        "name": "Dealer gamma hedging (0DTE folded in as a regime)",
        "primary": "the A1 slope, split by option-cycle position and by "
                   "move sign; predictions are CONTRASTS",
        "cells": 6,
        "cells_detail": "{S&P complex (ES, SPY), Nasdaq complex (NQ, "
                        "QQQ)} x {P1, P2, P3}",
        "predictions": {
            "P1_cycle": "slope lower in the 5 sessions BEFORE monthly "
                        "expiry (dealers long gamma, pinning) than in "
                        "the 5 AFTER. LETF flow predicts no difference",
            "P2_asymmetry": "slope larger when r(day) < 0 than when "
                            "> 0 (dealers short downside gamma). LETF "
                            "flow predicts symmetry",
            "P3_0dte": "the S&P complex's slope changes after 2022-05-11 "
                       "(daily SPX expiries) while GC's does not "
                       "(informational: ~4 years)",
            "P4_oi": "with purchased open-interest data, slope rises "
                     "with estimated dealer short gamma (deferred)",
        },
        "negative_controls": "GC, SI (no index-option gamma)",
        "datasets_needed": "calendar computable from dates (3rd Friday); "
                           "CBOE open interest for P4 only (paid)",
    },
    "D1": {
        "name": "Volatility-control fund rebalancing",
        "primary": "slope of r(close window) and of r(full day) on the "
                   "standardised change in 20-day realised volatility "
                   "known at the PRIOR close, predicted < 0",
        "cells": 6,
        "strong_signal_subset": "top trailing quintile of |dsigma|",
        "predictions": {
            "P1_dose": "monotone in trailing quintiles of |dsigma|",
            "P2_incremental": "dsigma predicts r(close) with r(day) held "
                              "fixed (partial slope): separates D1 from A1",
            "P3_era": "stronger 2015+ than 2008-2014 (reported growth "
                      "of vol-control assets; informational)",
            "P4_persistence": "the effect continues over the next 2-5 "
                              "sessions (smoothing windows)",
        },
        "negative_controls": "GC, SI, TLT",
        "datasets_needed": "owned",
    },
    "H2": {
        "name": "Month-end liquidity demand",
        "primary": "mean return over (a) the last 4 sessions before the "
                   "final trading day of the month, predicted < 0, and "
                   "(b) the final day through the 3rd session of the "
                   "next month, predicted > 0; clusters are months",
        "cells": 12,
        "cells_detail": "6 instruments x 2 windows",
        "predictions": {
            "P1_quarter": "both effects larger at quarter- and year-ends",
            "P2_close": "the pre-month-end weakness concentrates in the "
                        "close window",
            "P3_control": "absent in GC and SI",
        },
        "negative_controls": "GC, SI",
        "datasets_needed": "owned",
        "amendment_rule": "the windows above are this registration's; "
                          "if Etula et al.'s published window differs "
                          "it is recorded as AMENDMENT before reading",
    },
    "I1": {
        "name": "Option-expiration effects",
        "primary": "(a) intraday realised range on monthly-expiry Friday "
                   "and the Thursday before, vs the same weekdays of "
                   "non-expiry weeks, predicted LOWER (pinning); "
                   "(b) expiry-week return, predicted > 0",
        "cells": 12,
        "cells_detail": "6 instruments x 2",
        "predictions": {
            "P1_quarterly": "pinning stronger at quarterly witching",
            "P2_control": "absent in GC and SI",
        },
        "negative_controls": "GC, SI",
        "datasets_needed": "owned (calendar from dates)",
    },
    "F1": {
        "name": "CTA trend-following flows",
        "primary": "next-session return in the direction of the net "
                   "number of the 20/50/100/200-day moving-average "
                   "signals that flipped at the prior close, "
                   "predicted > 0",
        "cells": 6,
        "predictions": {
            "P1_dose": "larger when more signals flip together",
            "P2_transfer": "same sign in GC and SI (CTAs trade them: a "
                           "TRANSFER test here, not a negative control)",
        },
        "negative_controls": "date-shifted signal flips (placebo)",
        "datasets_needed": "owned",
    },
    "H1": {
        "name": "Balanced-fund rebalancing",
        "primary": "SPY minus TLT return over the final 5 sessions of the "
                   "month against the month-to-date SPY minus TLT return "
                   "at 5 sessions before month-end, predicted < 0",
        "cells": 2,
        "cells_detail": "{SPY-TLT, QQQ-TLT}; the quarterly version is "
                        "informational (72 quarters < 100 clusters)",
        "predictions": {"P1_quarter": "stronger at quarter-ends"},
        "negative_controls": "GLD-TLT (no policy weight)",
        "datasets_needed": "owned",
    },
    "G1": {
        "name": "Index reconstitution",
        "primary": "INFORMATIONAL ONLY: close-window volume share on "
                   "Russell reconstitution and S&P quarterly rebalance "
                   "days. About 18 Russell events exist, far below the "
                   "100-cluster guard; no pass/fail claim can be made",
        "cells": 0,
        "datasets_needed": "owned (rule-based dates)",
    },
    "E1": {
        "name": "Risk-parity rebalancing",
        "primary": "INFORMATIONAL ONLY: below the research-value cut",
        "cells": 0,
    },
}

GLOBAL_FAMILY_SIZE = sum(m["cells"] for m in MECHANISMS.values())
ORDER = ("A1", "B1", "D1", "H2", "I1", "F1", "H1")
EXECUTION_NOTE = ("A1, B1 and D1 share one target and one harness, and "
                  "are run as ONE study so that P2 of B1 and P2 of D1 "
                  "can separate their mechanisms from A1's")
