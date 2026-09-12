# M91 Section 0 — Data Integrity: Two Encoding Artifacts in the LSE Spread Series

**Status of this document:** it corrects M90. Two of M90's findings are
**RETRACTED** and one is **CONFIRMED**. Details in §5.

All numbers below are reproducible from:
`scripts/research/m91/integrity.py`, `mode_separation.py`, `change_timing.py`,
`clean_baseline.py`, run against the 9,554,534-tick XAU/USD sample
(2026-05-19 → 2026-08-07).

---

## 1. Why this section exists

M91 was briefed on the premise that *"M90 established: spread is bimodal."*
Before measuring persistence, M91 checked whether the second mode is a market
condition or a property of the data. It is a property of the data.

M90's own month table already contained the signal, under-weighted at the time:

| Month | median | p75 | p90 | max |
|---|---|---|---|---|
| 2026-05 | 0.610 | 0.620 | 0.640 | **0.860** |
| 2026-06 | 0.660 | **2.490** | **2.870** | 3.010 |
| 2026-07 | 0.580 | 0.610 | 0.637 | 1.120 |
| 2026-08 | 0.542 | 0.627 | 0.712 | 0.855 |

The wide mode does not occur outside June 2026 at all.

## 2. Artifact A — the 2026-06-22 → 2026-06-25 window

### 2.1 It is one contiguous block, entered and left exactly once

Across 9,554,534 ticks the series crosses between the narrow and wide modes
**twice**: once in, once out. The wide block runs
**2026-06-22 00:00:00 → 2026-06-25 end of day**, contains 949,133 ticks, and
**100.0%** of the ticks inside it are wide. No tick outside it is wide.

A market that widens and tightens with news and session produces thousands of
crossings. Two is a step function.

### 2.2 It begins at the first tick after a 10.25-day hole

| Gap | From | To |
|---|---|---|
| 5.63 d | 2026-06-04 08:51 | 2026-06-10 00:00 |
| **10.25 d** | **2026-06-11 17:57** | **2026-06-22 00:00:00** |
| 4.65 d | 2026-07-17 08:22 | 2026-07-22 00:00 |

The wide mode starts on the first tick after the largest hole in the sample, at
exactly 00:00:00.

### 2.3 The two modes have zero overlapping density — decisive

| | value |
|---|---|
| Maximum spread outside the window | **1.12** |
| Minimum spread inside the window | **2.03** |
| Ticks outside the window ≥ 2.03 | **0** |
| Ticks inside the window ≤ 1.12 | **0** |
| Longest run of empty histogram bins | **0.90 units** (1.13 → 2.02) |

Density around the hole (spread → tick count):

```
1.11        1        2.03    8,588
1.12        1        2.04   13,887
1.13 … 2.02 all zero  2.05   11,781
```

Across 9.55M observations a continuously-quoted market cannot skip a 0.90-wide
band of spread values. Widening passes through the intermediate values.

### 2.4 Inside the window, intraday structure disappears

Coefficient of variation of the mean-spread-by-UTC-hour profile:

| | CV |
|---|---|
| Inside the window | **0.0127** |
| Outside the window | **0.0346** |

Outside, the profile shows the normal liquidity cycle — tighter through
London/NY (0.575–0.585 at hours 14–19), wider at the Asia open and the rollover
(0.599–0.609 at hours 0 and 20). Inside, the spread sits on a flat pedestal at
2.50–2.64 across every hour. A stress episode *amplifies* the intraday cycle;
it does not erase it.

### 2.5 EUR/USD over the identical days shows nothing

EUR/USD ticks were pulled for 2026-06-10 → 2026-06-24, spanning the window.

| | n | median spread | max |
|---|---|---|---|
| Inside 06-22…06-24 | 127,901 | 0.000080 | 0.000920 |
| Outside | 374,905 | 0.000080 | 0.000920 |
| **Ratio inside/outside** | | **1.0000** | |

While XAU/USD spreads rose 4.3×, EUR/USD was **unchanged to four significant
figures**. A market-wide liquidity event does not leave the most liquid FX pair
untouched.

### 2.6 Verdict on Artifact A

| Test | Pre-registered? | Result | Signature |
|---|---|---|---|
| T1 boundary sharpness | yes | 2 crossings in 9.55M ticks | **ARTIFACT** |
| T2 spread quantisation | yes | both modes on the same 0.01 grid | market |
| T3 mid continuity | yes | **void** — boundary coincides with a 10.25-day hole | uninformative |
| T4 bid/ask symmetry | yes | **void** — same reason | uninformative |
| T5 volatility coupling | yes | ρ = 0.163 all hours; undefined within (zero variance) | weak |
| T6 cross-instrument | yes | EUR/USD ratio exactly 1.0 | **ARTIFACT** |
| P1 density hole | **no — post-hoc** | 0.90-wide zero-density gap, 0 overlap either way | **ARTIFACT** |
| P2 intraday structure | **no — post-hoc** | CV 0.0127 vs 0.0346 | **ARTIFACT** |

**Honest accounting of the pre-registration.** The pre-registered rule was
"if ≥3 of T1–T6 show the artifact signature, treat the window as contaminated."
Only T1 and T6 fired, so **the rule as written did not reach its threshold.**
The rule was badly designed: it did not anticipate the 10.25-day hole, which
makes T3 and T4 structurally incapable of discriminating, and T2/T5 are weak
discriminators. The two decisive tests (P1, P2) were added afterwards and are
labelled post-hoc here and everywhere they are used.

P1 is not a statistical judgement call. Zero density across 0.90 units of
spread with 9.55M samples, combined with EUR/USD showing a ratio of exactly
1.0 over the same days, is a physical impossibility for a single quoting
process. **The window is excluded from all M91 analysis.**

