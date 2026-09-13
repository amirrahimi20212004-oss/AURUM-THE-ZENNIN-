# M92 Part 1 — Finding Inventory, M76–M91

Every finding the programme has produced, with what it originally claimed, what
is left of it, and how confident that is.

**Findings are separated by kind, because the invariance matrix does not apply
to all of them.** A claim about the market can fail a cross-instrument test. A
claim about Aurum's own measurement apparatus cannot — it is either true of the
apparatus or not. Conflating the two would either exempt edges from testing or
subject arithmetic to a cross-regime check it has no meaning under.

| Class | Meaning | Subject to the 8-branch matrix? |
|---|---|---|
| **A** | Candidate edge — a claim about the market that could be traded | **Yes** (Part 2) |
| **B** | Measurement fact about Aurum's own pipeline | No — verified or not |
| **C** | Data-quality fact about a vendor | No — verified or not |
| **D** | Retracted or superseded | No |

---

## Class A — candidate edges

### F-01 · `distance_from_prev_low` → negative forward return

| | |
|---|---|
| Milestone | M82 (discovered), M83 (stress-tested) |
| Original statistic | IC −0.01359 (h=3), −0.01124 (h=12), n = 243,676 |
| Original significance | ~2.7× its block-permutation ceiling at h=3 |
| Original mechanism | Roll (1984) bid-ask bounce |
| **Validation status** | **ARCHIVED** |
| **Current explanation** | **Unknown.** The mechanism was falsified; nothing replaced it. |
| **Current confidence** | **Low** — the effect is real and replicated; nothing about *why* is known, and it is untradeable |

Kill rules fired: **KR-1** (sign reversal — OTC vs exchange, `london_ny_overlap`,
NAS100's only non-NY partition), **KR-2** (below its own noise ceiling from
h=72), **KR-5** (4.2×–35.0× short at measured cost).

Survives: **KR-3** (price definition — M92 Part 3, max 3.07% attenuation).

### F-02 · `distance_from_prev_high` and `candle_return`

| | |
|---|---|
| Milestone | M82, M83 |
| Original statistic | XAU h=3 −0.01455 / −0.01220; EUR h=3 −0.01610 / −0.01212 |
| **Validation status** | **ARCHIVED — not a separate finding** |
| **Current explanation** | Three readings of one degenerate relationship. M83 Phase 4 showed they are indistinguishable on both OTC instruments. |
| **Current confidence** | **High that they are the same thing**; the thing is F-01 |

M82's promotion of `_low` over `_high` rested on a NAS100 sign flip, on the one
instrument whose own sign is scale-dependent.

### F-03 · `session = new_york` excess drift

| | |
|---|---|
| Milestone | M83 (Grade C) |
| Original statistic | +0.0809 ATR over corpus baseline, n = 56,411, h=12 |
| Original significance | Positive on all three instruments; **no sign reversal anywhere** |
| **Validation status** | **ARCHIVED** |
| **Current explanation** | A session property by construction. Whether it is a clock effect or vendor quote-density was **never tested**. |
| **Current confidence** | **Low-to-moderate** that the drift is real; **zero** that it is tradeable |

Kill rules fired: **KR-5** (2.1× → **4.9×** short on absolute drift, 2.9× →
7.0× on excess). This was the only finding with a clean sign record, and cost is
what ends it.

### F-10 · Execution state has long memory

| | |
|---|---|
| Milestone | M91 |
| Original statistic | STRESSED persistence at k=30 is **0.5102 vs a first-order Markov prediction of 0.0920** — 5.5× |
| Original significance | MI 30,000–78,000× its permutation null; run-permutation null exceeded at k ≥ 30 |
| **Validation status** | **SURVIVES** |
| **Current explanation** | Execution conditions cluster in time. Not a price claim. |
| **Current confidence** | **High that it is real; high that it is small** |

Passed: out-of-sample on 5,489,326 ticks never previously examined, thresholds
frozen — 9/9 cells same sign, magnitudes within 5%. Negative control collapses
to 0.0008 against +0.4182.

Failed: **H5** — no cross-instrument propagation (Cramér's V 0.06/0.14, flat
lag curve).

**Economic size: expected quoted spread 10 minutes ahead differs by 0.074 px
between starting NORMAL and starting STRESSED** — ~12% of the median spread.
This is a **cost-modelling** result, not an edge, and it is not subject to the
edge kill rules because it makes no directional claim.

---

## Class B — measurement facts about Aurum's own pipeline

### F-04 · Shared-price contamination · **SURVIVES · Confidence: very high**

M80. Anchoring an outcome at `C_t` puts the same price in feature and label.
**All ten measured IC signs were predicted from the formulas alone, before
looking at the data.** 78% of the programme's headline finding was this.
Fixed by `label_start_offset=1`. → `known_failures.yaml` KF-001.

**This is the programme's most durable output.** It is a result about
measurement that any other group can reproduce and use.

### F-05 · ATR-normalisation artifact · **SURVIVES · Confidence: very high**

M86. Dividing by ATR at the state couples label scale to any volatility-
correlated feature. **Four of four tested cells invert sign.** Scope limit
established and important: ATR is strictly positive, so it *cannot* flip a
signed return — every directional IC in M76–M85 is unaffected; only magnitude
statements are. → KF-002.

### F-06 · Volatility clustering · **SURVIVES · Confidence: very high**

