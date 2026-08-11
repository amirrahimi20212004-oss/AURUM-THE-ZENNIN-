# M72b Evidence — DOC-14 §20 Stop-Distance Conformance

| Field | Value |
|---|---|
| Document | Evidence record for `docs/14` §16 item "§20 stop-distance conformance against RSK-08/09 **measured**, not assumed" |
| Status | MEASURED — PASS |
| Claims closed | A2 (conformance measured), A3 (reproducible), E4 (verified region), G1 (candle counts) |
| Produced by | `apps/core/scripts/rsk08_conformance_report.py` |
| Git SHA | `67d497b` |
| Captured | 2026-08-11 |

## Provenance header

| Input | Value |
|---|---|
| Instrument | XAU/USD |
| Measurement window | 2025-10-12 22:05Z → 2025-11-27 19:30Z |
| Verified-region record | Resolved **by content**, not by id: newest L2/5m row covering the window with state `verified`. Row id is reported (8637) but never asserted — surrogate keys are reassigned on rebuild |
| 5m window digest | `06f73a59…` — SHA-256 over the ordered window, **authoritative** |
| 1h window digest | `2a8b5ecd…` — SHA-256 over the ordered window, **authoritative** |
| Distance-fraction digest | `3f97958c…` — SHA-256 over the ordered measured vector, **authoritative** (PR-5d) |
| 5m candles served | 9,353 (post-verification-filter) — diagnostic only |
| 1h candles served | 1,446 (post-verification-filter; raw span count is 2,249) — diagnostic only |
| Component versions | regime engine `v2`, taxonomy `v1`, feature engine `v1`. **Strategy version deliberately not asserted — see below** |
| Engine feature constants | `DEFAULT_ATR_PERIOD=14`, `DEFAULT_ROLLING_LOOKBACK=20`, `DEFAULT_EMA_PERIOD=50`, `EMA_BURN_IN_MULTIPLE=12` |
| Feature vector schema | `fv-v4` |
| `ema_close_1h` | `v2` |
| `atr` | `v1` |
| Regime engine | `v2` |
| Feature engine | `v1` |
| Parameters | `docs/14` §11 defaults, `atr_floor = 0` |

Every value above is asserted by the script before any measurement runs.
A mismatch exits **2** with the expected and actual values named, and no
number is produced. Every one of the twelve §11 parameter *values* is
asserted, not merely the key set — PR-3 measured that `entry_buffer_atr`
and `stop_buffer_atr` shift the prices by exactly `buffer x atr`, so
registry drift in either would silently change the result. The four
engine feature constants the feature computations consume directly are
asserted alongside them.

**What the parameter assertions do and do not prove.** They validate
registry configuration against code-defined defaults (`PARAMETER_SPECS`).
They prove **registry ↔ code agreement**. They do **not** directly
validate `docs/14` §11. Consistency between `docs/14` §11 and
`PARAMETER_SPECS` remains a documentation-governance concern outside the
scope of this script.

**Identity is content-addressed.** Candle windows are pinned by SHA-256
over `(candle_id, open, high, low, close)`, taken from the canonical
mantissa/scale storage form and `.normalize()`d — not from
`Price.as_decimal_string()`, whose own docstring marks it a
"display/logging helper only" (ADR-0003 rule 5). Counts are retained
purely so a digest mismatch is diagnosable: identical count means
*content changed* (rebuild or vendor revision); differing count means
*coverage changed*.

**One honest limitation of any content address.** `EXPECTED_5M_DIGEST`
and `EXPECTED_1H_DIGEST` were captured from a run. They therefore attest
"unchanged since capture", not "correct". No digest can do better.

All provenance faults are accumulated and reported together rather than
failing on the first, so a single run tells the operator everything that
drifted. This is deliberate: a conformance figure measured
against a different database than it claims is worse than no figure.

## Execution command

```
cd apps/core
uv run python scripts/rsk08_conformance_report.py
```

Exit codes:

