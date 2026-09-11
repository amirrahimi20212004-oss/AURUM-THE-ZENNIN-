# M85 PHASE 4 — REPRODUCIBILITY AUDIT

The governing rule: **no claim may survive if its evidence chain is
incomplete.** Four links are checked — code, outputs, reports, commit — and the
test is not "did it happen" but "could a reviewer who has never spoken to Aurum
re-run it."

## The audit finds one severe, programme-wide defect

| link | M76 | M77 | EDC-01 | EDC-02 | M80 | M81 | M82 | M83 | M84 |
|---|---|---|---|---|---|---|---|---|---|
| Analysis **code** committed | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **✓** | **✓** |
| **Outputs** (JSON) durable | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| **Reports** committed | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **✓** | **✓** |
| **Commit** exists | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **✓** | **✓** |

Measured, not asserted:

- **41 evidence reports** exist only in a session scratchpad that is destroyed
  when this container is reclaimed. They cover all of M76, M77, EDC-01, EDC-02,
  M80, M81 and most of M82.
- **~130 analysis scripts** are in the same scratchpad. **None** of the scripts
  that produced M76–M82 is in the repository.
- **Every corpus JSON is ephemeral**, including the 166 MB `m81_corpus.json` on
  which the programme's central methodological result rests.
- The repository contains **three research commits** (`9da3040`, `15ab4f0`,
  `b227879`). M76 through M82 produced **zero**.

## What *is* durable, and it is more than it first appears

The **inputs** are reproducible even where the analyses are not:

| asset | status |
|---|---|
| `research_runner/state_sampler.py` — the sampler that builds every corpus | committed (`8100dad`, `9e562a7`), **36 tests pass** including an exact structural-identity test for the contamination-free anchor |
| `intelligence/features.py` — every feature formula | committed and tested |
| `intelligence/regime.py` — the regime classifier | committed and tested |
| `discovery/feature_importance.py` | committed and tested |
| The certified L2 candles themselves | in the database, certification cascade intact |
| M83 scripts (7 files) | committed, **re-run and verified byte-identical** |
| M84 scripts (5 files) | committed, **all five verified**: `execution.py` byte-identical; `efficiency.py` identical on every numeric row; `horizon_sweep.py` identical on 24/24 rows; `timescale.py` identical on 12/12 rows; `longhorizon_null.py` identical on every number across 7 cells |

So M76–M82 are **re-derivable in principle** — the sampler and the feature
formulas that produced them are committed and tested — but **not reproducible
from the artifacts as they stand**, because the analysis code that turned
corpora into claims does not exist outside a temporary directory.

## Claim-by-claim

| Claim | Evidence present? | Re-runnable? | Independent reviewer capable? |
|---|---|---|---|
| **10 of 10 IC signs predicted from formulas** (M80) | Report ephemeral; **the formulas are committed** | **Yes** — derivable from `features.py` with no data at all | **Yes** — the strongest claim in the programme is also the most independently checkable |
| **Relabelling destroyed 78%** (M81) | Report and corpus ephemeral; sampler committed with the `label_start_offset` test | **Yes, by re-derivation** — regenerate both corpora from the committed sampler | **Partially** — the reviewer must rewrite the analysis, not re-run it |
| **`distance_from_prev_low` grades F** (M83) | Report committed; scripts committed; corpus regenerable | **Yes** — verified byte-identical | **Yes** |
| **Non-monotone decile profile** (M83) | Report + `probe_monotonicity.py` committed | **Yes** — verified | **Yes** |
| **Roll bounce mechanism** (M83) | Report + `probe_bounce.py` committed | **Yes** — verified | **Yes** |
| **Market-type sign reversal** (M83) | Report + `phases_cross.py` committed | **Yes** — verified | **Yes** |
| **Break-even needs 18×–357×** (M84) | Report + `execution.py` committed | **Yes** — pure arithmetic, no corpus needed | **Yes** |
| **Seven of seven cells below ceiling** (M84) | Report + `longhorizon_null.py` committed | **Yes** — verified | **Yes** |
| **Volume present and unused** (M84) | Report committed; one SQL query | **Yes** | **Yes** |
| **Daily candles unbuildable** (M84) | Report committed; `build_daily_candles` committed | **Yes** | **Yes** |
| **~46% stop overshoot** (M77) | **Report ephemeral; analysis code never committed; trade corpus not preserved** | **No** | **NO** |
| **Break-even win rate 40.54%** (M77) | Arithmetic committed in `execution.py`; **its two inputs are not** | Arithmetic yes, inputs no | **Partially** — a reviewer can check the division but not the payoffs |
| **Trend Pullback −0.335R, 29.2% win rate** (M76) | **Report ephemeral; trade-level corpus not preserved** | **No** | **NO** |
| **0 of ~1,020 conditional cells** (EDC-02) | **Report ephemeral; `p234.py`/`p56.py` uncommitted** | **No** | **NO** |
| **Regime reconstruction 97.1%** (EDC-02) | Report ephemeral; **`intelligence/regime.py` committed and tested** | **Yes, by re-derivation** | **Partially** |
| **Unconditional drift positive** (EDC-01) | Report ephemeral; sampler committed | **Yes, by re-derivation** | **Partially** |
| **Negative controls C/D falsified the stability criterion** (EDC-01) | **Report ephemeral; control code uncommitted** | **No** | **NO** |

## Verdict

**Five claims fail the Phase 4 rule outright** — ~46% stop overshoot, Trend
Pullback's expectancy and win rate, the 0-of-1,020 conditional null, and the
negative-control falsification. Each is currently supported only by prose in a
directory that will not exist next week.

This is uncomfortable, because **three of the five are among the programme's
better findings.** The ~46% overshoot is its single most-replicated
result (two independent samples, 193 losses) and scores 5/5/5 on the trust
scoreboard. The 0-of-1,020 null is its most carefully pre-registered. Neither
can currently be handed to a stranger.

The rule is applied as written rather than waived for findings I happen to
rate highly: **those five claims do not survive Phase 4 in their present form.**
They are not disproven — they are unauditable, which for an independent
reviewer is the same practical position.

**What an independent reviewer could verify today, unaided:** the whole of M83
and M84, the feature formulas underpinning M80's central prediction, and the
sampler underpinning every corpus. That is the arithmetic backbone of the final
conclusion — and, as Phase 3 established, the final conclusion rests on
durability-1 arithmetic rather than on any of the five unauditable claims.

**So the conclusion survives Phase 4 even though five claims do not.** That is
the single most important sentence in this audit, and it is true only because
the conclusion was built on arithmetic rather than on measurements.