M86. Volume percentile vs |raw forward return| is **+0.318** at h=3 — roughly
**25× larger than any directional effect nine milestones produced**. Recovering
it cleanly is a **positive control**: the pipeline measures real relationships
correctly when the label does not fight them. Non-directional, so untradeable by
a directional position.

### F-17 · M83's Roll mechanism is falsified · **SURVIVES · Confidence: high**

M86 Phase 1, **re-established by M92 Part 3**. BID/MID/ASK give the same IC.

M92 found M86 Phase 1's evidence was largely mechanical — ~84% of its window was
hour-stamped, where `mid − bid` is constant and the feature is identical by
construction. Redone on live-spread data the attenuation is 2–3% rather than
0.1–0.2%: still far under the 20% threshold, and now on a test that could have
failed. **Conclusion unchanged, evidence replaced.**

### F-19 · Long horizons are worse on both axes · **SURVIVES · Confidence: high**

M92 Part 4. The permutation ceiling **rises** with horizon (exponent +0.18)
while the effect falls (−0.23). No horizon is both measurable and affordable.
Also: **h ≥ 288 is unmeasurable on gap-free 5m windows** — 288 bars is 24 hours
and gold has a daily break, so no such window exists.

### F-11 · COT is rejected on power · **SURVIVES · Confidence: high**

M86 Phase 1. Weekly releases against a 243,676-state corpus. M91 sharpened it:
against the 16-day live-spread window it would be 2–3 observations.

### F-16 · Naive COT join leaks 60.84% of rows · **SURVIVES · Confidence: very high**

M89. Snapshot Tuesday, release Friday. → KF-003, and enforced by
`aurum_core.participants` with a validator.

---

## Class C — data-quality facts about vendors

| id | Finding | Milestone | Status | Confidence |
|---|---|---|---|---|
| F-07 | LSE `volume` is a tick count, not traded size (224 ticks → volume 224) | M86 | **SURVIVES** | Very high |
| F-12 | LSE crypto `side` is 0 in 100.00% of 2.5M ticks; WebSocket omits it | LSE audit | **SURVIVES** | Very high |
| F-13 | Coinbase `side` is the MAKER's side — `"sell"` means buyer aggression | M87, **re-verified M92** | **SURVIVES** | Very high |
| F-14 | Hour-stamped spread: 465 of 531 stretches within 6s of an integer hour, 71.45% of ticks | M91 | **SURVIVES** | Very high |
| F-15 | Artifact A: 2026-06-22…06-25 is a foreign quote block; zero density across 0.90 units | M91 | **SURVIVES** | Very high |
| F-18 | Execution state does not propagate cross-instrument | M91 completion | **SURVIVES** | High |
| F-20 | LSE options chain has **no** open interest and is stale; CBOE has it | **M92** | **SURVIVES** | Very high |
| F-21 | Encoding change 2026-07-22, dataset-wide (XAU **and** NAS100, same day) | M91, **M92** | **SURVIVES** | Very high |

F-13 note: M92 re-derived this and initially measured it **inverted**, because
pairing a trade's side with the move that *follows* it reads buy→uptick 85.0%.
The correct pairing — side against the tick that trade made — gives
sell→uptick 89.5%. The original finding was right; the re-check was
mis-specified. Now guarded by a permanent test.

### F-08 · Measured friction is 2.4× the configured constant · **SURVIVES · Confidence: high**

M90, corrected by M91. Median quoted spread **0.60** against a configured 0.25.
Survives M91's retraction of the surrounding claims because the artifact sat
entirely in the upper tail and left the median untouched. **Quoted spread only —
a lower bound, containing no slippage.**

---

## Class D — retracted and superseded

| id | Claim | Status | Why |
|---|---|---|---|
| F-09 | Spread is bimodal (M90) | **RETRACTED** (M91) | The second mode is Artifact A |
| F-09b | Tail friction reaches p95 = 2.75 (M90) | **RETRACTED** (M91) | Clean p95 = 0.675 |
| F-09c | M90 `state_occupancy` and trailing z-scores | **RETRACTED** (M91) | Computed on the contaminated pool |
| F-22 | 0.25 = "spread 0.15 + 2 × slippage 0.05, measured on gold fills" (M83) | **RETRACTED** (M92) | Contradicts DOC-11 §5/AC-11-3; the whole 0.25 is configured |
| F-23 | M86 Phase 1's 0.1–0.2% attenuation as evidence | **SUPERSEDED** (M92) | Mechanical on hour-stamped data; replaced by a 2–3% measurement on live data |
| F-24 | M90's tick count is unreconciled (flagged by M91) | **WITHDRAWN** (M91) | 478 exact duplicate rows; M90 deduplicates correctly |

---

## Summary

| | Count |
|---|---|
| Class A candidate edges **archived** | 3 (F-01, F-02, F-03) |
| Class A **surviving** | 1 (F-10 — a cost result, not an edge) |
| Class B/C measurement and data facts surviving | 15 |
| Class D retracted or superseded | 6 |

**No tradeable edge survives M92.** Every Class A directional finding is
archived under at least one kill rule, and F-01 fires three.

What survives is a body of measurement results: how to label without
contaminating, how not to normalise, what the vendor's data actually contains,
what execution actually costs, and that execution conditions cluster. That is
the programme's output.