| Code | Meaning |
|---|---|
| **0** | Conformant **and** reproduced the published measurement |
| **1** | Reproduced, but RSK-08/09 violations found |
| **2** | Provenance mismatch — measurement not attempted |
| **3** | Measurement ran but did **not** reproduce the published population |
| **4** | Unexpected error — aborted before reaching a verdict (audit finding F-1) |

**F-1, closed.** Python exits `1` on an uncaught exception, which
collided with "reproduced, but violations found" — a crash and a real
violation report were indistinguishable by exit code. Demonstrated with a
`Decimal * float` `TypeError` injected into `strategy.py`: the run exited
`1` with no report. Every code below 4 now means a verdict was reached and
printed; **4 means no verdict exists**. The same injection now exits `4`
under an explicit `ERROR — aborted before reaching a verdict` label.
F-1 could never have produced a false green — exit `0` is returned only
after every fault list is empty — so this corrected a misleading *red*.

Exit **3** exists because conformance and reproduction are different
questions. A drifted strategy could emit a different population that
still contains zero violations; that is a new measurement, not a
reproduction of this one, and the script says so.

## Captured output

```
======================================================================
DOC-14 §20 — STOP-DISTANCE CONFORMANCE (RSK-08 / RSK-09)
======================================================================

PROVENANCE
  git SHA                : 67d497b
  window                 : 2025-10-12 22:05Z -> 2025-11-27 19:30Z
  verified-region row    : id=8637 (5m, verified)
  5m window digest       : 06f73a593dc51e199011bbe38524de0fe48028210e02983ca926693d812ba3d9
  1h window digest       : 2a8b5ecda901808e0cff4e764ac28d9e4df6c75b408d836614f35aac2275ad9a
  candles served (5m/1h) : 9353 / 1446
  vector schema          : fv-v4
  ema_close_1h           : v2
  atr                    : v1
  regime engine          : v2
  feature engine         : v1
  parameters             : docs/14 §11 defaults
      k                  = 3
      leg_lookback       = 96
      leg_min_atr        = 3.0
      r_min              = 0.33
      r_max              = 0.66
      inval_ratio        = 0.85
      atr_floor          = 0
      entry_buffer_atr   = 0.10
      stop_buffer_atr    = 0.25
      target_r           = 2.0
      min_rr             = 1.5
      trigger_expiry     = 6

POPULATION
  instants evaluated     : 9353
  usable                 : 8673
  excluded (5m window)   : 680
  excluded (features)    : 0
  candidates emitted     : 583
  long / short           : 363 / 220
  NoTrade by first rule  :
      I-01     2512
      C-03     2103
      R-01     1322
      C-04     1119
      I-05     834
      C-02     136
      L-01     64

CONFORMANCE
  min distance_fraction  : 0.00059244 (5.924 bp)
  median                 : 0.00284202
  max                    : 0.02861345
  fraction digest        : 3f97958c7c5609c533017fb56c43c2b2a13fb9ff638a72fbeb927d1ca5498512
  RSK-08 violations      : 0 (threshold 0.0005, strict <)
  RSK-09 violations      : 0 (threshold 0.05, strict >)
  conformance            : PASS

REPRODUCTION
  matches published measurement (population, long/short split, full
  distance-fraction vector by digest, NoTrade histogram)

  RESULT                 : PASS
======================================================================
```

## Interpretation

**RSK-08 (0.05% floor): 0 violations of 583.** The closest approach was
5.924 bp against a 5.0 bp floor — a margin of 18.5%. This is the binding
constraint: an earlier bound-only analysis, which could see just the ATR
buffer term, found that term below the floor at default parameters and
flagged RSK-08 as materially at risk. Measuring the full distance shows
the structural term (`trigger_high − L_pb`) contributes a median 84.8%
of total stop distance and lifts every candidate clear.

**RSK-09 (5% ceiling): 0 violations of 583.** Maximum observed 286.1 bp,
roughly 18× below the ceiling.

**Population.** 9,353 instants evaluated, 8,673 usable, 583 candidates
(363 long / 220 short). *No Trade* dominates at 93.3%, as `docs/14` §7
states it should (P-12). **C-05 never appears** in the NoTrade histogram,
confirming `atr_floor = 0` renders the volatility floor inert.

