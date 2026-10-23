# AREE — C3 Integrity and Information-Value Gate; S03 Recommendation

**Date:** 2026-10-23.
- **No C3 or S03 historical outcome has been computed.** Everything here
  is signals-only: timestamps, structure, regime labels and planned
  geometry. No fill, return or R.
- No reserve was unlocked. No production code was changed.

**Sources:**
- `c3_funnel.py` → `c3_funnel.json`, `c3_candidate_manifest.json`;
- `c3_information.py` → `information_value.json`;
- the earlier `c3_signals.json` and `s03_final_audit.json`.

## 1. Integrity verdict: PASS (with infrastructure limits stated)

### 1.1 Candidate identity

| check | result |
|---|---|
| Final counts | DISCOVERY **155** emitted, **130** executable; VALIDATION **130** emitted, **113** executable |
| Independent regenerations | **3** (run 1; the committed run 2; the funnel run 3). Every count is identical |
| Did recording ATR change candidate identity? | **No.** Run 3's candidate list with ATR removed hashes to run 1's sha (`2796b893…` discovery, `d493f874…` validation, run 1 having had no ATR field) |
| Committed manifest = current code? | **Yes.** Run 3's hash equals the committed `c3_signals.json` (`70dc3d74…`, `886f7892…`) |
| Counterfactual = actual on every regime-compatible step | **0** violations in 495,796 steps |
| Level kind derived by canonical `evaluate_sweep_cycle` | the trigger candle matched the candidate on all 285 candidates (the script aborts otherwise) |
| Validation legs already emitted in DISCOVERY (duplicate state reset at the partition boundary) | **0** |

`c3_funnel.py` was reformatted by `black` while run 3 was executing.
`black` guarantees an unchanged AST, so the committed file is
behaviourally identical to the one that ran.

### 1.2 Hashes

| artifact | sha256 |
|---|---|
| `15-c3-preregistration.md` (pinned in `c3_run.py`) | `d5dda22885bcaca4ad227c8766b23c0126e4ed50ffe63824d7a7bd8975d7a470`, verified |
| `14-s03-preregistration.md` (pinned in `s03_month_end.py`) | `95484c136cd3b97cba361fb49b27d8057799d128ddbeb238ff62c474aeec6a9e`, verified |
| `c3_signals.json` | see the commit (the file is regenerated, not edited) |
| `c3_candidate_manifest.json` | see the commit |

### 1.3 Tests (full repository suite, `apps/core`)

| outcome | count |
|---|---|
| Collected | 16,582 (in 18 further files, collection itself fails) |
| **Passed** | **13,279** |
| **Failed** | **0** |
| Skipped: Postgres unavailable (repo allowlist) | 3,221 |
| Skipped: Postgres unavailable (repo safety net) | 80 |
| Skipped: opt-in live LSE tests | 2 |
| **Blocked by infrastructure: 18 files that need Postgres at import** | test count unknown, **not run** |
| AREE + canonical strategy tests | 159 / 159 pass |
| Lint (AREE), typecheck (1,471 files), import contracts (49) | clean |

**Not represented as passed:** the 3,301 database-skipped tests and the
18 uncollectable files. Two repository-wide ruff findings in files AREE
never touched exist on the base commit `a4cb5b1`.

**pytest crashes worth recording:**
- pytest's terminal summary crashes on the repo's safety-net skip
  (a string `longrepr`). The JUnit plugin crashes on the same skip.
- The counts above come from a run with both disabled, plus a small
  tally plugin.

## 2. Final C3 decision funnel (signals only, mutually exclusive)

**Method.** The canonical strategy reads the regime only at R-01, its
first check. I-02 is not implemented in the code. So the unchanged
strategy, re-evaluated with the regime label forced compatible, shows
exactly what R-01 removes. It is never used for trading.

### 2.1 Bar level (each 5m decision step counted once)

| | DISCOVERY | % | VALIDATION | % |
|---|---|---|---|---|
| Decision bars | 282,885 | 100 | 212,911 | 100 |
| (1) ATR or data unavailable (C-06) | 14,441 | 5.10 | 10,850 | 5.10 |
| (2) no structurally valid trigger (C-02, C-04, I-01, I-05) | 265,193 | 93.74 | 199,830 | 93.86 |
| (3) triggered, rejected by another canonical condition (C-07 geometry) | 0 | 0 | 0 | 0 |
| (4) triggered, **rejected by regime (R-01)** | 3,029 | 1.07 | 2,050 | 0.96 |
| (5b) triggered, compatible, **duplicate leg** | 67 | 0.02 | 51 | 0.02 |
| (5a) **emitted** | 155 | 0.055 | 130 | 0.061 |

