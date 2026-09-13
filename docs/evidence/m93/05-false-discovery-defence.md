# M93 Part 5 — False Discovery Defence

**[FACT]** Phase 1's largest error was not a wrong hypothesis. It was a
labelling convention that manufactured apparent structure of the same magnitude
as everything the programme had found — and M80 predicted **all ten** measured
IC signs from the feature formulas alone, before looking at data. Measurement
failure is the larger risk. These controls are sized accordingly.

---

## 1 · Data leakage

| Vector | Defence |
|---|---|
| Feature and target sharing an input | **Every target is anchored at `t + h` computed from a snapshot strictly after the last event used in the feature.** No shared bar, no shared tick. This is `label_start_offset=1` (M81) restated for event time. |
| Book state at `t` reflecting an event at `t` that also moved the target | Features use the book state **after the last event with `sequence ≤ S_t`**; targets use state at the first event with `sequence > S_{t+h}`. **The boundary is a sequence number, not a timestamp** — timestamps tie, sequences do not. |
| Mid used in both the feature and the markout | F15 markout uses mid from the **target** window only; F9 microprice uses the **feature** window only. Never the same observation. |

## 2 · Sequence leakage

Specific to order-level data and absent from Phase 1's corpus work.

| Vector | Defence |
|---|---|
| Reconstructed book at `t` already containing a `done` for an order that a later event reveals | The engine is **strictly causal**: it applies events in sequence order and never looks ahead. Enforced by the Tier 2.1 replay check — live and replay must be **byte-identical**, which is impossible if the engine peeks. |
| Snapshot resync importing future state | A resync **invalidates the whole interval**. No feature is computed across a resync boundary. |
| `trade_id` or `sequence` used as a feature | **Banned.** Both are monotone in time and would encode the target's position in the sample. Explicitly excluded in the feature schema. |

## 3 · Future information contamination

| Vector | Defence |
|---|---|
| Normalisation computed over the whole sample | **All percentiles, z-scores and thresholds are trailing-window only**, reusing `aurum_core.participants.normalisation`, which returns `None` until `MIN_TRAIL` observations exist rather than emitting a statistic from a handful of points. |
| F12 thresholds fitted on the test period | Thresholds come from the **training slice only** and are frozen. This is M91's protocol, which passed out-of-sample on 5.49M ticks. |
| Volume/tick-size regime shifts absorbed into a global scale | Features are normalised within trailing windows, never globally. |

## 4 · Survivorship

**[FACT]** M92's Phase 2 audit found the equity panel survivorship-biased and
closed it. The analogue here is subtler and must be stated:

| Vector | Defence |
|---|---|
| **Only orders that rested are observable** | Orders cancelled before `open` never enter the book. F3 (withdrawal) therefore measures **cancellation of resting orders**, not of all orders. **This limitation is written into F3's definition**, not discovered later. |
| Product selection | BTC-USD is chosen as the **highest-liquidity** product, which is itself a selection. Stated as a scope limit: M93's result is about BTC-USD, not "crypto". |
| Window selection | The window is **the first N contiguous days that pass the integrity gate**, fixed by that rule rather than chosen for quality. |

## 5 · Regime selection

| Vector | Defence |
|---|---|
| Choosing a calm or volatile window post hoc | Window selection rule is **declared before recording**: first N contiguous gate-passing days. |
| Reporting the best sub-period | **Results are reported per-day for every day in the window**, whatever they show. M92's precedent: 36/36 walk-forward cells published including the weak ones. |
| Excluding a bad day | A day is excluded **only** by the integrity gate (gaps, resyncs, hard errors) — never by its result. Exclusions are logged with their integrity reason **before** any feature is computed. |

## 6 · Parameter fishing

Every free parameter in Part 3, frozen now:

| Parameter | Frozen value | Where |
|---|---|---|
| F4 replenishment threshold α | **1.0** | pre-registered |
| F8 decay λ, level count N | **λ ∈ {0.1, 0.5, 1.0}, N ∈ {5, 10, 20}** — the **whole grid is reported**, never the best cell | pre-registered |
| F11 depth levels | **N ∈ {1, 5, 10, 20}**, full curve reported | pre-registered |
| F16 bucket size V | **1/50 of median daily volume** | pre-registered |
| T1 bins | **8**, equal-frequency | pre-registered |
| T1 conditioning dimension | **3 principal components of Z** | pre-registered |
| T4 model | **GBT, depth 4, 200 trees, no tuning** | pre-registered |
| Horizons | **{1s, 5s, 30s, 60s}** | pre-registered |
| Effect-size floors | **0.01 bits, 1% entropy, \|ρ\| ≥ 0.02, 1% loss** | pre-registered |

**Rule:** any parameter not in this table does not exist in M93. Adding one
after data is seen requires a new pre-registration and a fresh family-wise
correction, and the addition is recorded in the audit trail.

## 7 · Multiple hypothesis testing

Covered in Part 4 §4: **160 tests, one BH-FDR correction at q = 0.05 over the
whole family**, expected 8 chance passes stated in advance, effect-size floor
required in addition to significance, and the full 160-row table published
regardless of outcome.

---

## Required apparatus

### Lockbox

```
lockbox/
  m93-preregistration.md        # Parts 2-5, hashed and committed BEFORE recording
  holdout/                      # final 20% of the window, by time
      SEALED                    # a file whose presence blocks read access
      manifest.sha256
```

The holdout is **sealed by commit**: its hash is recorded in the
pre-registration, and the analysis code refuses to read it while `SEALED`
exists. It is opened **once**, for T4, after T1–T3 are written up. If T1–T3 are
null, **the seal is never broken** and that is recorded.

### Frozen thresholds

Every number in §6 lives in a single version-controlled
`m93_parameters.py`, imported by every script. **No analysis script may contain
a numeric literal for a threshold.** A changed parameter is a visible diff in
the audit trail.

### Audit trail

Append-only `audit/m93.jsonl`, one record per analysis run:

```json
{"run_id": "...", "utc": "...", "git_sha": "...",
 "parameters_sha256": "...", "input_manifest_sha256": "...",
 "integrity_windows": ["..."], "tests_run": 160,
 "holdout_accessed": false, "code_sha256": "..."}
```

**`holdout_accessed` is written by the loader, not by the researcher.**

### Reproducibility fingerprint

Every published number carries `(run_id, git_sha, parameters_sha256,
input_manifest_sha256)`. **[FACT]** M92 re-ran `markov_memory.py` after
refactoring and confirmed byte-identical output; M93 requires that as a gate:
**re-running any published result must reproduce it byte-for-byte**, or the
result is withdrawn.

### Pre-registration is a commit, not a document

Parts 2–5 are committed and pushed **before the recorder starts**. The commit
SHA is the timestamp. Any later change is a new commit, visible in history,
with the reason recorded — matching M92's practice, where a pre-registered
decision rule that **did not fire** was reported as not having fired rather than
quietly adjusted.
