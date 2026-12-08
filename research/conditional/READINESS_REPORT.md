# Conditional Edge Engine: Readiness Report (2026-11-12)

**Status:** the engine is built and tested. The C1 and C2 specifications are frozen. **No C1 or C2 historical
outcome analysis has been run.** Stopped for approval.
**Spend:** $0. No paid data, no paid model calls, no VAL or holdout access, no trading.

**What the outputs below contain:**
* integrity checks that reproduce **already-published** aggregates;
* structural counts (sessions, trades and signals per condition);
* price and volume comparisons between tapes;
* results on synthetic data.

---

## 1. What was built (`research/conditional/cee/`; it reuses existing Aurum code throughout)

| Component | Module | Reuses |
|---|---|---|
| Protected-data guard | `guard.py` | Programme splits; E1/EX1 `assert_dev_only` practice |
| Unified trade-level store | `store.py` | EX1 frozen trade functions; the A/B trade file; ONZ trade files; the E1 CME session rules |
| Point-in-time environment | `environment.py` | EX1 `features.py` (decision times); M-R1 condition definitions; the full-session `onz_data` grid; `catalysts.json`; verified CME roll dates |
| Seen-condition and prior-testing registry | `ledger.py` + `seen_conditions.json` v0.2 | The audit's seen-conditions ledger, now machine-checkable |
| Conditional evaluator | `evaluate.py` | The M-R2 stationary block bootstrap |
| Winner and loser investigator | `investigate.py` | — |
| Market mechanism registry | `mechanisms.py` | M-R1 knowledge-base rules: visibility only after `learned_at`; advisory only |
| Prioritisation and evidence grading | `priority.py` | Protocol §8 thresholds |
| Frozen pilot runner (approval-gated) | `run_pilots.py` | All of the above |

**The owner's correction is implemented in `ledger.py`.**
* A previously seen condition may be registered as `DESCRIPTIVE`, `EXPLORATORY`, `PRESPECIFIED` or
  `DEV_CHRONO_CHECK`. The ledger marks it `seen_before = yes`.
* It is refused **only** as `INDEPENDENT_CONFIRMATION` on a slice where it was seen, or that its family already
  used, or where it was discovered.

---

## 2. Recoverable trades and features

### Trade store (all DEV; integrity checked against published results)

| Family | Source | Trades | Integrity |
|---|---|---|---|
| EX1 S1–S4 | Regenerated per trade with frozen EX1 code on CME | 3,922 (S1 945, S2 967, S3 1,411, S4 599) | **Exact** match to `ex1_daily_outcomes.csv` for every session (net, R, count, cost, wins) |
| Model A (A1–A4) and Model B (B-A, B-B, B-Bt, B-E, B-F) | Stored DEV rows, mapped to dates through the guarded LSE grid | 6,986 | **Exact** n and mean R against `main_results.json` for all 9 |
| BV2-VA on CME (C2) | Signals regenerated with frozen code | 3,414 signals (3,311 on sessions tradeable on both tapes) | **Exact** match to the stored E1 signal set |
| ONZ P1–P3 | Stored CSV | 466 / 217 / 338 | n matches `onz_results.json`. ONZ remains **closed** and is excluded from the pilots |

**Per-trade fields.** Every EX1 row carries: entry and exit time, direction, entry and exit price, gross, cost, net,
R, exit reason and code reference.

**Gaps in the A/B rows.** These rows carry no gross, cost or exit price (only net R), so drift attribution is
unavailable for them.

### Environment
35 point-in-time features for 1,163 DEV sessions, each with an availability time:

| Group | Features | Known at |
|---|---|---|
| EX1 features | 13 | Their frozen decision times |
| Daily conditions, from the previous close | Returns over 1 / 5 / 20 / 60 / 252 sessions; drawdown; volatility percentile; M-R1 vol_state and long_trend; previous range | Previous close |
| Overnight segments | Asia return (18:00 → 02:00), Europe return (02:00 → 09:30) | 09:30 |
| Calendar | FOMC, NFP, CPI, 08:30 release, any release, options-expiry Friday and week, month end and start, first 5 sessions after a roll | In advance |

`attach()` refuses any feature whose availability time is after a trade's entry, any outcome-side field, and any
feature without an availability record.