The top structural reasons in DISCOVERY:

| reason | bars |
|---|---|
| no sweep detected | 127,574 |
| awaiting rejection | 37,838 |
| sweep too shallow | 29,384 |
| invalidated by a re-break | 28,701 |
| sweep accepted, no rejection | 14,793 |
| awaiting trigger | 12,083 |
| awaiting retest | 11,842 |
| sweep too deep | 2,680 |

### 2.2 Setup level (distinct structural setups = distinct legs)

| | DISCOVERY | VALIDATION |
|---|---|---|
| Distinct structurally valid setups (legs) | 1,966 (≈ 490/yr) | 1,430 (≈ 477/yr) |
| Rejected by the 5m regime gate | 1,811 (**92.1%**) | 1,300 (**90.9%**) |
| Emitted | 155 (7.9%) | 130 (9.1%) |

### 2.3 Candidate level

| | DISCOVERY | VALIDATION |
|---|---|---|
| Emitted | 155 | 130 |
| − FX-fix: setup forms across or uses the window (MASK_SIGNAL) | 23 | 17 |
| − FX-fix: entry bar inside the window (MASK_NO_ENTRY) | 2 | 0 |
| − 16:55–18:00 ET no-entry (INTRADAY_1655) | 0 | 0 |
| − pipeline MARKET_CLOSED (omitted gate, measured) | 0 | 0 |
| **Final executable opportunities** | **130** | **113** |
| Distinct trading days | 117 | 99 |
| Maximum per day | 3 | 3 |

### 2.4 Correction (RE-31)

Earlier I wrote that "R-01 rejects 93.5% of bars". That was a bar-level
figure from the actual run, in which R-01 pre-empts the structural
check.

**The low frequency has two causes:**
- **Structure alone triggers on about 1.1% of bars** (about 480 setups
  a year).
- **The regime gate then removes about 91–92% of those setups.**

## 3. C3 statistical power and information value

### 3.1 Inputs

- n = 113 executable opportunities (VALIDATION), 130 (DISCOVERY), 243
  pooled.
- **Clustering is mild:** 1.25–1.28 candidates per active day
  (size-weighted), 1.6–1.9 per active week.
- **Regime composition:** VALIDATION is 106 balanced_range and 7
  compression; DISCOVERY is 123 and 7.

### 3.2 Power and MDE (SD per trade = 1.25 R, day ICC 0.1)

One-sided α 0.025 (the Holm first step).

| sample | n_eff | SE (R) | MDE (R) | power at 0.05 | 0.10 | 0.20 | 0.33 |
|---|---|---|---|---|---|---|---|
| VALIDATION (the frozen primary) | 110 | 0.119 | **0.334** | 0.06 | **0.13** | 0.39 | 0.79 |
| DISCOVERY | 127 | 0.111 | 0.311 | 0.07 | 0.15 | 0.44 | 0.85 |
| Pooled 2016–2022 | 237 | 0.081 | 0.228 | 0.09 | 0.23 | 0.69 | 0.98 |

**Sensitivity:**
- SD 1.0 R gives a VALIDATION MDE of 0.264.
- Day ICC 0.3 gives 0.343.
- Week ICC 0.15 gives 0.352.
- Dependence matters little here. The sample size dominates.

### 3.3 Execution-cost uncertainty (signals-only geometry: cost in R = rt bp × price / planned risk)

| scenario | mean | median | p90 |
|---|---|---|---|
| base | 0.034 R | 0.031 R | 0.059 R |
| conservative | 0.099 R | 0.074 R | 0.205 R |
| stress | **0.220 R** | 0.146 R | 0.465 R |

- Stops are tight: the planned risk is about 18 bp of price at the
  median.
- **So the unmeasured cost range (0.03 → 0.22 R) is as wide as the
  MDE.** Even a detected gross effect could not be called net-positive
  without session-specific XAU spread measurements.

### 3.4 Expected information gain from consuming the outcomes

The prior on the true expectancy is μ ~ N(0, τ²).

