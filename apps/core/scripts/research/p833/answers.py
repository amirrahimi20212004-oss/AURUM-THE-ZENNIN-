"""P833 — STOP EXIT REALITY AUDIT. Does realistic stop execution matter?

THE ANSWER
----------
No. Verdict B. The measured stop-exit cost is 0.3107 bp per trade,
which leaves P831's panel at +0.00946 R (t +1.31). The entire
plausible range of stop-execution assumptions spans 0.00493 R --
17% of the statistical band of 0.02822 R, down from 78% before this
milestone. The quantity P832 ranked as the widest closable uncertainty
is now the narrowest thing in the audit.

The direction of the correction matters: P832's working figure was
wrong PESSIMISTICALLY. Its raw visible 1.5467 bp put the panel at
-0.00950 R; the measured figure puts it at +0.00946 R. The sign flips
back to positive.

WHAT THE HOLE WAS
-----------------
The one-second window P831 and P832 worked in ends at 11:00; the rule
can hold until 15:55. 1,724 of 2,007 trades -- 85.9% -- cross that
boundary still open, so every stop-slippage figure the programme had
quoted rested on the fast 14%. This milestone fetched 11:00-16:00 for
1,726 instrument-days and measured 347 valid afternoon stop exits
against the 132 P832 could see.

TWO DEFECTS FOUND IN THE RAW MEASUREMENT
----------------------------------------
Neither was anticipated and both had to be handled before any number
could stand.

**A bad print.** GC.F on 2026-04-14 shows a one-second open of
4536.00 against a previous close of 4861.70 -- gold falling 6.7% in a
second. Its own five-minute session that day ranged 4803 to 4870, so
4536 sits 556 bp below the session low. Gold never traded there. That
single observation carried a 526 bp gap and a 6.55 R cost, and it
alone moved the mean gap across 348 exits from 0.43 bp to 1.94 bp.
The validity rule is independent of the thing being measured: a print
outside its own day's five-minute range is a vendor error.

**Sparsity, and a confound that could not be resolved.** The vendor
stores only seconds that printed. Median density across these days is
75% of the window, but 33% are under 50% and 13% under 25%. On a
sparse day two CONSECUTIVE STORED seconds can be minutes apart, so a
multi-minute move is read as a one-second gap -- and the ten largest
gaps sat on days with a median of 3,935 stored seconds against an
overall median of 13,533.

The obvious fix is to restrict to dense days, which takes the cost
from 0.7546 to 0.3114 bp per stop. But sparse days are ALSO more
volatile: their median five-minute session range is 177.5 bp against
130.0 bp on dense days. Thin tape and violent day are confounded, and
within instruments the cells are one to three observations and point
both ways. So the dense restriction cannot be shown to de-bias rather
than to select calm days, and **the conservative all-valid figure is
the headline** while the dense one is the optimistic end of the band.
The two differ by 0.00137 R, so the question is methodologically real
and economically almost irrelevant.
"""

from __future__ import annotations

# ---------------------------------------------------------- Phase 1
COVERAGE = {
    "morning_window_ends": "11:00 Eastern",
    "rule_holds_until": "15:55 Eastern",
    "crossing_1100_still_open": 1724, "of": 2007, "share": 0.859,
    "instrument_days_fetched": 1726, "empty": 2, "failed": 1,
    "usable_exits": 1725,
    "afternoon_stop_exits": 347,
    "what_p832_could_see": 132,
    "method": "the tape was streamed and discarded -- each day "
              "fetched, walked, reduced to the crossing second and "
              "its neighbours, and dropped. Disk use did not move",
}

# ---------------------------------------------------------- Phase 2
EXIT_MIX = {"stop": 0.201, "target": 0.205, "time": 0.591,
            "note": "over the 1,720 trades still open at 11:00. Three "
                    "in five never reach either barrier and exit on "
                    "the clock, which is why the time-exit half-spread "
                    "is a larger term than the stop gap"}