---

## 3. Data-quality issues found

| Issue | Effect | Handling |
|---|---|---|
| **The LSE and CME tapes differ.** 9.7% of minute closes outside roll weeks differ by more than 1 tick. LSE volume is about 72% of CME. Value-area levels differ by more than 1 point on about 1 session in 6. About 1 Model B signal in 4 differs between tapes | Model A/B results do not transfer between vendors | C2 recomputes on CME (R0 step) |
| **Contract switch dates differ by vendor.** 36 of the 40 sessions with large tape differences fall in roll weeks | Roll weeks are not comparable | Already excluded from trading (roll window) |
| **The pickled CME grid lacks two E1 session rules** (cross-contract prior day; Databento-degraded days). Without them it produces 103 extra Model B signals | Unrecognised, this would have mixed rule sets | `store.cme_market_e1_rules()` applies them. Exact reproduction is tested |
| **Quarterly options-expiry Fridays are absent from the CME grid** (20 sessions, fewer than 380 regular-hours bars), plus Good Friday 2019 | Expiry-Friday conditions cover monthly expiries only (37 sessions) | Documented; C1-S2-a uses expiry **week** |
| **Few independent regimes.** One sustained 252-session down-trend day; about 6 drawdown episodes; 19 high-volatility spells | Volatility and drawdown conditions rest on few episodes | Episode-level statistics; no single year or episode may supply more than half the P&L |
| **Protected periods physically on disk:** LSE 2022–2026 parquet, the LSE grid pickle, the A/B VAL tables, 10 order-book pieces from 2022–2023, the E1 VAL windows | Accidental use would contaminate VAL or the holdout | Guard (§4). The LSE grid and the A/B file are loaded only through slicing loaders, which discard the protected rows before returning. Those rows are held in memory only during that slice |
| Previous-close features are missing for about 2–22% of sessions (more for the 252-session features in 2017) | 2017 is partly unclassifiable for trend and volatility conditions | Unclassified sessions are excluded from eligibility, never imputed |

---

## 4. Tests

### Engine suite (`tests/test_cee.py`, synthetic plus integrity)

**Protection guard.**
* Both denied files are refused, and the two slice-only files are refused through direct reads.
* All 10 order-book pieces from 2022 or later are refused, and earlier pieces are allowed.
* The date guard and the CSV reader refuse rows from 2022.
* The LSE loader returns DEV only (arrays truncated, swing lists dropped).
* The A/B loader returns DEV tables only.
* The trade store refuses protected dates.

**Leakage and point-in-time.**
* A feature known after entry is refused (e.g. or_width for S4 entering at 09:31). Hindsight fields and unknown
  features are refused.
* Daily conditions are **prefix-invariant**: perturbing every price after a session leaves all earlier rows
  unchanged.
* Tercile thresholds do not change when later data changes.

**Execution.**
* EX1 regeneration is exact.
* gross − cost = net.
* direction × (exit − entry) − commission = net.
* Limit-target exits carry no exit slippage; all others carry at least two ticks.
* Stress cost is applied per trade.
* The A/B recovery is exact.

**Statistical validity.**

| Test | Result | Requirement |
|---|---|---|
| 200 null datasets × 16 persistent conditions | Holm familywise false positives within the 8% Monte Carlo tolerance | ≤ 8% |
| "Promising" verdicts on the same nulls | Within the requirement, **only with the adjusted p** | ≤ 5% |
| Planted effect at the design smallest detectable effect | Detected | ≥ 75% of runs (nominal 80%) |
| Effect confined to one episode (the 2020 shock) | Rejected by the robustness rules | ≥ 90% of runs |
| Matched-frequency shift p under the null | Approximately uniform | — |
| Winner-versus-loser feature contrast under the null | Familywise false findings controlled | ≤ 10% |
| 60-session profitable-period scan | False alarms controlled | ≤ 8% |

**Registry and grading.**
* The ledger refuses duplicates and independent confirmation on used or seen slices. It allows development work on
  seen conditions.
* The mechanism registry requires at least two competing explanations, including statistical coincidence, each with
  a falsification test. It rejects any trading field.
* Unvalidated entries can never give a favourable-environment match, and entries stay invisible before
  `learned_at`.