| prior τ | bits (VALIDATION) | P(frozen primary significant) | bits (pooled) |
|---|---|---|---|
| 0.05 R (sceptical, no demonstrated edge) | 0.12 | 0.035 | 0.23 |
| 0.10 R | 0.38 | 0.067 | 0.67 |
| 0.20 R | 0.97 | 0.16 | 1.41 |

### 3.5 Verdict

**One frozen C3 run is NOT scientifically worthwhile.**
- At a realistic prior it has a 3–7% chance of a significant primary.
- Its power is 13% at the 0.10 R target.
- Its most likely result is "UNDERPOWERED", which consumes both
  partitions' outcomes for under half a bit.
- Its hypothesis is ambiguous (§4), and its net interpretation is
  dominated by unmeasured costs.

**Recommendation: option A, conditional on a versioned amendment;
otherwise option B.**

- **A. Futility diagnostic (C3 v2).** One question: *"Does the
  canonical DOC-24 rule on XAU/USD have a large gross edge, ≥ 0.20 R,
  that could survive conservative costs?"*
  - Pooled 2016–2022, gross R, INTRADAY_1655.
  - Decision: the rule is **closed** if the one-sided 95% upper bound
    < 0.20 R.
  - If the true mean is 0, that happens with probability **0.79**
    (0.34 if the true mean is 0.10 R).
  - No filters added, no parameters changed, no new partitions.
  - It needs **the Q1 ruling first** (§4) and a re-frozen amendment.
  - Gold 2016–2022 is already SEEN (X06), so consuming it costs little.
- **B.** If you do not want to rule on Q1 or amend:
  - preserve the outcomes;
  - archive canonical DOC-24 on XAU/USD as **untestable at the 0.10 R
    target with the available data** (it would need about 1,200
    validation trades, about 30 years).

## 4. DOC-24 regime discrepancy

### 4.1 What disagrees

| | DOC-24 §4 table: "Current regime record \| **15m** \| R-01" | live pipeline / replay |
|---|---|---|
| Regime timeframe | 15m | the **event** timeframe: one candle stream per run (`marketdata.replay`, `run_backtest(timeframe)`), so **5m** for this strategy |

**Other spec/code divergences found (RE-30):**
- **I-02** ("regime changes away" invalidates the setup) is specified
  but **not implemented.** The code is stateless and checks the regime
  only at the trigger bar.
- The DOC-24 §3 text and the strategy docstring say
  `RegimeEngine.classify()` "always returns uncertain". That is
  **stale**: the engine now classifies (DOC-10 0.2.0).

### 4.2 Materiality

Measured signals-only. 15m labels come from vendor 15m candles and a
separate engine stream.

| | DISCOVERY | VALIDATION |
|---|---|---|
| Bars compatible under 5m / 15m / both | 18,351 / 29,572 / 12,529 | 14,785 / 24,067 / 10,263 |
| Structural setups admitted under 5m / 15m / both | 155 / 269 / 125 | 130 / 208 / 102 |
| Overlap of the admitted sets (Jaccard) | **0.42** | **0.43** |

**The discrepancy materially changes the research question.**
- The two versions admit different setups: fewer than half overlap.
- They also embody different hypotheses:
  - 5m features describe roughly a 100-minute range (20-bar windows);
  - 15m features describe roughly a 5-hour range.

**Not chosen by trade count.**
- 15m happens to admit more setups.
- AREE's view on *authority*, not on count: DOC-24 is the hypothesis
  (spec v0.1.0-PROPOSED, and Milestone 6 claims to implement it
  "exactly as written"). The 5m behaviour is an implementation
  divergence.
- **This needs your decision, as a versioned amendment (C3 v2):**
  - (a) DOC-24 as written (15m regime, plus I-02 absent, disclosed);
    or
  - (b) the implemented pipeline (5m) as the object of study.
- The frozen v1 prereg stays as is (5m) and is **not** to be run.

## 5. Execution-model limitations