Mechanism is **UNKNOWN**. The most likely explanation is that LSE backfilled
2026-06-22 → 2026-06-25 from a different liquidity provider or venue after the
10-day outage, but nothing in the API or dataset documentation states this, and
no field in the response distinguishes the two periods. Recorded as UNKNOWN,
not asserted.

---

## 3. Artifact B — pinned constant-spread stretches on exact hour multiples

Found while checking the mechanical baseline for persistence, not anticipated
in the pre-registration.

The quote-unchanged rate on the clean sample is **74.0%**, but the
identical-spread run length has median 1, p90 1, p99 3 — and a maximum of
**47,262**. The 74% is produced by a few hundred very long stretches, not by
ordinary stickiness.

**531 stretches hold 6,148,844 ticks — 71.45% of the clean sample.** Their
durations:

| Duration | Count |
|---|---|
| exactly 60.0 min | 368 |
| exactly 120.0 min | 70 |
| exactly 180.0 min | 24 |
| exactly 240.0 min | 7 |
| exactly 300.0 min | 3 |
| 3004.9 min (weekend-spanning) | 3 |
| hour multiples offset by the 65-min daily break (55.1, 65.8, 65.9, 115.1, 124.9, 184.9) | ~50 |

Alignment to an integer number of hours:

| Within | Stretches |
|---|---|
| **6 seconds** | **465** |
| 5 minutes | 61 |
| under 1 h | 4 |
| other | 1 |

465 of 531 stretches are within **six seconds** of an exact integer number of
hours, and the 15 longest all begin exactly at HH:00:00. A market does not hold
its spread constant for exactly 60.000 minutes, 368 separate times.

**This is an encoding property of the LSE feed**: for a substantial fraction of
hours, one spread value is stamped across every tick in the hour. Note it is
*not* a uniform hourly encoding — only 1.94% of all spread changes fall on
minute 00, and outside the pinned stretches the spread changes on 91% of ticks.
The feed is a **mixture** of genuine tick-level spread data and hour-stamped
constants.

**Consequence:** any tick-level statistic computed on the pooled series
measures the encoding. M91 measures execution-state dynamics on the
**varying subset only** — the 2,456,557 ticks (28.55%) outside the pinned
stretches, where the quote-unchanged rate is 0.0895.

---

## 4. Coverage is incomplete for both instruments

The XAU/USD export has holes of 5.63 d, 10.25 d and 4.65 d. EUR/USD over
2026-06-10 → 2026-06-24 returned 06-10, 06-11, 06-12, 06-14, 06-15, 06-16,
06-17, 06-22, 06-23 — missing 06-18, 06-19 and 06-21. The gaps differ between
instruments, so they are not market closures.

**VERIFIED:** LSE historical tick exports have incomplete day coverage, and the
missing days differ by instrument. Any study assuming contiguous tick coverage
must check for holes first. Cause **UNKNOWN**.

---

## 5. Corrections to M90

M90's spread distribution was computed on the pooled sample including
Artifact A.

| Statistic | M90 (contaminated) | M91 (clean) | M90 overstates |
|---|---|---|---|
| median | 0.6000 | **0.6000** | 0.0% |
| p75 | 0.6400 | **0.6300** | 1.6% |
| p90 | 0.9000 | **0.6600** | 36.4% |
| p95 | 2.7500 | **0.6750** | **307.4%** |
| p99 | 2.9500 | **0.8260** | 257.1% |
| max | 3.0100 | **1.1200** | 168.8% |

Clean sample: n = 8,605,401, min 0.1710, mean 0.5893.

| M90 finding | M91 status |
|---|---|
| Measured round-trip friction has median **0.60** against a configured 0.25 — the configured constant is **2.4× too low** | **SURVIVES.** The median is identical on clean data; the artifact sits entirely in the upper tail. |
| The spread distribution is **bimodal** | **RETRACTED.** The second mode is Artifact A. The clean distribution is unimodal: p99 = 0.826, max = 1.12. |
| Tail friction reaches **p95 = 2.75** | **RETRACTED.** Clean p95 = 0.675. |
| `state_occupancy` (compression / normal / expansion) and the trailing z-scores | **RETRACTED.** Computed on the contaminated pool; the 250k-block trailing reference had whole blocks inside Artifact A. |

M90's headline — that the configured 0.25 round-trip cost understates measured
quoted friction by roughly 2.4× — is unaffected. Its tail and regime claims are
withdrawn.

### 5.1 M90's tick count — reconciled

M90 reported n = 9,554,056 against 9,554,537 rows in the files. The difference
is fully accounted for:

| | Rows |
|---|---|
| Rows in files | 9,554,537 |
| − null bid or ask | 3 |
| − **exact duplicates** `(ts, bid, ask)` | **478** |
| = M90's n | **9,554,056** |

M90 deduplicates on the `(ts, bid, ask)` triple; the 478 rows are byte-identical
repeats of a tick already present. M90's count is correct and deliberate.
**Nothing to fix.**

Two notes follow from it. First, the LSE export contains a small number of
exactly duplicated tick rows (0.005%) — worth knowing for any ingestion that
assumes uniqueness. Second, the M91 scripts do **not** deduplicate and therefore
work from 9,554,534 ticks rather than 9,554,056. The 478-row difference is
0.005% of the sample and changes no reported figure, but the two milestones'
counts differ for this reason and not by error.

---

## 6. Effect on M91's brief

The brief's premise — *"M90 established: spread is bimodal"* — is **FALSIFIED**.

M91's question survives and is sharper for it. On the clean varying subset the
spread is a tight, unimodal, genuinely tick-varying series, and the question
"does execution state persist?" can be asked without an artifact dominating the
answer. Results in `02-sections1-3-persistence.md`.
