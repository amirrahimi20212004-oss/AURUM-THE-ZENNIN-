"""P831 — ECONOMIC REALITY AUDIT. What survives realistic execution.

THE QUESTION
------------
P830 asked whether the edge exists and answered "probably, at about
three quarters of a basis point of R, and we cannot prove it this
decade". It ended by naming the one thing that would move the answer
without a century of data:

    "measure the effective spread on the one-second tape for the
     instruments actually traded, not six of them"

That is what this milestone did first, before any analysis. The
vendor serves one-second candles for every instrument in the
deployable universe, and the fetch took about ninety minutes.

WHAT THE FETCH FOUND FIRST, BEFORE ANY SPREAD WAS MEASURED
----------------------------------------------------------
The friction baseline was worse documented than P830 believed.
Rebuilding each trade's stop width from the five-minute tape -- so
that the assumed spread is not on both sides of its own sensitivity
test -- lets the spread actually used in P822's panel be recovered
exactly. It is 0.33120 bp for ALL TWENTY-EIGHT instruments, to five
decimal places, including the four whose spreads P820 measured
directly on the one-second tape. SI.F measures 1.1962 bp and is
charged 0.3312.

So the standing description -- "measured for six instruments, assumed
for twenty-two" -- was wrong in the direction that flatters the
result. The panel's friction was assumed for twenty-eight of
twenty-eight, and the six measurements were never carried into it.

THE RECURRING FAILURE MODE, SEVENTH SIGHTING
--------------------------------------------
P819 found a quantity on both sides of a comparison four times, P820
once, P821 three times, P822 once, P826 once, and P827 once in its
targets. Here the inversion was avoided rather than committed: had
the stop width been recovered from `_spread_r` by dividing out the
assumed spread, every cost sensitivity below would have had the
assumption in both numerator and denominator, and the cost axis would
have been uninformative by construction. Rebuilding the width from
the tape costs one script and removes the problem entirely.

WHAT THE INCUMBENT ACTUALLY CHARGES
-----------------------------------
    spread            0.3312 bp   assumed, 28 of 28 instruments
    entry slippage    0.1734 bp   measured, 1,150 trades, 6 instruments
    stop slippage     0.0520 bp   measured, 143 exits, 6 instruments
    ---------------------------------------------------------------
    total             0.5566 bp of price

And the edge's own tolerance, which depends on no cost assumption
whatsoever because it is gross divided by burden:

    total friction that zeroes the deployable panel   1.6834 bp

So there are 1.127 basis points of headroom, and the whole question
of this milestone is whether the unmeasured instruments fit inside
it.
"""

from __future__ import annotations

