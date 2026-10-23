# AREE C3 — Preregistration (FROZEN FOR REVIEW): Gold Failed Breakout, DOC-24 canonical

**Status: FROZEN FOR REVIEW. Not approved, not run.**
- This file's sha256 is pinned in `c3_run.PREREG_SHA`.
- `c3_run.py run` refuses before loading any data unless
  `AREE_C3_APPROVED` equals that sha.
- No historical outcome (no fill, no return, no R) has been computed for
  any C3 candidate.

**Evidence ceiling: EXPLORATORY.** `guard2` (ADR-0067) classifies gold
2016–2022 intraday as SEEN. Confirmation is impossible on any 2008–2022
gold data:
- 2009–2015 is RESERVED (R02), and it is also SEEN in US hours through
  GLD (RE-21).

Confirmation is forward-only, under a separate future preregistration.

**Owner rulings incorporated:** G1, G2 and G3 (Decision A,
2026-10-23). **Two items still need the owner before approval:**
- **Q1, the regime timeframe** (§1).
- **Q2, whether a run is worth its cost, given the power** (§5.4).

## 1. Specification: canonical code, unchanged

| element | value |
|---|---|
| Strategy | `aurum_core.strategies.failed_breakout.FailedBreakoutStrategy`, `0.1.0-research` (Milestone 6), DOC-24 spec v0.1.0-PROPOSED, imported read-only, **never modified** |
| Parameters | DOC-24 §11 defaults (FP-1201..1214), as `parameters.PARAMETER_SPECS` declares them. `atr_floor` = 0, the code's honest "never filters" placeholder (OD-2 open) |
| Rules | levels D-01/D-02/D-03, sweep SW-01..04, rejection RJ-01, retest RT-01, trigger TR-01, entry E-01, stop S-01, target T-01 (1.5R), duplicates and attempts: exactly as the canonical code implements them |
| Features | `intelligence.engine` feature specs, unchanged: ATR(14) and rolling features on 5m, plus EMA(50) on 600 hourly candles (`EMA_BURN_IN_MULTIPLE` 12) |
| Regime gate | R-01 allows `balanced_range` or `compression` only, from `RegimeEngine` v1 (DOC-10 0.2.0 research-default thresholds, unvalidated) |
| **Regime timeframe (Q1)** | **DOC-24 §3 names a 15m regime. The live coordinator classifies the regime from the *event-timeframe* (5m) feature vector.** The adapter follows the live code (5m). This choice changes which candidates exist. **The owner must confirm 5m (live) or rule 15m before approval.** A 15m ruling means a re-freeze |
| Instrument | XAU/USD 5m, vendor candles as served (no fill, no adjustment); 1h candles for the EMA |

## 2. Hypotheses: bounded

| id | hypothesis | role |
|---|---|---|
| **H-C3-1** | The canonical rule (CANONICAL variant: DOC-24 exits plus the G2 mask) has net expectancy > 0 R per trade at base cost | primary (Holm k = 2) |
| **H-C3-2** | The same rule with the scope-conformant intraday exit (INTRADAY_1655) has net expectancy > 0 R at base cost | primary (Holm k = 2) |

The owner's research dimensions are **descriptive breakdowns**, fixed
here. They are not filters, not optimised, and no conditional policy is
formed from them:
- direction;
- regime label;
- trigger session (`intelligence.sessions.classify_session`);
- trigger hour (ET);
- bars from sweep extreme to rejection;
- bars from rejection to retest;
- ATR/price tercile;
- exit reason;
- stop gap-through (yes/no).

**Omitted, with reason:** *level kind* and *sweep magnitude*. The
canonical `SetupCandidate` does not expose the reference level or its
kind. Deriving them would re-implement DOC-24 outside the canonical
code, which the owner forbade.

**Robustness** is reported on VALIDATION and never selected:
- one-at-a-time DOC-24 §11 endpoints:
  - `min_sweep_atr` 0.05 / 0.40;
  - `max_sweep_atr` 0.8 / 3.0;
  - `sweep_timeout` 3 / 12;
  - `retest_window` 6 / 24;
