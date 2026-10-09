"""P911 Phase 3 — hypothesis register and pre-data scoring.

Six candidates, scored on nine criteria (0-3 each) BEFORE any return was
computed on any data. Scores are judgement against the inherited
evidence (00) and the data audit (01); the weights are equal and fixed.
At most three, of distinct mechanisms, go to the first batch.
Writes docs/evidence/p911/02-hypothesis-register.json.
"""

# ruff: noqa: C408
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p911" / "02-hypothesis-register.json"
CRITERIA = ("data", "precision", "independence", "falsifiable", "execution",
            "cost_burden", "flat_by_close", "validation", "info_if_fails")

C = [
    dict(id="H1_OPEN_DRIFT", family="1/2 opening price discovery -> intraday continuation",
         rationale="P808 measured +5.3 bp of drift from 09:35 to the close in the direction of the first 5-minute bar (t 2.99, 12/17 horizons Bonferroni) without entry-bar reuse; under-reaction to the opening auction's information",
         phenomenon="sign of the first 5 minutes' mid return predicts the sign of the 09:35->15:55 return",
         signal="d = sign(mid close of bar 4 - mid open of bar 0)",
         entry="market at the open of bar 5 (09:35 ET / 09:05 Berlin), ask for long, bid for short",
         stop="protective, 0.5 x D20 from the fill (D20 = mean mid high-low range of the 20 prior valid sessions)",
         exit="stop, else market at the open of the bar 5 minutes before the close", max_hold="one session",
         risk="R = |fill - stop| = 0.5 x D20", holding_cost="none (flat before the close); spread once per round trip",
         null="E[net R] <= 0", stat="pooled mean net R per trade, date-clustered one-sided t; month-block bootstrap CI",
         mee="+0.02 R per trade (P907 minimum useful target)",
         confounders="market beta (more up days than down), volatility regime, era decay (P904)",
         controls="day-shifted direction; random direction (1,000 Rademacher draws); placebo clock 12:30-12:35",
         fails_if="validation/holdout mean <= 0, or placebo clock / random direction comparable",
         scores=dict(data=3, precision=3, independence=2, falsifiable=3, execution=3, cost_burden=3,
                     flat_by_close=3, validation=3, info_if_fails=3)),
    dict(id="H2_EXT_REVERT", family="3/4 mean reversion after extreme, volatility-scaled displacement",
         rationale="liquidity-provision story: large morning moves overshoot; P808's continuation predicts the opposite, so this is a discriminating test (untested family MR_ID, P907)",
         phenomenon="after a 90-minute move >= 1.5 x its own 20-session mean size, price retraces toward the open",
         signal="x = mid close bar 89 - mid open bar 0; fire if |x| >= 1.5 x M20 (mean |x| of the 20 prior sessions); d = -sign(x)",
         entry="market at the open of bar 90 (11:00 ET / 10:30 Berlin)",
         stop="0.5 x D20 from the fill", exit="limit at the session's opening mid (full retrace), stop, or time exit 5 min before close",
         max_hold="one session", risk="R = 0.5 x D20", holding_cost="none; spread on entry and on stop/time exits",
         null="E[net R] <= 0", stat="as H1", mee="+0.02 R",
         confounders="volatility clustering (big-move days are high-vol days), trend days",
         controls="day-shifted direction; random direction with mirrored target",
         fails_if="mean <= 0 in validation/holdout or random direction comparable",
         scores=dict(data=3, precision=3, independence=2, falsifiable=3, execution=3, cost_burden=2,
                     flat_by_close=3, validation=2, info_if_fails=3)),
    dict(id="H3_PD_REJECT", family="5 failed breakout / liquidity rejection of the prior session's extreme",
         rationale="breaks of a widely watched level that fail quickly are fade-able (stop-run exhaustion is a STORY; OHLC cannot show participants, so only the price pattern is tested)",
         phenomenon="a break of the prior session's high (low) between 10:00 and 13:00 that closes back inside within 30 minutes is followed by movement away from the level",
         signal="armed if bar 30 opens inside the prior range; break = first bar with mid high > PDH (mid low < PDL); reject = first bar within 30 bars after the break whose mid close is back inside; both sides in one bar = no trade",
         entry="market at the open of the bar after the reject bar",
         stop="session mid extreme so far + 0.10 x D20 beyond it", exit="stop or time exit 5 min before close",
         max_hold="one session", risk="R = |fill - stop|", holding_cost="none",
         null="E[net R] <= 0", stat="as H1", mee="+0.02 R",
         confounders="range days vs trend days; prior-day range size",
         controls="placebo levels from two sessions earlier (day-shift); random direction with mirrored stop",
         fails_if="mean <= 0 in validation/holdout or controls comparable",
         scores=dict(data=3, precision=3, independence=3, falsifiable=3, execution=2, cost_burden=2,
                     flat_by_close=3, validation=2, info_if_fails=2)),
    dict(id="H4_GAP_FADE", family="3 overnight gap fade",
         rationale="opening gaps overshoot in thin overnight liquidity",
         phenomenon="gap from prior close to 09:30 open retraces intraday",
         signal="gap >= 0.5 x D20 -> fade at 09:35", entry="09:35 market", stop="gap size beyond entry",
         exit="prior close (limit) or time", max_hold="one session", risk="gap size", holding_cost="none",
         null="E[net R] <= 0", stat="as H1", mee="+0.02 R", confounders="P812: gap mornings CONCENTRATE ORB continuation",
         controls="day shift", fails_if="-",
         scores=dict(data=2, precision=3, independence=1, falsifiable=3, execution=3, cost_burden=2,
                     flat_by_close=3, validation=1, info_if_fails=1),
         not_selected="same mechanism family as H2 (mean reversion), and P812's gap-morning ORB results already speak to gap days; few qualifying sessions (low power); CFD 'overnight gap' on Dukascopy is a quote-feed artefact of the 23h session, not an exchange gap"),
    dict(id="H5_EU_US_SPILL", family="6 session transition (Europe -> US)",
         rationale="GER40 morning direction predicts the US open",
         phenomenon="sign(GER40 09:00-15:25 Berlin) predicts US500 09:30-10:30 ET",
         signal="cross-instrument", entry="09:30 ET", stop="0.5 x D20", exit="10:30 ET",
         max_hold="1 hour", risk="0.5 x D20", holding_cost="none", null="E[net R] <= 0", stat="as H1", mee="+0.02 R",
         confounders="overlap of sessions (15:30-17:30 Berlin overlaps the US open)", controls="day shift",
         fails_if="-",
         scores=dict(data=2, precision=2, independence=2, falsifiable=3, execution=3, cost_burden=1,
                     flat_by_close=3, validation=2, info_if_fails=1),
         not_selected="P827 found zero cross-market features with information on 13 sources (category B evidence against); 1-hour hold makes spread a large share of R"),
    dict(id="H6_ROUND_NUMBERS", family="5 support/resistance at round numbers",
         rationale="order clustering at round levels", phenomenon="reversals at x00 levels",
         signal="touch of a 100-point level", entry="-", stop="-", exit="-", max_hold="minutes",
         risk="-", holding_cost="-", null="-", stat="-", mee="+0.02 R", confounders="-", controls="-", fails_if="-",
         scores=dict(data=2, precision=1, independence=2, falsifiable=2, execution=1, cost_burden=0,
                     flat_by_close=3, validation=1, info_if_fails=1),
         not_selected="P907 ERV 0.001; minute-scale holds make spread dominate; level choice is a free parameter"),
]


def score(c):
    return sum(c["scores"][k] for k in CRITERIA)


def main():
    for c in C:
        c["total"] = score(c)
    ranked = sorted(C, key=score, reverse=True)
    selected = [c["id"] for c in ranked[:3]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"criteria": CRITERIA, "scale": "0-3 each, equal weight",
                               "candidates": C, "selected": selected}, indent=1))
    for c in ranked:
        print(c["id"], c["total"])
    print("selected", selected)


if __name__ == "__main__":
    main()
