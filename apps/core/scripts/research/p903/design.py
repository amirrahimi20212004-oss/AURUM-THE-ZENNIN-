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


# --------------------------------------------------------- amendments
# AMENDMENT_1, committed in P904 BEFORE any cell, null, placebo or
# statistic was computed. What had been seen when it was written:
# session counts, start dates, bar counts per session, and the
# structure of P833's stored files. No return of any kind.
AMENDMENT_1 = {
    "seen_before_writing": (
        "per-instrument session counts and first/last dates; that every "
        "session has exactly 78 five-minute bars; that four known "
        "half-days are absent from the tape; that P833's pm.pkl holds "
        "per-trade results, not raw seconds. No return was computed"),
    "defects": {
        "D1_false_data_fact": (
            "P903 stated ES.F and NQ.F 5-minute tape runs from 2008. It "
            "runs from 2016-05-31 (ES) and 2016-06-08 (NQ); GC.F and "
            "SI.F also start in 2016. Consequence, NOT a change: the ES "
            "and NQ cells keep their registered place in the family but "
            "have about 150 discovery sessions (above the 100-cluster "
            "guard), so in practice SPY and QQQ carry the S&P and "
            "Nasdaq exposures on discovery, and ES/NQ are judged mainly "
            "on validation, holdout and the 1-minute resolution check. "
            "GC and SI negative controls likewise exist only from 2016"),
        "D2_half_days_absent": (
            "the tape loader drops early-close sessions entirely (every "
            "session has 78 bars; known half-days are absent). The "
            "registered half-day detection rule cannot fire and A1's P4 "
            "(informational) cannot be computed. P4 is withdrawn; "
            "month-end and expiry calendars are built on the sessions "
            "present"),
        "D3_B1_uncomputable_cells": (
            "B1 registered 6 cells = {S&P, Nasdaq} x {P1, P2, P3}, but "
            "P3 (post-2022-05-11 regime change) has no discovery data "
            "and is unsigned. Cells that cannot be computed on the split "
            "they are judged on are removed: B1 = 4 cells (P1, P2 x two "
            "complexes); P3 is reported on holdout as informational. "
            "GLOBAL FAMILY 50 -> 48"),
        "D4_D1_two_targets": (
            "D1 registered two targets but 6 cells. The primary target "
            "is the CLOSE WINDOW, consistent with the joint close-window "
            "study; the full-day target is informational"),
        "D5_drift_in_calendar_cells": (
            "H2 (a)/(b) and I1 (b) were registered as absolute mean "
            "returns predicted < 0 or > 0. The equity premium biases an "
            "absolute mean upward, which helps the '> 0' cells pass the "
            "'t >= 1 on validation' criterion with no flow at all. Every "
            "calendar cell is therefore the EXCESS of the event-window "
            "return over the unconditional mean of the same-length window "
            "across all sessions of the same split -- which is exactly "
            "what the registered date-permutation null already tests. F1 "
            "becomes the slope (with intercept) of next-session return on "
            "net flips, for the same reason"),
        "D6_shared_price_in_P6": (
            "A1's P6 (next-morning reversal) regressed r(16:00 -> 10:00 "
            "next) on r(15:30 -> 16:00). Both use the 16:00 price, so "
            "bid-ask bounce alone produces a negative relation. P6 now "
            "uses r(15:30 -> 15:55) against r(16:00 -> 10:00 next): no "
            "shared price"),
        "D7_prediction_sample": (
            "the sample on which discriminating predictions, negative "
            "controls and dose-response are judged was not stated. They "
            "are evaluated ONCE on the full sample, after the discovery "
            "family-wise test; transfer stays on validation + holdout as "
            "registered"),
        "D8_close_window_spread": (
            "the registered close-window spread was to come from P833's "
            "11:00-16:00 one-second tape, which P833 did not retain. It "
            "is re-fetched for 15:25-16:00 on the 40 most recent "
            "sessions for every primary, control and transfer instrument "
            "and measured with P831's Roll estimator, before any cell is "
            "read. Instruments the vendor cannot serve fall back to "
            "P831's opening-window spread, which is conservative"),
        "D9_letf_aum": (
            "LETF shares outstanding were not acquired. A1's P2 is "
            "tested as the registered ordinal (Nasdaq > S&P); the AUM "
            "form of P5 is deferred; the era form of P5 stands"),
        "D10_H1_cannot_pass": (
            "H1 has one discriminating prediction and criterion 3 needs "
            "two, so H1 cannot validate by construction. Recorded, not "
            "changed: it makes the test stricter, not looser"),
        "D11_placebo_scope": (
            "the pipeline placebo cannot permute the 1-minute resolution "
            "check meaningfully and omits it, which makes the placebo's "
            "false-validation rate an UPPER bound"),
    },
    "clarifications": {
        "expiry": "monthly expiry = third Friday; if absent from the "
                  "tape, the last session before it. B1 'before' = the 5 "
                  "sessions ending on expiry day; 'after' = the next 5",
        "dsigma": "sigma20(t) = sd of the 20 close-to-close log returns "
                  "ending at close t; dsigma known at close t-1 = "
                  "sigma20(t-1) - sigma20(t-2), standardised by the sd of "
                  "dsigma over the previous 250 sessions (>= 60 needed)",
        "f1_flips": "signal_k(t) = sign(C_t - MA_k(t)), k in 20/50/100/"
                    "200; net(t-1) = sum of signal_k(t-1) over the k that "
                    "flipped at t-1; target = ln(C_t / C_t-1)",
        "h2_windows": "(a) close T-5 -> close T-1, T = last session of "
                      "the month; (b) close T-1 -> close of the 3rd "
                      "session of the next month. Etula et al.'s window "
                      "was NOT checked against the paper; the registered "
                      "windows are kept",
        "friction_subsets": "B1: the subset where momentum is predicted "
                            "stronger (down days for P2, after-expiry "
                            "for P1); calendar mechanisms: all events",
    },
    "unchanged": "splits, instruments, windows, null construction, "
                 "replicates, seed, cluster guard, pass criteria, "
                 "pipeline-placebo rule, friction hurdle",
}
MECHANISMS["B1"]["cells"] = 4
GLOBAL_FAMILY_SIZE = sum(m["cells"] for m in MECHANISMS.values())