# ---------------------------------------------------------------- Phase 1
# Every friction component, with the grade it has earned. MEASURED
# means measured on the instrument it is charged to. PARTIALLY
# MEASURED means measured somewhere in the universe and extrapolated.
# ASSUMED means a number with no measurement behind it. UNAVAILABLE
# means the data cannot support it at all and no proxy is offered.
INVENTORY = {
    "effective_spread": {
        "grade": "MEASURED",
        "thin": "NATGAS/USD is the only instrument whose estimate "
                "rests on fewer than forty sessions -- six, because "
                "it prints too sparsely for the window filter. "
                "Dropping it moves the panel from +0.01121 to "
                "+0.01164 R at measured spreads and from -0.00840 to "
                "-0.00831 R at the most likely friction, so no "
                "conclusion here depends on it",
        "method": "Roll's estimator on one-second closes, "
                  "non-overlapping five-minute windows, median across "
                  "windows then across sessions",
        "coverage": "31 of 31 deployable instruments (16 panel, 15 ETF)",
        "was": "ASSUMED for 28 of 28 panel instruments at 0.3312 bp",
        "limit": "the vendor's sub-minute archive starts 2025-09 for "
                 "CME futures, 2026-03 for index CFDs and 2026-04/05 "
                 "for commodity CFDs and every ETF, so between 101 "
                 "and 257 sessions per instrument. The spread is a "
                 "near-constant property of an instrument and this is "
                 "ample for it; it is NOT ample for establishing how "
                 "the spread behaved in 2016",
    },
    "quoted_spread": {
        "grade": "UNAVAILABLE",
        "why": "the vendor serves candles, not quotes. A quoted "
               "spread needs a book and no proxy for one is offered",
    },
    "realized_spread": {
        "grade": "UNAVAILABLE",
        "why": "needs the quote midpoint some interval AFTER the "
               "trade. Without quotes it cannot be separated from the "
               "effective spread at all",
    },
    "price_impact": {
        "grade": "UNAVAILABLE",
        "why": "same reason, and additionally defined against order "
               "size, which the tape does not carry",
    },
    "entry_slippage": {
        "grade": "MEASURED",
        "value_bp": 0.8652,
        "was": "0.1734 bp, from P823's one-second LATENCY model on "
               "1,150 trades across six instruments",
        "method": "the signed distance from the trigger level to the "
                  "crossing second's close -- what a stop-triggered "
                  "market order actually faces, rather than what one "
                  "second of delay costs",
        "coverage": "2,074 crossings, 16 instruments, 99.7% of the "
                    "trades inside the one-second window",
        "finding": "5.0x the charge, and entirely outside P823's "
                   "bootstrap of [0.0993, 0.2424] bp. The median is "
                   "+0.2702 bp and the mean is +0.8652, because the "
                   "cost lives in a tail whose 99th percentile is "
                   "10.3 bp. 25.3% of crossings are favourable",
        "limit": "measured on the recent archive only, so this is "
                 "the slippage of 2026. Unlike the spread there is no "
                 "five-minute proxy whose bias cancels, so no "
                 "statement is made about 2016",
    },
    "stop_slippage": {
        "grade": "PARTIALLY MEASURED",
        "value_bp": 0.6388,
        "was": "0.0520 bp, from P823's 143 exits",
        "raw_visible_bp": 1.5467,
        "method": "the same signed gap, at the level the trade's own "
                  "risk implies, then corrected for selection",
        "coverage": "136 visible crossings, but only 128 of 513 "
                    "stop-outs fall inside the one-second window",
        "selection": "the window ends at 11:00 and the rule can hold "
                     "to 15:55, so only early stops are visible -- "
                     "and an early stop is a stop in a fast market. "
                     "Slippage collapses with the clock: +3.491 bp in "
                     "the earliest visible third, +0.839 in the "
                     "middle, +0.337 in the latest. The invisible "
                     "majority are weighted at the latest third, "
                     "giving 0.6388 bp against a raw visible 1.5467",
        "bootstrap_r": (-0.00656, 0.00948),
        "limit": "THE INTERVAL CROSSES ZERO. 4.9% of stops fill at "
                 "their level, 38.5% worse, 56.6% better, and the "
                 "cost lives in a thin tail whose 99th percentile is "
                 "+0.17808 R. Leave-one-instrument-out swings it from "
                 "-0.00224 to +0.00598. This is evidence that P822's "
                 "0.01013 was wrong, not evidence that 0.00122 is "
                 "right",
    },
    "opening_spread": {
        "grade": "MEASURED",
        "finding": "the spread falls monotonically from the bell into "
                   "11:00 on every instrument measured. The strategy "
                   "enters at 10:00 or later and therefore pays the "
                   "narrow end, not the wide one",
    },
    "volatility_dependence": {
        "grade": "MEASURED",
        "finding": "busy sessions carry spreads 1.03x to 1.59x wider "
                   "than quiet ones, split at each instrument's own "
                   "median opening-range width. But the opening range "
                   "itself roughly doubles, and the stop is 1.5x the "
                   "range, so the burden falls faster than the spread "
                   "rises: a constant-spread model UNDER-charges busy "
                   "sessions and OVER-charges quiet ones",
    },
    "commission": {
        "grade": "ASSUMED",
        "value": 0.0,
        "why": "no commission is charged anywhere in the programme. "
               "On CFDs that is usually right, the cost being in the "
               "spread. On the four CME futures it is wrong: at $4 "
               "per round-trip contract the fee is 0.074 bp (NQ.F) "
               "to 0.118 bp (SI.F) of price, which is 7% to 10% of "
               "the headroom -- real, confined to four of sixteen "
               "instruments, and smaller than it looks because a "
               "futures stop is wide",
        "per_instrument_bp": {"ES.F": 0.1102, "NQ.F": 0.0739,
                              "GC.F": 0.0897, "SI.F": 0.1175},
    },
    "financing": {
        "grade": "ASSUMED",
        "value": 0.0,
        "why": "every position opens after 09:30 and closes by 11:00, "
               "so no position is held overnight and no financing "
               "accrues. This one is safe",
    },
    "queue_position": {"grade": "UNAVAILABLE", "why": "defined over a book"},
    "market_impact": {"grade": "UNAVAILABLE", "why": "defined over a book"},
}