**Scope.** This measures conformance — the §16 requirement — not the
distribution. Percentiles are reported as supporting detail.

## Strategy identity is not version-pinned

`STRATEGY_VERSION` is **not** asserted. It was set once at Milestone 5
and has not changed through any subsequent modification to
`strategy.py`, so asserting it would pass across an arbitrary rewrite —
protection in appearance only. It was removed rather than left in place
to avoid false confidence.

Strategy identity is instead protected **indirectly and partially** by
the reproduction assertions: a behavioural change that shifts the
candidate population, the long/short split, the minimum fraction, or the
NoTrade histogram is caught (exit 3).

That protection was incomplete until PR-5c; see **H3 — Demonstrated and
Closed** below.

**A green run does not establish that strategy behaviour is unchanged,
and this document does not claim it does.** What PR-5d establishes is
narrower and exact: the **authenticated distance-fraction vector** is
unchanged, together with the candidate count, the long/short split and
the NoTrade histogram. Behavioural equivalence is a property of the wider
CI suite and the strategy invariants, not of this digest — the digest
authenticates one quantity and makes no statement about any other.

The digest does not pin target geometry, direction labels or candidate
identity. Those are held elsewhere, and deliberately so; see **H8** for
the scope boundary and its demonstration.

### H3 — Demonstrated and Closed

H3 was originally identified as a *theoretical* residual risk: the
reproduction signature pinned the minimum but not the rest of the
distribution.

During PR-5b validation it became a demonstrated exploit. A behavioural
mutation — doubling the long-side entry buffer in `strategy.py` — passed
every existing reproduction check: candidate count 583, long/short
363/220, minimum 5.924 bp and the NoTrade histogram were all identical.
The minimum survived because it derives from a *short* candidate, which
the mutation did not touch. Only the median moved, from **0.00284202 to
0.00289256**, and nothing asserted it. The script reported PASS, exit 0.

The median was therefore added to the reproduction signature (PR-5c).

Re-running the identical mutation now yields:

```
REPRODUCTION
  MISMATCH — this run does not reproduce the published result:
      median distance_fraction = 0.00289256, published 0.00284202
  RESULT : FAIL — NOT REPRODUCED          exit 3
```

The demonstrated mutation now fails reproduction.

### H8 — Order statistics defeated; closed by PR-5d

PR-5c's median assertion survived four further mutations (halved and
doubled entry buffers, a stop-buffer change, a one-cent `reference_level`
shift), which appeared to settle the question. It did not. Pinning order
statistics constrains **one rank per statistic** out of 583 and leaves a
constructible band everywhere else. Two mutations demonstrated this
against the real population:

| Mutation | count | split | min | median | max | histogram | Result |
|---|---|---|---|---|---|---|---|
| Clamp stop distance at 2% of entry | = | = | = | = | **≠** | = | caught by max alone |
| Widen stops 10% inside the band 0.005–0.02 | = | = | = | = | **=** | = | **PASS — 87/583 candidates changed** |

The second defeated every statistic simultaneously while materially
changing 14.9% of the population. Adding the maximum would have closed
the first and left the second open — an incremental patch, not closure.

PR-5d therefore replaced the statistical signature with a SHA-256 digest
over the **ordered, canonicalized distance-fraction vector**, following
the same discipline the input window digests already use. A digest is a
function of every value, so no band survives. Re-running the band
mutation now yields:

```
REPRODUCTION
  MISMATCH — this run does not reproduce the published result:
      distance-fraction digest mismatch — order statistics all unchanged,
      so the change is interior to the distribution.
      expected=3f97958c7c5609c5… actual=aa0f9a7bea3d4f1f…;
      observed/published min 0.00059244/0.00059244,
      median 0.00284202/0.00284202, max 0.02861345/0.02861345
  RESULT : FAIL — NOT REPRODUCED          exit 3
```

Min, median and max are retained as **diagnostics only**. They no longer
gate the result; they make a digest mismatch diagnosable, exactly as the
candle counts do for the window digests.

