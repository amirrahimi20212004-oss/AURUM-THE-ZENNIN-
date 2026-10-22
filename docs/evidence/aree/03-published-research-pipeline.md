# AREE Deliverable 4 — Published Research Pipeline (design) and Pilot Papers

**Status: DESIGN.** No paper has been ingested or replicated yet. The three
pilot mechanisms below were bibliographically verified on 2026-10-22
against publisher, NBER, SSRN or RePEc pages. Their content is
summarised from abstracts and must be re-read from the full text at the
claim-extraction stage.

## 1. Principles

1. **A paper is a hypothesis source, never evidence of an edge.** Every
   card records which of three things the paper shows:
   - **(i)** a market phenomenon;
   - **(ii)** return predictability;
   - **(iii)** an executable trading edge.
   Most show (ii) at best.
2. **Transfer is a new hypothesis.** A daily equity anomaly applied to
   intraday indices, CFDs or futures gets its own card, its own
   preregistration and its own trial count.
3. **No code from papers is executed.** No executables are downloaded.
   Rules are re-implemented from the text inside the AREE harness, which
   enforces partitions, causal views and the cost model.
4. **Licensing.** Store only identifiers, the bibliographic record and
   AREE's own paraphrase. No full texts are committed. Vendor data stay
   outside git, recorded by sha256.
5. **Small, curated intake.** No unrestricted crawl. Intake is capped at
   **5 papers per quarter** while the pilot programme runs.

## 2. Pipeline stages

```
 SOURCE  ->  CARD  ->  TRIAGE  ->  CLAIM  ->  REPLICATE  ->  TRANSLATE  ->  PREREGISTER  ->  S-harness
 (curated)  (biblio)   (score)    (exact)     (if data)      (rule V1)      (frozen sha)     (explore/check/forward)
```

| stage | output | gate to advance |
|---|---|---|
| **Source** | Journal (JF, JFE, RFS, JFQA, RF), NBER/SSRN working papers with a citable ID, exchange/regulator research, and published replication studies (e.g. Hou–Xue–Zhang 2020; Jensen–Kelly–Pedersen 2023) | permanent identifier exists |
| **Card** | `papers/<id>.json`: title, authors, DOI/permanent ID, date, venue, asset universe, sample period, mechanism, reported effect, methodology, data needs, known replications, practical limits, evidence level (i/ii/iii) | all fields filled or explicitly `UNKNOWN` |
| **Triage** | 0–3 score on: mechanism has a named payer; out-of-sample/post-publication evidence; data reachable (LSE); fits a flat-by-close or FTMO venue; independence from the AREE queue; Aurum prior (inventory cross-reference) | ≥ 12/18, and **no inventory row already rejects the same rule on adequate power**; **power target fixed in gross or fixed-R terms before any cost scenario** (MP-6, RE-15) |
| **Claim** | the exact claim: sign, horizon, conditioning variable, test statistic, sample | ambiguities listed. Each ambiguity is resolved by a rule written **before** data, or the card stops |
| **Replicate** | the original analysis on the original universe and period where LSE serves it. Reported as REPRODUCED, PARTIAL or NOT REPRODUCED | "replicated" is claimed only if both data and method match. Otherwise it is "re-examined" |
| **Translate** | V1 trading rule: instrument, entry/exit, costs in bp | the rule is observable at decision time (structural poison test) |
| **Preregister** | frozen file + sha pinned in code, as `04` | committed and pushed **before** the run |
| **Harness** | the same explore → check → forward ladder and gates as S01, plus the strategy's own conditional research (Phase 3) | mechanical status rule |

**Trial accounting.** Every run is added to one family-wise counter in
`methodology-ledger.md`, including replications and translations. The
family-wise multiplicity disclosure is cumulative across AREE, as P911
did for P818/P828/P834.

## 3. Three pilot mechanisms (diverse by horizon, payer and data)

### P-1 Market intraday momentum

- **Paper:** Gao, Han, Li & Zhou (2018), *Market Intraday Momentum*,
  Journal of Financial Economics 129(2), 394–414,
  doi:10.1016/j.jfineco.2018.05.009.