- that gives 8 cells. The plateau statistic is the share of cells with
  the primary's sign;
- **no cell may replace the defaults.**

## 3. Partitions and exposure

| partition | dates | guard2 status | use |
|---|---|---|---|
| DISCOVERY | 2016-01-01 → 2019-12-31 | SEEN (C05) → EXPLORATORY | estimate, reported, never gated |
| VALIDATION | 2020-01-01 → 2022-12-31 | SEEN (C05) → EXPLORATORY | one read; the primary test |
| R02 reserve | 2009-01-01 → 2015-12-31 | RESERVED (C06), and SEEN through GLD (C05) | refused by `c3_guard` and `guard2`; never fetched (family floor 2016) |
| — | 2023-01 → 2026-09 | CONSUMED (C02) | refused |
| FORWARD | ≥ 2026-10-01 | FORWARD (C03) | future confirmation only |

**Three guards run before any fetch:** `lse.guard`,
`c3_guard.check_partition` and `guard2.check` (with the declared FX-fix
exclusion).

**Warm-up:**
- VALIDATION warms up on 2019 (DISCOVERY) candles.
- DISCOVERY 2016 starts cold. The 1h EMA needs 600 hourly candles, so
  the regime is `uncertain` (R-01 NoTrade) for about the first five weeks
  of 2016.

## 4. Governance and execution rules (owner Decision A, as implemented)

### G1: time exit (`c3_exec.py`)

- **CANONICAL**:
  - DOC-24 exits (stop, target) plus the G2 mask;
  - it may hold overnight;
  - it is **research-only**;
  - nights held past 17:00 ET pay the published FTMO swap (P910).
- **INTRADAY_1655**: CANONICAL rules, plus:
  - flat at the close of the last bar ending at or before 16:55 ET;
  - no entries from 16:55 to 18:00 ET.

  No position ever crosses the 17:00 ET daily break. This is tested
  across both US DST transitions, and across data gaps.

### G2: FX-fix mask (15:30–16:30 Europe/London; `c3_guard`, `c3_exec`)

- **Prices are never withheld from signal inputs.** Removing them would
  create artificial discontinuities and false session highs and lows.
- **Instead:**
  - a candidate is **not traded** (`MASK_SIGNAL`) if its level candle
    is masked, or if its formation span (sweep extreme → trigger, gaps
    included) overlaps the mask;
  - **no entry** if the first exposure bar is masked (`MASK_NO_ENTRY`);
  - an open position is **closed at the close of the last bar before
    the mask** (`MASK_FLAT`), even when the mask falls inside a data gap.
- **Disclosed, unavoidable residue:** ATR(14), the rolling features and
  the 1h EMA are computed over windows that may include fix-window
  prices. That is indirect use of fix-window prices as conditioning
  information, never as a trade.
- **This exclusion does not establish independence from PEI-Q1.**

### Interaction between G1 and G2 (owner's question)

- The mask forces **every** position flat once a day at:
  - **10:30 ET** in normal weeks;
  - **11:30 ET** in the two DST-mismatch periods (US on summer time,
    UK not yet, in March; UK back on winter time, US not yet, in
    October/November).
- So the 16:55 ET exit binds only for trades entered **after** the mask.
- The "canonical" variant is therefore **not purely canonical**. It can
  hold overnight only from a post-mask entry until the next day's mask.
- The two exits are compatible:
  - the mask ends at 16:30 London, before 16:55 ET, in every DST
    regime;
  - neither can create a position the other forbids.

### G3: fills (5-minute OHLC simulation, NOT tick-accurate)

- **Entry:**
  - the candidate's entry price (trigger close ± 0.10 ATR), at the
    trigger close `t`;
  - **or the first bar's open if that is worse** (never better);
  - plus half the round-trip spread.
- **Stop:**
  - triggered at or through the stop;
  - a bar that **opens beyond the stop fills at the open**, never at the
    unavailable stop price;
  - then half the spread plus the stop-slippage scenario.