* Exploratory evidence is capped at `PLAUSIBLE_MECHANISM` (and at `OBSERVED_CORRELATION` when no mechanism was
  prespecified).
* The C2 signal set regenerates exactly.

**End-to-end smoke test** (`tests/test_pilot_smoke.py`). The frozen C1 analysis runs on real dates, eligibility and
environment with **synthetic P&L** and one planted effect:
* all 16 conditions are graded;
* the planted condition reaches at least `PLAUSIBLE_MECHANISM`;
* no null condition reaches `SUPPORTED_MECHANISM_DEV`;
* at least 50 exploratory rows are written to the ledger;
* the chronological checks of exploratory findings are capped.

### Three defects the synthetic tests caught before any real run (fixed; disclosed)

**1. The robustness gate used raw p-values.**
* With 16 conditions, about 11% of pure-noise datasets produced a "promising" condition.
* **Fix:** `robustness_flags` now *requires* the multiplicity-adjusted p.
* The test also asserts that raw p would leak, so the requirement cannot be quietly removed.

**2. Episode checks were point-estimate checks.**
* "Leave each year out positive", "excluding 2020 positive" and "majority of episodes positive" each pass about half
  the time under noise. An effect confined to the 2020 shock passed all of them together in 12 of 30 runs.
* **Fix:** added three requirements:
  * no episode supplies more than 50% of the conditional P&L;
  * no year supplies more than 50%;
  * the episode-cluster bootstrap is significant.

**3. Episodes were defined by merging gaps.**
* A frequent condition (e.g. "no release day", 88% of sessions) became **one** episode.
* **Fix:** episodes are runs of on-sessions, cut into blocks of at most 20 sessions.

---

## 5. Proposed analyses (frozen) and estimated power

**Specifications:**
* `C1_SPEC.md`: 16 prespecified conditions, at most 4 per strategy;
* `C2_SPEC.md`: an R0 implementation and transfer check, then 5 prespecified conditions.

Both use:
* the same evaluator and evidence grading;
* exploratory discovery on 2017–2019 with a chronological check on 2020–2021, capped below supported status;
* the winner and loser investigation.

`C3_DEFERRED.md` preserves C3 unchanged.

### C1 power and sample (structural counts; trades counted by existence only)
The spread per trade comes from EX1's published intervals: S1 65.4, S2 33.4, S3 39.8, S4 53.9 points. MDE is the
smallest detectable difference at 80% power, in points per trade, under pilot Holm (m = 16) and family Holm
(m = 52).

| ID | Strategy | Frequency | Trades on / off | On-sessions 2017–19 / 2020–21 | Episodes | MDE pilot | MDE family |
|---|---|---|---|---|---|---|---|
| C1-S1-a | S1 | 0.34 | 281 / 556 | 151 / 145 | 148 | 17.1 | 18.9 |
| C1-S1-b | S1 | 0.09 | 88 / 857 | 53 / 38 | 91 | 26.2 | 28.9 |
| C1-S1-c | S1 | 0.32 | 263 / 571 | 158 / 115 | 176 | 17.4 | 19.2 |
| C1-S1-d | S1 | 0.36 | 300 / 543 | 158 / 152 | 205 | 16.8 | 18.6 |
| C1-S2-a | S2 | 0.19 | 188 / 779 | 112 / 76 | 42 | 9.7 | 10.7 |
| C1-S2-b | S2 | 0.33 | 289 / 581 | 160 / 129 | 183 | 8.6 | 9.5 |
| C1-S2-c | S2 | 0.09 | 91 / 876 | 53 / 38 | 91 | 13.2 | 14.5 |
| C1-S2-d | S2 | 0.34 | 296 / 564 | 151 / 145 | 148 | 8.6 | 9.5 |
| C1-S3-a | S3 | 0.35 | 359 / 905 | 132 / 168 | 136 | 8.9 | 9.8 |
| C1-S3-b | S3 | 0.33 | 408 / 863 | 156 / 132 | 196 | 8.6 | 9.4 |
| C1-S3-c | S3 | 0.88 | 1,234 / 177 | 492 / 363 | 113 | 11.4 | 12.6 |
| C1-S3-d | S3 | 0.34 | 422 / 844 | 150 / 145 | 196 | 8.5 | 9.4 |
| C1-S4-a | S4 | 0.90 | 538 / 61 | 325 / 213 | 65 | 26.0 | 28.7 |
| C1-S4-b | S4 | 0.20 | 108 / 422 | 47 / 61 | 63 | 20.8 | 22.9 |
| C1-S4-c | S4 | 0.64 | 339 / 193 | 183 / 156 | 64 | 17.4 | 19.2 |
| C1-S4-d | S4 | 0.27 | 143 / 384 | 86 / 57 | 67 | 18.9 | 20.8 |