**Scope boundary, demonstrated.** The digest authenticates the quantity
RSK-08/RSK-09 constrain, and nothing else. A mutation doubling the reward
leg leaves every fraction bit-identical and still reports PASS — correctly,
since §20 makes no claim about target geometry. That mutation fails two
independent CI tests (`test_long_setup_produces_a_setup_candidate` and
`test_fixed_r_makes_the_two_c07_formulations_indistinguishable`), which is
the layer that owns it. Input identity — instrument, timeframe, timestamps
and build version — is held by the window digests, because
`compute_candle_id` embeds all four and the id is hashed into them.

Ten adversarial mutations were executed in total. Exactly one preserved
the digest and reproduction PASS — the reward-leg change above — and it
was caught by CI. One more (R6, below) could not be constructed at all.

### H8a — The three residual symmetry attacks, resolved

Three attacks against the digest were identified by reasoning alone. Each
was then pursued to an executable witness rather than left as a
disclosure. None survived, and the reasons differ.

**R6 — post-computation long/short relabelling of a balanced pair.**
Flipping one long to short and one short to long preserves the 363/220
split, every price, and therefore the digest. A witness was constructed
and executed. It is **structurally impossible**: `SetupCandidate`'s own
`__post_init__` (`strategies/framework/outputs.py`) enforces the
direction/geometry contract — `stop < entry < target` for a long,
`target < entry < stop` for a short — so a relabelled candidate cannot be
constructed at all:

```
ValueError: short candidate must satisfy target < entry < stop,
got target=4098.6850, entry=4068.7850, stop=4053.8350
```

The defence is a type invariant, not a test. Direction is not merely
*checked* against geometry; it is inseparable from it.

**R7 — permutation among candidates with bit-identical raw quotients.**
This requires at least one non-singleton equivalence class in the
measured vector. Measured directly against the real population:

| Property | Value |
|---|---|
| Candidates | 583 |
| Distinct canonical strings | **583** |
| Exact duplicates | **0** |
| Minimum neighbour separation | 1.913 × 10⁻⁸ |
| Significant digits per value | 25 – 28 |

Every equivalence class is a singleton, so no permutation preserves the
vector. R7 is **provably impossible against this population**, not merely
unwitnessed. The measurement also vindicates PR-5d's raw-quotient choice
from a second direction: the closest pair is separated by roughly two
units in the 8th decimal, so the 8dp diagnostics retain distinctness here
with only ~2× margin.

**R8 — substitution preserving a raw quotient exactly.** No witness. A
substituted candidate would have to match an existing quotient across 25–
28 significant digits, i.e. satisfy `(e′ − s′)·e == (e − s)·e′` exactly on
the 4dp price grid. Such proportional pairs exist in the abstract, but the
measured population contains **zero** coincidences even among its own 583
members, and producing one would require deliberately searching the price
grid for a proportional pair *and* a code change emitting it at exactly
the displaced position. That is a targeted forgery, not a drift or a
refactor. R8 is therefore recorded as a reviewer disclosure — the honest
statement is "no witness, and none obtainable without deliberate
construction", not "impossible".

## Digest governance

Digest changes require documented justification. This section exists to
prevent a specific failure mode: a digest mismatch is easiest to resolve
by recomputing the value and pasting it in, and doing so silently
destroys the evidentiary value the digest exists to provide.

**Rules for operators and future reviewers:**

1. **Recomputing and replacing a digest is evidence destruction unless
   accompanied by a recorded reason.** The reason belongs in this
   document, alongside the previous digest, the new one, and what
   changed. A commit that only updates a digest constant is a red flag.
2. **A matching digest proves identity since capture, not correctness.**
   The expected digests were captured from a run. They attest that the
   corpus has not changed since; they say nothing about whether it was
   right to begin with. No content address can do better.
3. **A changed digest does not automatically imply a defect.** Legitimate
   causes include re-ingestion, a candle rebuild (which changes
   `candle_build_version` and therefore every `candle_id`), or a
   corrected vendor revision. The correct response is to identify the
   cause, record it, and decide whether the published result should be
   re-measured — not to make the check pass.
4. **The counts are diagnostic, not authoritative.** Identical count with
   a differing digest means content changed; a differing count means
   coverage changed. The script says which.

