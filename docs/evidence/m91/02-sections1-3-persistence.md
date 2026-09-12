# M91 Sections 1–3 — Execution State Taxonomy, Persistence and Transitions

Measured on the **clean varying subset**: XAU/USD ticks with Artifact A
(2026-06-22 → 2026-06-25) removed and the 531 pinned constant-spread stretches
removed. See `01-section0-integrity.md` for why both exclusions are mandatory.

| Sample | Ticks | Share |
|---|---|---|
| Raw (non-null bid/ask) | 9,554,534 | 100% |
| − Artifact A | 8,605,401 | 90.1% |
| − pinned stretches | **2,456,557** | **25.7%** |

The varying subset spans 13 contiguous segments. Its quote-unchanged rate is
**0.0895** — the spread changes on 91% of ticks — against 0.740 on the pooled
clean sample. This is the portion of the feed that carries real tick-level
spread information.

Reproduce: `scripts/research/m91/varying_subset.py`, `markov_memory.py`.

---

## Section 1 — Execution state taxonomy

Thresholds are the p75 and p90 of the **empirical spread distribution of the
varying subset**. No constant is invented, searched or tuned.

| State | Rule | Threshold | Occupancy |
|---|---|---|---|
| `NORMAL_EXECUTION` | spread ≤ p75 | **≤ 0.63** | **76.45%** |
| `ELEVATED_COST` | p75 < spread ≤ p90 | 0.63 – **0.70** | **14.37%** |
| `STRESSED_EXECUTION` | spread > p90 | > 0.70 | **9.18%** |

**Occupancy is not 75/15/10 despite percentile thresholds** because the spread
is discrete to 0.01 and heavily tied: a single value can straddle a percentile.
Reported as measured.

**The states are 0.07 units apart.** On a ~$4,141 instrument the whole
NORMAL→STRESSED span is 0.0017% of price. Whether a 0.07 difference in quoted
spread is economically meaningful is a **cost-modelling question for M92**, not
something M91 asserts. What M91 establishes is that the states are *statistically
real and persistent*, which is a prerequisite for that question mattering.

---

## Section 2 — Persistence

### 2.1 Tick-time

P(state unchanged after k ticks), varying subset:

| k | NORMAL | ELEVATED | STRESSED |
|---|---|---|---|
| 1 | 0.9279 | 0.5171 | 0.6922 |
| 5 | 0.9062 | 0.4300 | 0.6065 |
| 30 | 0.8795 | 0.3523 | 0.5102 |
| 60 | 0.8650 | 0.3145 | 0.4612 |
| *unconditional occupancy* | *0.7645* | *0.1437* | *0.0918* |

Lift over occupancy at k = 60: NORMAL **1.13×**, ELEVATED **2.19×**,
STRESSED **5.02×**.

### 2.2 Wall-clock (pooled clean sample, for horizon interpretation)

| horizon | NORMAL | ELEVATED | STRESSED |
|---|---|---|---|
| 1 s | 0.9760 | 0.8692 | 0.7759 |
| 10 s | 0.9677 | 0.8561 | 0.7043 |
| 60 s | 0.9559 | 0.8406 | 0.6173 |
| 300 s | 0.9464 | 0.8115 | 0.5510 |

These are computed on the pooled clean sample and are therefore **inflated by
the pinned stretches**; they are reported only to show that decay is monotone
in wall-clock time as well as tick time, not as magnitudes to rely on.

**H2 (monotone decay): CONFIRMED.** All three states decay monotonically in k,
in both tick time and wall-clock time, with no exception.

---

## Section 3 — Transition dynamics

### 3.1 One-step transition matrix (varying subset)

| from \ to | NORMAL | ELEVATED | STRESSED |
|---|---|---|---|
| **NORMAL** | 0.9279 | 0.0622 | 0.0099 |
| **ELEVATED** | 0.3387 | 0.5171 | 0.1442 |
| **STRESSED** | 0.0702 | 0.2376 | 0.6922 |

The matrix is strongly diagonal-dominant, and the off-diagonals are ordered:
direct NORMAL↔STRESSED transitions are rare (0.0099, 0.0702) relative to
transitions through ELEVATED. Execution state moves through the intermediate
state rather than jumping.

### 3.2 The decisive test — memory beyond first-order Markov