### C2 power and sample (signals counted by existence; about 36% become trades)
The spread is 1.586 R per signal, with a clustering inflation of 1.2. One R is 12.5 points.

| ID | Frequency | Signals on / off | Episodes | MDE pilot (m = 5) | MDE family (m = 19) |
|---|---|---|---|---|---|
| C2-a open inside value | 0.29 | 1,270 / 2,144 | 218 | 0.36 R | 0.41 R |
| C2-b overnight range low | 0.35 | 1,330 / 1,715 | 140 | 0.37 R | 0.42 R |
| C2-c previous day rotational | 0.32 | 1,051 / 2,028 | 206 | 0.38 R | 0.44 R |
| C2-d no release | 0.89 | 3,036 / 378 | 114 | 0.55 R | 0.63 R |
| C2-e small gap | 0.34 | 1,401 / 1,644 | 192 | 0.36 R | 0.42 R |

**What the power table means.** The unconditional effects are about ±2 points per trade (EX1) and −0.05 to −0.2 R
(Model B). The pilots can detect only **large** conditional differences: about 9 points for S2 and S3, 17–29 points
for S1 and S4, and about 0.4 R for C2.
* **Most likely outcome:** "not supported". It must be read as **not detectable at this sample size**, not as
  "absent".
* **The descriptive investigations still give information beyond any test result:**
  * concentration;
  * periods;
  * drift attribution;
  * winners versus losers.

---

## 6. Independent validation periods

| Period and data | Held? | Cost (earlier quote) | Independent for |
|---|---|---|---|
| CME DEV 2017–2021 | Yes | $0 | **Nothing.** Every family has used it |
| CME VAL 2022–2023 | No (the LSE VAL held locally is protected) | about $2.56 | EX1 family (C1), academic-pilot families (C3). **Not** Model A/B: their LSE VAL outcomes were viewed |
| CME NQ 2010–2016, 1-minute | No | $9.05 | All families, C1–C3 |
| CME NQ 2010–2016, hourly | No | $0.739 | C3 partly. It is M-R2's discovery set, so shared accounting would be needed |
| Holdout 2024–2026 | Locked | — | Only a final frozen candidate, after an explicit owner unlock |
| Cross-market (ES and others) | No | Daily about $0.26, hourly about $4.51 (to re-quote) | Transfer tests, if a mechanism justifies them |

**Under the current authorisation every C1 and C2 result is DEVELOPMENT ONLY.**

---

## 7. Research limitations
* **One instrument and one rising market.** The 2017–2021 sample has almost no trailing-year decline, and 2020
  dominates several earlier results.
* **The data has been explored many times.** Prespecified tests on it are still development evidence.
* **Power is limited** (§5).
* **Order flow and positioning are unobservable.** No bid/ask, signed flow, options gamma or VIX, so liquidity and
  gamma explanations can only be tested through proxies (volume, expiry week).
* **The LSE trade rows lack** prices at exit and gross P&L: no drift attribution for Model A/B on LSE. C2's CME
  rows will carry R only, unless the R0 step adds prices.
* **Two extraction and grading thresholds are programme choices, not estimates:**
  * the 50% episode and year share;
  * the 15% frequency floor and the $1,000 per year floor.
* **Matched-frequency controls** re-time the condition. They do not create a new market, and cannot separate a
  condition from the regime it coincides with.

---

## 8. Approvals requested
1. **C1:** run `run_pilots.py c1` (DEV only) by creating `APPROVAL_C1.json`.
2. **C2:** run `run_pilots.py c2` (R0, then the conditions; DEV only) by creating `APPROVAL_C2.json`.
3. **Later, separately:** any independent-confirmation dataset (§6). None is requested now.
