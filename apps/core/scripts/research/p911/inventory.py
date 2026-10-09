"""P911 Phase 1 — the inherited evidence inventory, as data.

Every row cites the committed artifact it rests on (paths are checked to
exist by tests/test_p911_intraday.py). Categories:
    A never tested            B tested correctly and failed
    C invalidated by implementation/data errors
    D passed discovery, failed independent validation
    E promising but incomplete     F independently validated net profit
No row is F. Writes docs/evidence/p911/00-inherited-evidence-audit.json.
"""

# ruff: noqa: C408
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence"
OUT = EV / "p911" / "00-inherited-evidence-audit.json"
LSE = ("London Strategic Edge 'Vault' (api.londonstrategicedge.com), 5-min / "
       "1-min / 1-s candles; tapes cached in a session scratchpad and not "
       "committed; NOT reachable in the P911 session (no API key, cache gone)")

H = [
    dict(id="ORB5", name="Opening-range breakout, 5-minute (Zarattini & Aziz 2023)",
         category="B", mechanism="opening-auction imbalance continues (P818: displacing the 09:30 anchor destroys it)",
         rule="long/short on the 09:30-09:35 bar's direction, enter 09:35 open, stop at the bar's opposite extreme, target 10R, exit at the close",
         sample="15 US equity ETFs 2008-2026 (58,459 trades); 28-52 instruments incl. futures, CFDs, FX 2016-2026",
         dataset=LSE, splits="P812-P813: discovery to 2021, holdout 2022-2026; P822-P834: double holdout (unseen instruments x unseen periods)",
         result="replicated gross in P804; P810: stable but smaller than cost; P834 final evidence-grade +0.00140 R, day-clustered t +0.36 (365,987 trades)",
         costs="measured effective spread (1-s tape), stop slippage (P833), commission",
         defects="P834: 1-bar opening ranges used the entry bar twice (bar-resolution look-ahead, ninth sighting); P819: session-loader leak since P816; P818: one-cent stop floor removed 8 of 12 FX pairs",
         multiplicity="P818 9,450-cell grid; P828 1,936 rules; P834 236 cells, family-wise null used",
         controls="sign-flip placebo; P834 pipeline placebo: 23% of 400 null replicates 'transfer'",
         transfer="P817: replicates on futures/CFDs at market opens; FX no edge",
         reason="P834 verdict A: no defensible edge after look-ahead correction; best cells each fail one half of the registered test",
         artifacts=["docs/evidence/p804/00-orb-validation.md", "docs/evidence/p810/00-durability.md",
                    "docs/evidence/p834/00-orb-localisation.md", "docs/evidence/p834/p834_atlas.json"],
         code=["apps/core/scripts/research/p818/engine.py", "apps/core/scripts/research/p834/grid.py"]),
    dict(id="ORB1", name="ORB on a 1-minute opening range",
         category="C", mechanism="as ORB5", rule="as ORB5 on 1-minute bars",
         sample="21-28 instruments, 1-min tape", dataset=LSE, splits="as P834",
         result="apparent +0.036 R net, t +6.55; after one-second control +0.00911 R 'corrected, unverified'",
         costs="as ORB5", defects="look-ahead of +0.02706 R (t +2.63) from the direction bar; Eastern-clock sign bug found in the control itself",
         multiplicity="part of P834 grid", controls="1-s tape re-measurement", transfer="n/a",
         reason="invalidated by bar-resolution look-ahead; the corrected value is unverified",
         artifacts=["docs/evidence/p834/00-orb-localisation.md"], code=["apps/core/scripts/research/p834/onesec.py"]),
    dict(id="ORB_STATE", name="ORB state filters / selection (gap mornings, wide OR, SCPE, concentration)",
         category="D", mechanism="trade quality predictable from pre-entry state",
         rule="P812-P815 filters (gap x wide opening range; 369 interaction cells); P821 calibrated cascade; P825 top-decile selection",
         sample="ETFs 2008-2026; 28 instruments 2016-2026", dataset=LSE,
         splits="discovery / validation / holdout 2022-2026; double holdout",
         result="P813 lifts +0.204 R to breakeven; P815 holds out-of-sample but does not convert to capital; P822 double holdout +0.00090 R; P825 selection placebo p 0.125",
         costs="2.1 c/share round trip (P813); measured spreads (P820-P823)",
         defects="P823: two of P822's three cost terms wrong; P832: P831 double-counted entry slippage",
         multiplicity="Bonferroni / family-wise over 369 + 38 cells (P815)",
         controls="ranking-shuffle placebo (P825) fails", transfer="P817 partial",
         reason="information is real but not monetisable after costs; selection fails its own placebo",
         artifacts=["docs/evidence/p813/00-selection.md", "docs/evidence/p815/00-state.md",
                    "docs/evidence/p822/00-conversion.md", "docs/evidence/p825/00-concentration.md"],
         code=["apps/core/scripts/research/p815", "apps/core/scripts/research/p822"]),
    dict(id="ORB_EXCL", name="ORB with structural exclusions (no FX, no FOMC days)",
         category="D", mechanism="ORB edge absent in FX and on policy days",
         rule="ORB5 universe minus FX, minus FOMC sessions", sample="11,885 double-holdout trades",
         dataset=LSE, splits="double holdout",
         result="P826 +0.01804 R, t +2.56; P830 pooled +0.00780 R +/- 0.00492, P(edge > 0.02 R) <= 0.6%; P833 +0.00946 R (t +1.31) after stop execution; P834 +0.00140 R",
         costs="measured", defects="none recorded; universe placebo p 0.040 marginal",
         multiplicity="programme-wide exposure not corrected", controls="FOMC day-shuffle p 0.0025; universe placebo p 0.040",
         transfer="shrinks with every wider sample",
         reason="first t > 2 out-of-sample result shrank to zero as the sample widened",
         artifacts=["docs/evidence/p826/00-localisation.md", "docs/evidence/p830/00-reality.md",
                    "docs/evidence/p833/00-stopexit.md"],
         code=["apps/core/scripts/research/p826", "apps/core/scripts/research/p833"]),
    dict(id="OPEN_DRIFT", name="Opening-direction intraday drift (path persistence)",
         category="E", mechanism="price keeps drifting in the direction of the first 5-minute bar for the whole session (momentum, not market exposure)",
         rule="descriptive: orient each session by sign(close 09:35 - open 09:30); measure mean bps from 09:35 to each later time",
         sample="QQQ-panel sessions 2008-2026 (4,000 'both sides placeable')", dataset=LSE,
         splits="none (descriptive, full sample)",
         result="+5.30 bps to the close, t 2.99; 12 of 17 horizons survive Bonferroni; +3.68 bps (t 2.19) without 2008-09",
         costs="none (descriptive)", defects="none recorded; measured from the bar after the signal, so no entry-bar reuse",
         multiplicity="Bonferroni/BH over 17 horizons only", controls="long vs short symmetry check",
         transfer="never tested on futures/CFDs, never as a stand-alone hold-to-close trade, era stability not tested",
         reason="the only directly measured intraday drift in the programme that was never converted into a trade test or validated on an independent feed",
         artifacts=["docs/evidence/p808/00-path-persistence.md", "docs/evidence/p809/00-residual.md"],
         code=["apps/core/scripts/research/p808"]),
    dict(id="CLOSE_CONT", name="Close-window continuation (A1 form)",
         category="B", mechanism="leveraged-ETF / forced rebalancing flow at the close",
         rule="E[sign(r 09:30-15:30) x r 15:30-16:00]", sample="ES, NQ 2016+; SPY..DIA 2008-2026; 4 CFDs 2016+",
         dataset=LSE + " (1-s close-window spreads)", splits="discovery / validation / holdout (P903 registration, AMENDMENT_1)",
         result="ETFs clustered t +2.16 (2008-2026); futures/CFDs nothing; 2021-26 bucket -0.17 bps; negative controls GLD +2.86, TLT +3.01",
         costs="measured close-window spreads 0.13-0.41 bp", defects="11 registration defects fixed before any statistic",
         multiplicity="48-cell family, null family-max thresholds", controls="FAIL (GLD, TLT)",
         transfer="CFD pooled t +0.97", reason="mechanism contradicted, effect decayed to zero by 2021",
         artifacts=["docs/evidence/p904/00-forced-flow-validation.md", "docs/evidence/p904/stage2_real.json"],
         code=["apps/core/scripts/research/p904/stage_real.py"]),
    dict(id="FLOWS", name="Forced-flow mechanisms (LETF, dealer gamma, vol-control, H2, I1 pinning, F1, H1 month-end)",
         category="B", mechanism="mechanical hedging/rebalancing flows",
         rule="P903 registered 7 mechanisms / 48 cells", sample="2008-2026 ETFs, 2016+ futures", dataset=LSE,
         splits="registered", result="all 7 FAIL; H1 consistent sign but cannot meet criterion 3 by construction (post-hoc dose response is exploratory)",
         costs="measured", defects="see CLOSE_CONT", multiplicity="family-max null", controls="A1, I1, H1 fail",
         transfer="no", reason="registered chain failed",
         artifacts=["docs/evidence/p903/00-forced-flow.md", "docs/evidence/p904/00-forced-flow-validation.md"],
         code=["apps/core/scripts/research/p904"]),
    dict(id="FX_OPEN", name="Opening effects in FX", category="B",
         mechanism="no exchange open in FX", rule="ORB5 on 12 FX pairs", sample="2016-2026", dataset=LSE,
         splits="P817 transfer", result="no edge (on 4 effective pairs; the stop floor excluded 8, corrected in P818)",
         costs="measured", defects="one-cent stop floor (P815-P817)", multiplicity="-", controls="-",
         transfer="-", reason="no market open, no effect", artifacts=["docs/evidence/p817/00-transfer.md",
                                                                      "docs/evidence/p818/00-mechanism.md"],
         code=["apps/core/scripts/research/p818/engine.py"]),
    dict(id="XMKT_INFO", name="Cross-market information sources (317 causal features)", category="B",
         mechanism="other markets predict the trade", rule="13 sources, 34 reference instruments, 4 targets",
         sample="held-out period", dataset=LSE, splits="held-out",
         result="zero features clear Bonferroni on net R; the |t| 24 'hit' was the opening range upside down",
         costs="-", defects="sign inversion caught", multiplicity="Bonferroni over the family", controls="-",
         transfer="-", reason="no information beyond the opening range",
         artifacts=["docs/evidence/p827/00-information.md"], code=["apps/core/scripts/research/p827"]),
    dict(id="ACTIONS", name="Alternative actions on the same state (1,936 rules)", category="B",
         mechanism="exits/targets/stops add value", rule="P828 grid", sample="71,363 sessions", dataset=LSE,
         splits="-", result="incumbent at the 100th percentile of coin-flip policies, within noise of the best",
         costs="measured", defects="two engine artefacts found and quantified", multiplicity="grid-wide",
         controls="coin-flip policies", transfer="-", reason="no action beats the incumbent beyond noise",
         artifacts=["docs/evidence/p828/00-action.md"], code=["apps/core/scripts/research/p828"]),
    dict(id="SURVIVAL", name="Trade-survival prediction", category="B", mechanism="survival predictable",
         rule="P829 score", sample="P822 panel", dataset=LSE, splits="held-out",
         result="AUC 0.686 for survival, 0.525 for profit; survival is a losing outcome", costs="-",
         defects="day-label placebo replaced", multiplicity="-", controls="pipeline placebo", transfer="-",
         reason="predictable and worthless", artifacts=["docs/evidence/p829/00-survival.md"],
         code=["apps/core/scripts/research/p829"]),
    dict(id="TREND", name="Diversified trend following on FTMO CFDs", category="A",
         mechanism="time-series momentum", rule="none (P908 model, no strategy)", sample="-", dataset="-",
         splits="-", result="never backtested; P910 published FTMO swap markup 2.71%/yr terminates it under P908's frozen rule",
         costs="FTMO published swaps (P910)", defects="P908 assumed Swing, unavailable on 1-Step",
         multiplicity="-", controls="-", transfer="-", reason="terminated on financing, not on a market test; must not be reopened by moving thresholds",
         artifacts=["docs/evidence/p908/00-retail-trend-feasibility.md", "docs/evidence/p910/04-cost-analysis.md"],
         code=["apps/core/scripts/research/p908/model.py", "apps/core/scripts/research/p910/costs.py"]),
    dict(id="UNTESTED_P907", name="Families ranked but never tested (P907)", category="A",
         mechanism="TOM, daily index MR, cross-asset momentum, FX carry, commodity momentum, crypto trend, overnight drift, pre-FOMC, value, term structure, intraday MR / gap fade (MR_ID), pairs, support/resistance",
         rule="none", sample="-", dataset="-", splits="-", result="untested; P907 ERV: MR_ID 0.006 (friction EXTREME), PAIRS 0.006, S/R 0.001",
         costs="-", defects="-", multiplicity="-", controls="-", transfer="-",
         reason="multi-day families now face FTMO financing (P910); intraday ones (MR_ID, PAIRS, S/R) remain untested",
         artifacts=["docs/evidence/p907/00-minimum-edge-discovery.md", "docs/evidence/p907/families.json"],
         code=["apps/core/scripts/research/p907/families.py"]),
    dict(id="GEOMETRY", name="Account geometry / sizing as a source of payouts (P900-P910)", category="B",
         mechanism="capped fee, uncapped payout", rule="P905/P906 engine", sample="synthetic i.i.d. streams",
         dataset="none (synthetic)", splits="-", result="positive simulated EV at zero or negative edge is a payout option; P910 gate NO PURCHASE (1 of 7)",
         costs="P910 published FTMO costs", defects="P910: +$1,885 mislabelled, 1.4% misreported",
         multiplicity="-", controls="-", transfer="-", reason="not an edge; never evidence of one",
         artifacts=["docs/evidence/p906/00-capital-architecture-falsification.md",
                    "docs/evidence/p910/07-capital-acquisition-gate.md"],
         code=["apps/core/scripts/research/p906/engine.py", "apps/core/scripts/research/p910/gate.py"]),
]

LESSONS = [
    "bar-resolution look-ahead is the programme's recurring failure mode (nine sightings by P834): never let the bar that sets direction also score it",
    "a shared loader leaked for three milestones (P816-P819): leakage tests must be structural, not just a gate on results",
    "a pipeline placebo 'transfers' 23% of the time on null data (P834): 'it held out of sample' is worth about two bits",
    "effects decay by era (P904: close window gone by 2021): recency must be tested, not pooled away",
    "every out-of-sample t > 2 in P822-P834 shrank as the sample widened",
    "costs were mis-specified three times (P822, P831, P832): one spread per round trip, never two",
]


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    counts = {c: sum(1 for h in H if h["category"] == c) for c in "ABCDEF"}
    OUT.write_text(json.dumps({"rows": H, "category_counts": counts,
                               "lessons": LESSONS,
                               "category_F": "none"}, indent=1))
    print(counts)


if __name__ == "__main__":
    main()