| item | status |
|---|---|
| 16:55 ET exit; no entry 16:55–18:00 ET | verified (gates 5–6, including across data gaps and both US DST transitions). 0 real candidates fall in the no-entry window |
| Flat before the FX-fix window | verified (gate 5): 10:30 ET normally, 11:30 ET in DST-mismatch weeks, including when the window falls inside a data gap |
| Gaps and stop fills | conservative: a gap-through fills at the open, the stop is taken on an ambiguous bar, the target needs a strict exceed, and entry is never better than the open. **5m OHLC, not tick-accurate** |
| No look-ahead | future-corruption gate passes; 0 availability violations in 495,796 real steps |
| Duplicate-suppression parity | same rule as the coordinator: (strategy, source_candle_ids[0], [1]), ever-seen, set semantics. The coordinator also records legs of candidates later rejected by validation, but C3's validation gates reject none (below), so behaviour is identical. Partition reset affects 0 legs |
| Omitted pipeline gates | Failed Breakout's registration declares **no** session or news requirement. MARKET_CLOSED: **0** of 243 executable candidates. Stale-setup: not applicable (entry at t). `NO_RISK_PROFILE_CONFIGURED` / `activation_state=research_only`: these would block **every** candidate live; they are configuration, not hypothesis. **Risk sizing and concurrency are not modelled.** Up to 3 candidates share a day, so overlapping positions are possible |
| Provisional parity | **production-equivalence stays PROVISIONAL.** Verified: the strategy, features and regime engine are identical code (gate 1). Not verified: replay plumbing (verified-candle filter, candle-build versions, event ordering, regime-record persistence and lookup). So any C3 result describes "DOC-24 as evaluated by the AREE adapter", never the production pipeline |
| Costs | the XAU/USD candle price type is unknown. Spreads outside 09:30–16:00 ET are **unmeasured**, and they dominate (§3.3) |

## 6. Holdout guard compatibility

- **ADR-0067 compatibility is complete** (ADR §"Compatibility
  verification"). guard2 runs `lse.guard` first and unchanged. The
  monotonicity test covers every alias × 435 periods × 3 purposes ×
  2 resolutions.
- **One tightening was added.** A daily query can never claim to
  exclude the fix window, because a daily bar contains it. Previously a
  caller could have declared that impossible exclusion.
- **Exposure kinds** (direct, proxy, indirect) are classified per cell.
  The key proxy case: gold 2008–2015 was seen through GLD (RE-21).
- **One compatibility conflict was found:** S02's frozen GLD daily
  control leg is refused (C06 reserve, C11 fix window).
  - S02 is frozen, out of scope, and not routed through guard2.
  - Reviving it would need an owner decision.
- **Nothing was unlocked.** Gold 2009–2015 stays RESERVED, and it is
  also SEEN through GLD.

## 7. S03 recommendation

The audit is complete (`17`): no blocking defect.

**Information value (ES, n = 79):**
- SE(ρ) ≈ 0.113, MDE ρ ≈ 0.315.
- Power is 0.27 at the ρ 0.15 target (analytic, two-sided 5%; the
  frozen simulation gives 0.34). It is 0.76 at ρ 0.30.
- Information gain is 0.42 bits at a τ = 0.10 prior.

So S03 is **underpowered for its stated target**, as its preregistration
already says.

**Why it differs from C3:**
- (i) **There is no specification ambiguity.**
- (ii) **Its frozen design already works as a large-effect screen.** If
  ρ = 0, the upper 95% bound falls below 0.30 with probability ≈ 0.85.
  With only about 12 events a year, ρ ≈ 0.3 is roughly the size at
  which a month-end last-hour effect would matter economically.
- (iii) **Its claim B separates month-end from generic reversal**
  (simulated: 0.000 false attribution).
- (iv) **The data are SEEN in neighbouring forms and are not a
  protected holdout.**

**Pre-declared now, before any outcome:** a NOT SUPPORTED A1 is
reported with its upper bound, and it is read as "ρ ≥ 0.30 excluded" or
"not excluded". Never "no effect".

## 8. GO / NO-GO for each historical outcome test

| test | decision | condition |
|---|---|---|
| **C3 v1 as frozen** (5m regime, Holm on VALIDATION) | **NO-GO** | underpowered (13% at 0.10 R), ambiguous hypothesis (§4), cost-dominated |
| **C3 v2 futility diagnostic** (option A) | **NO-GO now. Eligible for GO** after (1) your Q1 ruling, (2) a versioned amendment frozen and reviewed, and (3) your separate run approval | otherwise option B: archive as untestable |
| **S03 as frozen** | **GO, as a large-effect screen only**, upon your separate approval | one run, with the §7 interpretation. The ρ = 0.15 target is not resolvable |
| Gold 2009–2015 reserve / any reserve | **NO-GO** | no unlock authorised |
| C1 FX fix | **NO-GO** | coordination-blocked (PEI-Q1) |
| S02 | **NO-GO** | out of scope; its GLD leg now conflicts with guard2 |