# ---------------------------------------------------------------- Phase 5
# Sizing is not an estimate. A real account buys whole contracts, and
# below some account size the correct position is smaller than the
# smallest purchasable one. Prices and stop widths are each
# instrument's last 250 sessions, so this is deployability now.
SIZING = {
    "convention": "2% of the account risked across the whole day's "
                  "portfolio, split equally over the sixteen "
                  "instruments, which is where the challenge frontier "
                  "peaks. CFD granularity is taken as one unit of the "
                  "underlying, which is OANDA's minimum; a prop firm "
                  "quoting MT5 lots has a coarser one and this figure "
                  "is then optimistic",
    "at_100k": {"sizeable": 10, "of": 16,
                "blocked": ("ES.F", "GC.F", "NAS100/USD", "NQ.F",
                            "SI.F", "US30/USD")},
    "by_account": {25_000: 8, 50_000: 10, 100_000: 10,
                   200_000: 11, 400_000: 12},
    "minimum_account_for_full_universe_usd": None,
    "worst_offenders": {"NQ.F": 4_083_000, "SI.F": 4_320_000,
                        "GC.F": 2_808_000, "ES.F": 1_545_000,
                        "US30/USD": 297_660, "NAS100/USD": 192_000},
    "micro_contracts": {
        "MES": 154_500, "MGC": 280_800, "MNQ": 408_300, "SIL": 864_000,
        "note": "the micros cut the requirement tenfold and change "
                "the picture for two of the four: MES and MGC come "
                "within reach of a large funded account, MNQ needs "
                "$408k and SIL $864k",
    },
    "reading": "at a $100k account ten of sixteen instruments can "
               "be sized at all, and the four CME futures need "
               "between $1.5M and $4.3M at full contract size. Two "
               "of those four become reachable through micros. The "
               "twelve CFDs are deployable, and eleven of them "
               "carried a spread that had never been measured until "
               "this milestone",
}

# ---------------------------------------------------------------- Phase 7
# The fill convention, quantified rather than worried about.
FILL_CONVENTION = {
    "conservative_entry_bar": 0.01445,
    "optimistic_entry_bar": 0.01488,
    "worth": 0.00044, "t": 2.06, "sessions": 2654,
    "share_of_net_edge": 0.030,
    "reading": "the incumbent is already built on the conservative "
               "convention, and here the convention is worth 3% of "
               "the edge rather than the 160% P828 found for a "
               "half-R target. A 1.0R target with a 1.5x stop is "
               "rarely resolved inside the entry bar either way, so "
               "this axis is small AND already handled",
}

# The design effect, measured on this panel rather than borrowed.
CLUSTERING = {
    "trades": 36862, "sessions": 2654,
    "trade_level": {"mean": 0.01702, "sd": 0.7785, "se": 0.00406,
                    "t": 4.20},
    "clustered": {"mean": 0.01445, "se": 0.00720, "t": 2.01},
    "design_effect": 3.15, "se_inflation": 1.78,
    "effective_n": 11695,
    "note": "P830 measured 3.47 on fifteen ETFs; 3.15 here on sixteen "
            "panel instruments. The two agree, and both say a "
            "trade-level t is overstated by about 1.8x",
}