## Non-CI limitations

1. **Not CI-gated.** CI runs migrations against an empty database, so the
   ingested corpus does not exist there. The script's own provenance
   assertions are the sole protection against silent drift.
2. **Single window.** 45 days, one instrument, one volatility regime.
   Per `docs/10` §12.4.1, absence of a regime from the window is not
   evidence about that regime.
3. **7.3% of instants excluded** (680 of 9,353) by the 5m closure-window
   defect. Exclusions cluster at closures and are therefore not random.
4. **Region selected for gap-freeness** — a data-quality criterion that
   may correlate with the volatility character being measured.
5. **Survivorship.** Only emitted candidates are measured; the population
   is pre-filtered by the strategy's own C-07 geometry gate.
6. **Two disclosed transport deviations** (documented in the script
   docstring): a read-only `FeatureView` adapter and a pre-fetched
   `MarketView` slice, both required by the read-only constraint. Values
   are production values computed by production functions; strategy,
   regime engine, parameters and risk arithmetic are unmodified.
7. **Pre-suppression population.** The script calls
   `TrendPullbackStrategy.evaluate()` directly, bypassing
   `pipeline.validation`. The live post-suppression population is a
   subset of the 583, so measuring the superset bounds conformance for
   every OD-6 resolution.

## Sensitivity to unresolved decisions

| Decision | Effect on this result |
|---|---|
| **OD-1** entry mechanism | **Voids it** — entry enters both numerator and denominator |
| **OD-2** trigger definition | **Voids it** — the trigger candle feeds entry and stop |
| OD-3 `atr_floor` | Safe — shrink-only; a subset of a zero-violation set has zero violations |
| OD-4 target style | Safe — the target enters neither entry nor stop |
| OD-5 shared parameters | Safe under the current no-parameter-change constraint |
| OD-6 re-arms | Safe — measured population is the pre-suppression maximum |
| OD-7 freshness window | Safe — governs `entry_valid_until` only |

Re-run this script if OD-1 or OD-2 resolve to anything other than the
proposed option.

## Closure — M72b §20 engineering scope

Recorded 2026-08-11. Verified immediately before closure: working tree
clean; `c67e8fc` and `efde9c0` both ancestors of HEAD; baseline
conformance `EXIT=0` reproducing 583 candidates, 363/220, 0 RSK-08 and 0
RSK-09 violations, min 5.924 bp, digest
`3f97958c7c5609c533017fb56c43c2b2a13fb9ff638a72fbeb927d1ca5498512`;
verification suite 34/34 green.

| Item | State |
|---|---|
| PR-5d — distance-fraction digest | **Implemented and demonstrated.** Reproduction is content-addressed, not statistically sampled |
| M2 — band widen inside 0.005–0.02 | **Re-run under the digest; now fails reproduction** (exit 3) with min, median and max all unchanged — the defect the digest exists to close, demonstrated rather than inferred |
| M5 — reward leg doubled | **Still passes reproduction**, correctly: §20 makes no claim about target geometry. Caught by two independent CI tests. Confirms the scope boundary is real in both directions |
| R6 — long/short relabel | **Structurally impossible.** `SetupCandidate.__post_init__` enforces `stop < entry < target` / `target < entry < stop`; a relabelled candidate raises at construction |
| R7 — permutation among equal quotients | **Impossible for the measured population.** 583 unique raw quotients, 0 duplicates, minimum separation 1.913e-8 across 25–28 significant digits |
| R8 — quotient-preserving substitution | **Disclosure only — no witness constructed.** Would require an exact 25–28 significant-digit match plus emission at the displaced position |

**Final assessment: A — closure justified.** No demonstrated false-green
path remains against A2 (0 violations in 583) or A3 (reproducibility).

This closes the **engineering** scope of §20 only. It is not a strategy
sign-off. The eleven owner-gated §16 items, B-03 (bid/ask), the §21
amendment tracked as PR-6/F1, and F-1's exit-code collision (an uncaught
exception exits `1`, colliding with "reproduced but violations found" —
a traceback with no report, never a false green) all remain open and are
unaffected by this closure.
