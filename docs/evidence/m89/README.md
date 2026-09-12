# M89 — Unified Participant State Corpus

A data-integration milestone. The first participant-aware discovery corpus:
**243,676 XAU/USD 5m states, 2021-01 → 2024-07**, each carrying participant
state alongside the M81 contamination-free price features.

| section | contents |
|---|---|
| [A — Corpus Architecture](section-a-corpus-architecture.md) | What was built, the tier structure, and the disjoint that forces it |
| [B — Feature Catalogue](section-b-feature-catalogue.md) | Attached features in Raw / Normalised / Relative / State form, with measured distributions |
| [C — Attachment Rules](section-c-attachment-rules.md) | The three timestamps per source, and six passing leakage checks |
| [D — Participant State Taxonomy](section-d-taxonomy.md) | Measurable state definitions with realised occupancy |
| [E — Research Prioritisation](section-e-prioritisation.md) | Readiness, the power note, and five specified studies |
| [F — M90 Recommendation](section-f-m90.md) | The T2 quote corpus and the measured cost of trading |

## Coverage achieved

| layer | coverage |
|---|---|
| positioning (COT, joined on `release_date`) | **243,676 (100.00%)** |
| tick activity (trailing 20-session percentile) | **243,476 (99.92%)** |
| cross-market (EUR/USD + NAS100, contemporaneous) | **68,180 (27.98%)** |
| dealer quote state | **0 — structurally impossible on this corpus** |

## The leakage guard, and proof it is load-bearing

Six checks pass; `validate_corpus.py` exits non-zero on any failure. The sixth
is the one that matters:

```
naive snapshot-date join would differ : 148,264 / 243,676 states = 60.84%
when it differs, it imports a report published 2 days in the FUTURE (median)
```

**Nearly two-thirds of the corpus would have carried future information** had
COT been joined on the CFTC Tuesday snapshot rather than the Friday
`release_date`. The vendor supplies the field; using it is what makes the
corpus honest.

## Three findings the build produced

**1. Spread and the deep corpus are permanently disjoint.** XAU tick bid/ask
begins 2026-04-27; the corpus ends 2024-07-01. Not a gap — a disjoint. Dealer
state needs a different substrate.

**2. FX and commodity tick schemas differ, and it matters.** FX carries explicit
`bid` and `ask` (100% populated back to 2010, verified on a 386,354-tick export)
but **no volume column at all**. Commodity carries `price` (which *is* the bid),
`volume` (a tick count) and `ask`. So EUR/USD supports 17 years of quote
research and zero tick-activity research; XAU/USD supports the reverse. **No
single instrument supports both deeply.**

**3. Attached ≠ independent.** Positioning is attached to 243,676 states but
rests on **609 weekly reports**. Every state in a week carries the identical
value. The permutation ceiling is ≈ **0.117**, not ≈ 0.006 — roughly 14× worse
than the state count implies. Any IC on a COT feature must be calibrated by
weekly block permutation.

The corpus's most interesting composite — crowded positioning meeting an
activity surge — occupies **575 states (0.24%)**, where the ceiling is ≈ 0.120,
about nine times any effect this programme has measured. **It is untestable on
this corpus**, and the corpus now says so in advance rather than after.

## Reproducing

```
export WORK=<dir with m81_corpus.json and p1/cot_data.json>
python apps/core/scripts/research/m89/build_corpus.py
python apps/core/scripts/research/m89/validate_corpus.py   # gate, exits non-zero on failure
```

## Recommended M90

**The T2 Quote Corpus and the Measured Cost of Trading** — EUR/USD tick-level
bid/ask, 2009 → present. Chosen because its primary deliverable is an
observation rather than a correlation and therefore cannot fail to replicate,
and because it replaces the 0.25 friction constant that every economic verdict
from M82 to M86 rests on. Measured on 3.4 months of XAU: median **0.61**, p95
**2.55**; M84's break-even shortfalls move from 7.2×/4.1×/2.1× to
**17.9×/10.3×/5.3×**.