- **Target:** only on a **strict exceed** (a touch is not enough), and
  filled at the target, never at a better open.
- **Ambiguous bar** (stop and target both reachable): the stop.
- **Units:**
  - R is in **planned** risk |entry − stop|, fixed ex ante;
  - holding is measured from `t` to the exit bar's close;
  - END_OF_DATA exits are reported separately.

## 5. Statistics

### 5.1 Primary

- **Unit:** the trade, in R.
- **Test:** one-sided t of the mean net R at **base** cost in
  VALIDATION.
  - The SE is clustered by London trading date.
  - Holm over H-C3-1 and H-C3-2.
- **CI:** month-block bootstrap (2,000 resamples, seed 20261023).
- DISCOVERY is evaluated first, and its estimates are reported, not
  gated.

### 5.2 Controls (the real rule must beat both at p < 0.05)

- **(a) Random direction.**
  - Each trade's geometry is mirrored about the entry: same risk, 1.5R
    target, other side.
  - 1,000 draws mixing real and mirrored trades at random.
  - p = share of draws whose mean ≥ the real mean.
- **(b) Random time** (replaces the draft's stale-level control).
  - Same direction, same stop and target distances in bp, entered at a
    uniformly drawn ELIGIBLE 5m bar with the same ET hour, in the same
    partition.
  - 200 draws.
  - **Why replaced:** a stale-level control needs the canonical level
    detection to run on shifted inputs, which would change canonical
    inputs.
  - Random time tests the same question: does the setup's timing carry
    information beyond its geometry?

### 5.3 Verdict: five levels, kept separate (owner Decision E)

| level | rule |
|---|---|
| 1 predictability | SUPPORTED (EXPLORATORY) only if Holm p < 0.05 **and** both controls are beaten. Otherwise UNDERPOWERED when MDE = 2.80 × clustered SE > 0.10 R (no claim either way), else NOT SUPPORTED |
| 2 implementation | PROVISIONAL: in-memory adapter, not production-equivalent |
| 3 cost viability | NOT ESTABLISHED unless level 1 is supported. Then base **and** conservative must both be > 0 |
| 4 independent validation | NONE (SEEN data). Forward only |
| 5 prop compatibility | descriptive only, never assessed without a validated edge |

**Fixed effect target (MP-6, cost-independent): +0.10 R per trade,
gross.**

### 5.4 Power from the signals-only audit (no outcomes; `c3_signals.json`)

| | DISCOVERY 2016–19 | VALIDATION 2020–22 |
|---|---|---|
| 5m decision steps | 282,885 | 212,911 |
| R-01 regime rejections | 264,534 (93.5%) | 198,126 (93.1%) |
| Candidates emitted | 155 | 130 |
| Pre-entry ELIGIBLE (both variants) | 130 (23 MASK_SIGNAL, 2 MASK_NO_ENTRY) | 113 (17 MASK_SIGNAL) |
| Per year | ~32 | ~38 |
| Distinct trigger dates | 138 | 114 |
| Decision-time availability violations | 0 | 0 |
| Determinism (first 2,000 steps twice) | identical | identical |

**MDE:** with per-trade SD ≈ 1.25 R and n ≈ 113, the MDE (80% power,
one-sided α 0.025) is **≈ 2.80 × 1.25 / √113 ≈ 0.33 R**, which is
**3.3× the 0.10 R target**. Reaching 0.10 R needs about 1,200
validation trades, which would take about 30 years of XAU/USD at this
frequency.

**Q2, owner decision:**
- A run can only detect an effect of about a third of an R per trade.
- That would be an implausibly large first-try edge. P-05: a large edge
  on the first try is more likely a bug.
- The likely outcome is "UNDERPOWERED: no claim either way".
- **AREE's recommendation:**
  - do **not** spend owner attention approving this run for an
    inferential answer;
  - either:
    - (a) approve it explicitly as a **descriptive** run (breakdowns,
      cost and frequency facts), accepting it cannot answer H-C3-1/2;
      or
    - (b) close C3 as **underpowered by design** (DOC-24's R-01 gate
      on a 5m regime admits about 6.5% of bars).

## 6. Execution-cost model (labelled)

| component | value | status |
|---|---|---|
| XAU/USD spread, NY 09:30–16:00 ET | 0.27 bp (10:00–11:00); 0.55 bp (09:30–09:35); base uses 0.27 | MEASURED, P831 |
| FTMO XAUUSD commission | 0.28 bp round trip | PUBLISHED, P910 |
| Base round trip inside NY hours | 0.55 bp | measured + published |
| Outside 09:30–16:00 ET | **UNMEASURED.** Scenarios: base ×1, conservative ×3, stress ×6 | ASSUMED |
| Stop slippage | 0 / 0 / 0.5 / 2 bp (gross / base / conservative / stress) | ASSUMED |
| Swap (CANONICAL only, per night past 17:00 ET) | long −5.49%/yr, short −0.37%/yr | PUBLISHED, P910 |

The break-even round-trip cost is reported in bp. Results are shown in
R.

## 7. Prop-rule feasibility (descriptive only)

- FTMO XAUUSD intraday is allowed. INTRADAY_1655 respects the daily
  break.
- Frequency is about 38 eligible setups a year (VALIDATION). **Frequency
  is not evidence of profitability**, and no pass probability is
  computed.

## 8. Data and harness evidence

### 8a. Provenance (`c3_provenance.json`, 2016–2022, no signals or outcomes)

- XAU/USD 5m: 495,796 rows; 0 duplicates, 0 OHLC violations, 0 off-grid
  timestamps.
- Clock: lag 0 versus GC.F in 210/210 sampled weeks.
- The mask removes 4.4% of bars.
- **Still open:** the XAU/USD candle price type (bid / mid / last).
  Costs treat it as mid.

### 8b. Adapter acceptance (`tests/test_aree_c3_adapter.py`, 46 tests; synthetic data and fixtures only)

| gate | result |
|---|---|
| 1 canonical fixtures | all 9 canonical outcomes (short, long, regime incompatible, regime unavailable, missing ATR, ATR floor, no sweep, awaiting trigger, expiry) reproduced **identically** through the in-memory views. The adapter's FeatureVector equals the canonical `FeatureEngine.evaluate` output (storage stubbed) at sampled times |
| 2 replay parity | **NOT AVAILABLE.** No Postgres or TimescaleDB, and installing them is a global change. Classified **PROVISIONALLY VERIFIED, NOT PRODUCTION-EQUIVALENT** |
| 3 future corruption | poisoning every candle after a cut leaves every earlier decision identical: adapter level (regime and features), and strategy level with a compatible regime and a live setup |
| 4 decision-time inputs | max close served ≤ t at every step (synthetic), and 0 violations in 495,796 real steps |
| 5 time and mask boundaries | mask on/off across both UK and both US 2018 DST transitions and both mismatch periods. The 16:55 ET deadline across the US transitions; no entries 16:55–18:00 ET |
| 6 conservative fills | gap-through stop at the worse open; stop on touch; target only on strict exceed; ambiguous bar → stop; entry never better than the open; costs monotone. 600 random entries × 2 variants on synthetic data with random gaps: INTRADAY never crosses 17:00 ET or the mask, including across data gaps |
| 7 determinism | repeated runs identical (synthetic). The real first 2,000 steps are identical in both partitions |

**Pipeline gates deliberately not mirrored** (outside DOC-24 §12): the
registry eligibility state, news, risk sizing and ranking, and the L2
"verified" filter.

## 9. Exact command (only after owner review and the Q1/Q2 rulings)

```
cd apps/core/scripts/research/aree
AREE_C3_APPROVED=<sha256 of this file> ../../../.venv/bin/python c3_run.py run
```

`run` regenerates the candidates and **refuses** if their sha256 differs
from `c3_signals.json`.