If execution state were a first-order Markov chain with the matrix above, its
k-step behaviour would be exactly P^k. That chain **forgets the state entirely
by k = 30**: P³⁰ reproduces the unconditional occupancy to four decimals.

| k | state | empirical | Markov P^k | excess | occupancy |
|---|---|---|---|---|---|
| 1 | NORMAL | 0.9279 | 0.9279 | +0.0000 | 0.7645 |
| 1 | ELEVATED | 0.5171 | 0.5171 | +0.0000 | 0.1437 |
| 1 | STRESSED | 0.6922 | 0.6922 | +0.0000 | 0.0918 |
| 5 | NORMAL | 0.9062 | 0.8142 | **+0.0920** | 0.7645 |
| 5 | ELEVATED | 0.4300 | 0.1824 | **+0.2476** | 0.1437 |
| 5 | STRESSED | 0.6065 | 0.2641 | **+0.3423** | 0.0918 |
| 30 | NORMAL | 0.8795 | 0.7646 | **+0.1150** | 0.7645 |
| 30 | ELEVATED | 0.3523 | 0.1437 | **+0.2086** | 0.1437 |
| 30 | STRESSED | 0.5102 | 0.0920 | **+0.4182** | 0.0918 |
| 60 | NORMAL | 0.8650 | 0.7645 | **+0.1005** | 0.7645 |
| 60 | ELEVATED | 0.3145 | 0.1437 | **+0.1708** | 0.1437 |
| 60 | STRESSED | 0.4612 | 0.0918 | **+0.3694** | 0.0918 |

The k = 1 excess is exactly zero by construction — the empirical and Markov
matrices are the same object at one step. That it comes out at +0.0000 to four
decimals is an implementation check, not a result.

At k = 30, empirical STRESSED persistence is **5.5× the Markov prediction**
(0.5102 vs 0.0920). At k = 60 it is **5.0×** (0.4612 vs 0.0918).

**Execution state is not a Markov chain. It has long memory.** Knowing the
state 60 ticks ago carries information that the one-step dynamics cannot
account for.

This test needs no permutation, no simulation and no tuning parameter — only
matrix exponentiation of the empirical one-step matrix.

### 3.3 Run-permutation null

Secondary test. Runs of identical state are permuted within segments,
preserving the marginal distribution and the full run-length distribution, and
destroying only the arrangement of runs.

| k | NORMAL | ELEVATED | STRESSED |
|---|---|---|---|
| 1 | inside | inside | inside |
| 5 | **above** | inside | **above** |
| 30 | **above** | **above** | **above** |
| 60 | **above** | **above** | **above** |

**This null is biased upward at short k and must not be read at k = 1.**
Permuting runs of a three-valued series can place two same-valued runs
adjacent, merging them and raising the null's own one-step persistence above
the observed value. The bias decays with k, which is why k = 30 and k = 60 are
clean. The Markov test in §3.2 has no such bias and is the primary evidence.

---

## Hypothesis status

| # | Hypothesis | Status |
|---|---|---|
| H1 | Execution state is persistent | **CONFIRMED** — diagonal ≫ occupancy at every horizon; lift 5.0× for STRESSED at k=60 |
| H2 | Persistence decays monotonically with k | **CONFIRMED** — monotone in tick time and wall-clock time, 3/3 states, no exception |
| H3 | Persistence exceeds a null | **CONFIRMED** — exceeds first-order Markov by 5.5× at k=30; exceeds run-permutation null at k≥30 in all states |
| H4 | Transition matrix stable across months | **NOT YET TESTED** |
| H5 | State propagates across instruments | **NOT YET TESTED** — cross-market pull in progress |
| H6 | Not an artifact of a single episode | **CONFIRMED BY CONSTRUCTION** — the episode is excluded; the result is measured on data that excludes it entirely |

## What this does not say

- Nothing about price direction, return, or profitability. No such quantity was
  computed.
- Nothing about whether a 0.07-unit spread difference is economically material.
- The magnitudes are specific to LSE's XAU/USD feed over 2026-05-19 →
  2026-08-07, on the 25.7% of ticks that survive both integrity exclusions.
- Only one instrument and one 81-day span. H4 and H5 are the checks that would
  make the result general, and they are not done yet.
