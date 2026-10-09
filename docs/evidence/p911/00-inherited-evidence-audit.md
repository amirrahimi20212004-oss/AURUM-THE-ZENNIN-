# P911 Phase 1 — Inherited Evidence Audit (P800–P910)

**Machine-readable:** `00-inherited-evidence-audit.json`, produced by
`apps/core/scripts/research/p911/inventory.py`. A test checks that every
cited artifact path exists.

**Method.** I read the committed milestone documents and checked them
against their own scripts and JSON. No conversational summary is relied
on. Each row's numbers are quoted from the files listed in the JSON
`artifacts` field.

## Classification

| id | hypothesis | cat. | decisive evidence | why |
|---|---|---|---|---|
| ORB5 | 5-minute opening-range breakout (Zarattini & Aziz) | **B** | P834 evidence-grade **+0.00140 R, t +0.36** on 365,987 trades | tested correctly at scale; no defensible edge (P834 verdict A) |
| ORB1 | ORB on a 1-minute range | **C** | +0.036 R net became +0.009 R "corrected, unverified"; look-ahead **+0.027 R (t +2.63)** | the direction bar was used twice (the ninth sighting of bar-resolution look-ahead) |
| ORB_STATE | ORB state filters and selection (P812–P825) | **D** | P815 holds out of sample but does not convert to capital; P822 double holdout +0.0009 R; P825 selection placebo p 0.125 | information is real but not monetisable after costs |
| ORB_EXCL | ORB without FX or FOMC days | **D** | P826 +0.018 R (t 2.56) → P830 +0.0078 ± 0.0049 → P833 +0.0095 (t 1.31) → P834 +0.0014 | the first t > 2 out-of-sample result shrank as the sample widened |
| **OPEN_DRIFT** | **opening-direction intraday drift** (P808) | **E** | **+5.30 bp to the close, t 2.99**; 12 of 17 horizons pass Bonferroni; +3.68 bp (t 2.19) without 2008–09 | measured descriptively on one ETF panel. Never tested as a trade, on an independent feed, by era, or on a CFD |
| CLOSE_CONT | close-window continuation (P904 A1) | **B** | ETFs t +2.16 (2008–26); futures and CFDs nothing; 2021–26 bucket −0.17 bp; GLD and TLT controls fail | contradicted, and decayed by era |
| FLOWS | 7 forced-flow mechanisms (P903 registration) | **B** | all 7 FAIL. H1's dose response is post-hoc, so exploratory only | registered chain failed |
| FX_OPEN | opening effects in FX | **B** | no edge (on the 4 pairs that survived the stop floor; corrected in P818) | no exchange open |
| XMKT_INFO | 317 cross-market features (P827) | **B** | zero clear Bonferroni on net R | no information beyond the opening range |
| ACTIONS | 1,936 alternative action rules (P828) | **B** | incumbent within noise of the best | — |
| SURVIVAL | trade-survival prediction (P829) | **B** | AUC 0.69 for survival, 0.52 for profit | predictable and worthless |
| TREND | diversified trend on FTMO CFDs | **A** | never backtested; terminated on financing (P910: 2.71% a year, against P908's frozen rule) | must not be reopened by moving thresholds |
| UNTESTED_P907 | TOM, daily MR, XSMOM, carry, crypto, overnight drift, pre-FOMC, intraday MR / gap fade, pairs, S/R … | **A** | P907 ERV: intraday MR 0.006 ("friction EXTREME"), pairs 0.006, S/R 0.001 | the multi-day ones now face FTMO financing |
| GEOMETRY | account sizing as a payout source (P900–P910) | **B** | positive simulated EV at ≤ 0 edge is a payout option; P910 gate 1 of 7 | not an edge |

**Category counts:** A 2, B 8, C 1, D 2, E 1, **F 0**.

**Nothing in P800–P910 is an independently validated net-profitable
strategy.**

## Lessons that constrain P911

1. **Bar-resolution look-ahead** has been seen nine times.
   - The bar that sets a direction must never also score it.
   - Entry happens strictly after the signal bar closes.
   - Ambiguous bars resolve stop-first.
2. **A shared loader leaked for three milestones** (P816–P819).
   - Leakage tests must be structural: truncate the future and require
     identical signals.
   - Checking results alone is not enough.
3. **A pipeline placebo "transfers" 23% of the time on null data**
   (P834).
   - Holding out of sample is weak evidence by itself.
   - Negative controls and placebo nulls must run through the same
     pipeline.
4. **Effects decay by era.** The close window was gone by 2021 (P904).
   - The holdout must be the most recent period.
   - Recency is reported separately, not pooled away.
5. **Every out-of-sample t > 2 from P822–P834 shrank as the sample
   widened.**
   - P911 must be powered honestly.
   - Underpowered results are INCONCLUSIVE, not "promising".
6. **Costs were mis-specified three times** (P822, P831, P832).
   - A round trip crosses one spread.
   - A stop fills at the executable side.
   - The two are never double counted.

## What this means for hypothesis selection

**The opening-range family is exhausted.** That covers ORB, its filters,
its actions and its information sources. Any new ORB variant would be
the thousandth-and-first cell of a heavily searched family.

**The one inherited lead not converted into a trade test is
OPEN_DRIFT** (category E). It is a continuation mechanism measured
without entry-bar reuse, on a different axis from ORB's stop and target
geometry. It has never been checked on:
- an independent price feed;
- the CFD form FTMO sells;
- a recent era.

**Intraday mean reversion and failed-breakout (liquidity-rejection)
families have never been tested** (category A).
- P808's continuation result predicts that mean reversion should fail.
- Testing it is informative either way.

**The data P800–P834 used (LSE Vault) is not available in this
session.** There is no API key and the scratchpad tapes are gone; see
`01-data-capability-audit.md`. That also means P911 cannot re-run any
inherited result. It can only test new rules on a feed it can document.
