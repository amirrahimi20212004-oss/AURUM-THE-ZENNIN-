# Aurum Market Intelligence — Implementation Roadmap (2026-11-09)

**Status: PLAN ONLY.** Every stage needs owner authorisation. No live trading, no account purchases, no
protected-data unlocks.

**Sequencing rule:** each stage must pass its acceptance tests **and** show evidence of value before the next
begins. Infrastructure is built only to serve the next measurable test.

## Stage 0 — Prerequisites ($0; owner actions)

* **Network allowlist** (environment settings): api.stlouisfed.org, www.federalreserve.gov, www.bls.gov,
  www.bea.gov, www.cftc.gov. Later: api.anthropic.com; optionally data.gdeltproject.org.
* **Credentials:** a free FRED API key; later, an Anthropic API key (for Stage C+). Both via the secure credential
  form, never in chat.
* **Prop-firm rule verification** (official pages; carried over from the overnight design's Gate 0): which
  products allow overnight and news holding; trailing-drawdown, consistency and payout rules.

## Stage A — Point-in-time foundation and replay kernel (**recommended first milestone, "M-R1"**)

**Build:**
* the bitemporal store with the `as_of` API;
* source adapters:
  * Databento bars, reusing the fetch gates;
  * the FOMC/BLS/BEA calendar;
  * ALFRED vintages;
  * COT with its publication lag;
* the observation builder for daily, overnight and 3/5-day horizons on 8 markets;
* the replay clock, the hash-chained decision log, the evaluator with clock-gated outcome reads, and execution
  simulation with costs, gaps and the session calendar;
* the leakage CI suite (the 10 safeguards in the replay design §6).

**Data purchase:** ≤ **$5** (official quotes):
* 8-market daily bars 2010–2021: $0.26;
* hourly bars: $4.51;
* fed funds futures to be quoted.

**Acceptance:**
* all leakage tests pass;
* a deterministic rerun gives an identical hash;
* the demonstration (`AURUM_MINIMAL_DEMONSTRATION.md`) runs end-to-end;
* an `UNAVAILABLE` source produces fail-closed WAIT.

**Not in scope:** the LLM, relevance gating, new strategies.

## Stage B — Baseline forecasting and decisions (exploratory, discovery period 2010–2016 only)

**Forecasting:**
* models M0–M2 (relevance design §2) for overnight, next-session, 3-day and 5-day horizons;
* calibrated probabilities and quantiles (isotonic/Platt or quantile regression, fitted forward-only);
* expected-net-value decisions with abstention.

**Reports:**
* log score, Brier score, CRPS, calibration curves and PIT histograms;
* net expectancy after base/stress costs, drawdown, tail losses;
* by regime and by year.

**Preregistration:**
* M2-vs-M1 and M1-vs-M0 primaries per horizon family (≈ 4 primaries; ledger becomes m = 41);
* the overnight NX1–NX3 hypotheses from `research/two_model/news` are absorbed here as preregistered primaries
  (total ledger ≈ 44).

**Acceptance:** results are reported whether positive or negative. **Stop rule:** if no horizon family beats M0 out
of sample, Stage C is not built and the programme reports STOP.

## Stage C — Dynamic relevance (M3) and the interpretation layer (ai_gateway)

* **M3 context-gated models** versus M2, with forward-only discovery evaluation and the relevance-calibration test.
* **`ai_gateway`** (Claude Opus 5.5 via the `anthropic` SDK; structured outputs; text + enums only):
  * daily notes and question lists;
  * historical use limited to a **small, tagged, contaminated mechanics run** (≤ $10);
  * **its value is measured only in forward shadow operation** (after the training cutoff).
* **Cost:** about $0.06 per note; forward shadow ≈ $15–25 per market-year.
* **Acceptance:**
  * M3 beats M2 (Holm), or the stage is reported as "no dynamic-relevance value";
  * the AI notes pass the schema and contamination tagging.

## Stage D — Failure investigation

* Rule-triggered investigations (failure design §1), mechanical attribution, counterfactuals, LLM question packs
  and hypothesis registration with quarantine.
* **Acceptance:** the quarantine and duplicate-detection tests pass, and a dry run on the Stage B logs generates
  ≤ 3 registered hypotheses with power calculations.

## Stage E — Validated self-improvement

* Run registered hypotheses on the development period (2017–2021). Survivors get **one** VAL (2022–2023) run.
  VAL bars cost $2.56 for NQ 1-min; cross-asset bars, if needed, ≈ $1.
* Release only versioned, preregistration-passing changes.
* **The holdout (2024–2026) is opened only for a final, frozen candidate**, by explicit owner unlock.

## Stage F — Prop-firm deployment research

* The lifecycle simulator (evaluation fees, failed evaluations, trailing drawdown, consistency rules, payout
  limits, overnight gaps) with **verified** rules.
* An evaluation account is recommended **only** for a strategy that has:
  * positive validated net expectancy;
  * an estimated P(first payout) above a preset threshold;
  * acceptable expected cost per payout.
* Forward paper/shadow trading (reuse `aurum_core.paper`/`shadow`) for ≥ 3 months before any purchase.

## Costs and compute summary

| Item | Estimate |
|---|---|
| Data, Stages A–B | ≤ $5 (+ $7.75 if NQ 1-min discovery is needed for intraday entries) |
| Data, Stage E | ≈ $2.56–3.60 |
| LLM, Stage C | ≤ $10 historical mechanics; ≈ $15–25 per market-year forward |
| Compute | Laptop / container scale throughout |
| Engineering effort | Stage A is the largest build. Each later stage is smaller and **conditional on the previous stage's evidence** |

Cumulative data spend so far: worst case about $25.

## Recommended first milestone: **M-R1 = Stage A + the minimal demonstration**

* It is the smallest build that demonstrates the full observe → forecast → decide → evaluate → investigate →
  hypothesise cycle with strict point-in-time controls.
* It costs ≤ $5 in data and $0 in LLM.
* It directly unblocks the most economically promising open question (overnight / multi-day, macro-conditioned
  forecasting) without creating any claim of edge.

**Authorisation requested** (separately):
1. the Stage 0 network and credential changes;
2. the M-R1 build;
3. the ≤ $5 bar purchase, with exact quotes re-issued before purchase.