- **Claim:** the first half-hour return of the SPY ETF (with the
  overnight return) predicts the last half-hour return. Stronger on
  volatile, high-volume, recession and macro-news days. Sample 1993–2013,
  plus ten other ETFs.
- **Evidence level:** (ii), plus a timing strategy in the paper.
- **Mechanism:** infrequent rebalancing (Bogousslavsky 2016); late-informed
  traders near the close.
- **Aurum prior:**
  - P800 graded it WEAK.
  - P904 A1, a *different* signal (09:30–15:30), found the close-window
    continuation in ETFs to 2016, decayed later, and absent in futures.
  - **Expect decay:** the published sample ends in 2013.
- **Data:** LSE SPY/QQQ 1m from 2005. ES/NQ from 2016.
- **First translation:** sign(r 09:30–10:00 + r overnight) → position
  15:30–15:59. Gross and net. Report 2008–13 (in-paper) separately from
  2014–22 (post-publication).
- **Conditional research:** the paper's own conditioners (volatility,
  volume, news days) are exactly the Phase-3 levels.

### P-2 Institutional rebalancing pressure

- **Paper:** Harvey, Mazzoleni & Melone (2025, rev. 2026), *The
  Unintended Consequences of Rebalancing*, NBER Working Paper 33554;
  SSRN 5122748.
- **Claim:** when equities are overweight versus a 60/40-style
  benchmark, funds sell equities and buy bonds. Next-day equity returns
  are about 17 bp lower. The calendar signal concentrates at month-end
  and strengthens toward quarter-end. It survives controls for momentum,
  reversal and macro.
- **Evidence level:** (ii); the paper discusses front-running.
- **Payer:** pension, target-date, sovereign and endowment funds.
- **Aurum prior:** P904 H1 is a sign-consistent FAIL under a defective
  registration (AUR-S20, shortlist #2).
- **Data:** LSE SPY/QQQ/TLT/IEF from 2005.
- **First translation:** shortlist #2's preregistration.

### P-3 Intraday periodicity (time-of-day return continuation)

- **Paper:** Heston, Korajczyk & Sadka (2010), *Intraday Patterns in the
  Cross-Section of Stock Returns*, Journal of Finance 65(4), 1369–1407,
  doi:10.1111/j.1540-6261.2010.01573.x.
- **Claim:** a stock's return in a given half-hour predicts its return in
  the same half-hour on later days, at lags that are multiples of one
  day, for up to 40 days. Volume and order imbalance show the same
  pattern but do not explain it.
- **Evidence level:** (ii), **cross-sectional individual stocks**.
- **Transfer hypothesis (separate card):** the time-series analogue on
  index ETFs, "this half-hour slot's trailing-N-day mean predicts today's
  same slot". **The paper does not support it directly.**
- **Why include it:** it is the literal form of the brief's "burger shop"
  question (time-of-day conditionality, per slot). It is cheap on the S01
  data and different in kind from P-1 and P-2.
- **Aurum prior:** none. The M76 hour-of-day study never reached a
  testable n.

## 4. What was deliberately not chosen

- **Pre-FOMC drift (Lucca & Moench 2015).** P800 graded it DEAD; the
  documented post-publication decay. Also, AREE lacks a verified
  2008–2015 FOMC calendar.
- **Overnight vs intraday (Lou, Polk & Skouras 2019).** Overnight holding
  excludes the futures firms, and FTMO swaps apply (P910).
- **TSMOM/carry.** Already tested in Aurum (S11, S21) and in
  BARAR-ZENIN, which carry and lose to financing.

## 5. Implementation plan (not built yet)

1. **`papers/` registry:** one JSON card per paper, schema-checked by a
   test, with the inventory-cross-reference field required.
2. **`translate/`:** each V1 rule is a function over `core.View`, run by
   the S01 harness unchanged.
3. **Intake:** triage is done by a person or an AI proposer. Promotion
   past CLAIM needs the owner's sign-off, per docs/15 §9.2 roles.