GAP = {
    "gap_bp": {"mean": 0.4337, "median": -0.0000, "p75": 0.2611,
               "p95": 1.9470, "p99": 5.0943},
    "gap_plus_half_spread_bp": {"mean": 0.7546, "median": 0.2856,
                                "p75": 0.6666, "p95": 2.7543,
                                "p99": 6.3769},
    "total_cost_r": {"mean": 0.0082, "median": 0.0037, "p75": 0.0076,
                     "p95": 0.0264, "p99": 0.0529},
    "to_extreme_r": {"mean": 0.0185, "median": 0.0092, "p95": 0.0680,
                     "p99": 0.1713},
    "traded_through": {"share": 0.625, "mean_gap_bp": 0.0000},
    "gapped_through": {"share": 0.375, "mean_gap_bp": 1.1575},
    "reading": "in five cases of eight price was available AT the "
               "stop level and the gap is exactly zero -- what those "
               "exits pay is the spread and nothing else. The mean is "
               "carried entirely by the three in eight that gap, and "
               "even there it is 1.16 bp",
}

# ---------------------------------------------------------- Phase 3
CONDITIONING = {
    "by_opening_range": "flat. Gap 0.17 to 0.62 bp across quintiles "
                        "with no ordering, and cost in R between "
                        "0.0059 and 0.0125",
    "by_time_of_exit": "flat. 0.32 to 0.45 bp across thirds -- which "
                       "is the opposite of what the morning window "
                       "showed, where P832 measured +3.491 bp in the "
                       "earliest third against +0.337 in the latest. "
                       "The steep decay was a feature of the first "
                       "ninety minutes, not of the day",
    "by_instrument": {
        "NQ.F": {"n": 30, "gap_bp": 0.0000, "cost_r": 0.00218,
                 "gapped": 0.000},
        "ES.F": {"n": 37, "gap_bp": 0.0140, "cost_r": 0.00379,
                 "gapped": 0.054},
        "GC.F": {"n": 43, "gap_bp": 0.0859, "cost_r": 0.00440,
                 "gapped": 0.140},
        "SI.F": {"n": 35, "gap_bp": 0.1138, "cost_r": 0.00617,
                 "gapped": 0.171},
        "XAG/USD": {"n": 16, "gap_bp": 0.2147, "cost_r": 0.00429,
                    "gapped": 0.375},
        "NAS100/USD": {"n": 18, "gap_bp": 0.2724, "cost_r": 0.00535,
                       "gapped": 0.833},
        "US30/USD": {"n": 13, "gap_bp": 0.2895, "cost_r": 0.00744,
                     "gapped": 0.538},
        "SPX500/USD": {"n": 19, "gap_bp": 0.3135, "cost_r": 0.00863,
                       "gapped": 0.737},
        "XPT/USD": {"n": 17, "gap_bp": 0.4485, "cost_r": 0.00627,
                    "gapped": 0.412},
        "XCU/USD": {"n": 19, "gap_bp": 0.4727, "cost_r": 0.01131,
                    "gapped": 0.737},
        "WTICO/USD": {"n": 27, "gap_bp": 0.5715, "cost_r": 0.00778,
                      "gapped": 0.296},
        "US2000/USD": {"n": 18, "gap_bp": 0.7828, "cost_r": 0.01015,
                       "gapped": 0.556},
        "XAU/USD": {"n": 18, "gap_bp": 1.4055, "cost_r": 0.02294,
                    "gapped": 0.500},
        "BCO/USD": {"n": 18, "gap_bp": 1.4088, "cost_r": 0.01172,
                    "gapped": 0.722},
        "XPD/USD": {"n": 19, "gap_bp": 1.4443, "cost_r": 0.02449,
                    "gapped": 0.684},
    },
    "the_one_real_gradient": (
        "liquidity, and it is clean. NQ.F never gaps -- 0 of 30 "
        "exits -- ES.F gaps 5.4% of the time and GC.F 14%. The CFDs "
        "gap on 30% to 83% of exits. The four CME futures are the "
        "four cheapest instruments to exit and the twelve CFDs the "
        "dearest, which is the ordering a book-depth story predicts "
        "and the opposite of what the entry-side spread ordering "
        "showed"),
}

# ---------------------------------------------------------- Phase 4
CHARGING = {
    "p_stop_given_open_at_1100": 0.2017,
    "per_stop_exit_r": 0.00818,
    "per_trade_r": 0.00165,
    "over_charge_factor": 4.96,
    "what_p823_did": "P823 measured 0.00122 R over 143 stop EXITS "
                     "and the cost model charged it to every TRADE",
    "correct_form": "P(stop) x E[cost | stop] + P(time) x half-spread "
                    "+ P(target) x 0, because a target is a limit "
                    "order and crosses no spread",
    "assembled_bp_per_trade": 0.3107,
}

PANEL = {
    "basis": "P831's full deployable panel, 36,862 trades, 2,654 "
             "sessions, measured spreads, CME commission, "
             "resting-stop entry",
    "models": {
        "P823's 0.0520, charged to every trade":
            {"bp": 0.0520, "net": 0.01342, "t": 1.86, "p": 0.0622},
        "P831's selection-corrected 0.6388":
            {"bp": 0.6388, "net": 0.00442, "t": 0.61, "p": 0.5388},
        "P832's raw visible 1.5467":
            {"bp": 1.5467, "net": -0.00950, "t": -1.32, "p": 0.1872},
        "P833 measured, bad print included":
            {"bp": 0.6154, "net": 0.00478, "t": 0.66, "p": 0.5064},
        "P833 MEASURED (headline)":
            {"bp": 0.3107, "net": 0.00946, "t": 1.31, "p": 0.1890},
        "P833 measured, dense days only":
            {"bp": 0.2214, "net": 0.01083, "t": 1.50, "p": 0.1326},
        "zero": {"bp": 0.0, "net": 0.01422, "t": 1.98, "p": 0.0482},
    },
}

# ---------------------------------------------------------- Phase 5
SCENARIOS = {
    "best": {"bp_per_trade": 0.2214, "net": 0.01083, "t": 1.50,
             "p": 0.1326, "lift": 0.155,
             "why": "restricted to days dense enough that consecutive "
                    "stored seconds are plausibly adjacent. "
                    "Optimistic because that restriction may be "
                    "selecting calm days rather than removing holes"},
    "most_likely": {"bp_per_trade": 0.3107, "net": 0.00946, "t": 1.31,
                    "p": 0.1890, "lift": 0.135,
                    "why": "the first executable price plus the exit "
                           "half-spread, on every valid print, with "
                           "one vendor error excluded"},
    "worst": {"bp_per_trade": 0.5429, "net": 0.00590, "t": 0.82,
              "p": 0.4129, "lift": 0.085,
              "why": "the adverse extreme of the crossing second on "
                     "every valid exit -- the worst price printed "
                     "while the order was live"},
    "all_positive": True,
}

BANDS = {
    "p832_before_r": 0.02199,
    "measurement_error_r": 0.00107,
    "density_confound_r": 0.00137,
    "fill_model_choice_r": 0.00493,
    "statistical_r": 0.02822,
    "share_of_statistical_before": 0.779,
    "share_of_statistical_now": 0.175,
    "reading": "the stop-exit band fell from 78% of the statistical "
               "band to 17%. The success criterion asked for it below "
               "statistical uncertainty and it is below it by a "
               "factor of six",
}

VERDICT = {
    "decision": "B",
    "statement": (
        "Realistic stop execution has negligible impact. Measured at "
        "0.3107 bp per trade it costs 0.00476 R against a zero-cost "
        "exit, leaving the panel at +0.00946 R (t +1.31). Every "
        "scenario from the optimistic to the pessimistic end stays "
        "positive, and the whole span is 0.00493 R -- a sixth of the "
        "statistical band."),
    "answer": (
        "**No** -- and it changes it in the opposite "
        "direction from the one P832 feared. P832's working figure of "
        "1.5467 bp put the panel at -0.00950 R; the measured 0.3107 "
        "bp puts it at +0.00946 R. The sign flips back to positive. "
        "What does not change is significance: t +1.31, p 0.189. The "
        "edge survives realistic execution on every axis now measured "
        "and remains indistinguishable from zero."),
    "what_this_closes": (
        "three milestones named stop-exit slippage as the binding "
        "unmeasured quantity. It is now measured on 347 valid exits "
        "rather than 132 selected ones, its band is 17% of the "
        "statistical band, and it is no longer the place to look"),
    "what_remains": (
        "statistical power, exactly where P830 put it. The edge under "
        "the best execution the programme can demonstrate is "
        "+0.01083 R at t +1.50; under the honest central case "
        "+0.00946 R at t +1.31. P830 measured the minimum detectable "
        "effect at 80% power as +0.01763 R -- larger than the edge -- "
        "and the sessions needed at about a century. No execution "
        "work can move that"),
}
