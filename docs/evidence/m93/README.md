# M93 — Order Book Information Content Pilot

**Objective: determine whether order-book state contains measurable information
unavailable from price alone — and whether Aurum can reconstruct a book well
enough to be believed when it answers.**

Not alpha discovery. Observability, reconstruction quality, information content,
scientific validity.

| Part | Document |
|---|---|
| 1 | `01-reconstruction-spec.md` — state machine, sequence handling, recovery, schema |
| 2 | `02-validation.md` — four tiers, PASS/FAIL, how accuracy is measured |
| 3 | `03-feature-catalog.md` — 16 features with formulas and dependencies |
| 4 | `04-information-tests.md` — CMI, entropy, partial correlation, FDR |
| 5 | `05-false-discovery-defence.md` — lockbox, frozen parameters, audit trail |
| 6 | `06-data-collection.md` — measured throughput, storage, minimum duration |
| 7–8 | `07-outcomes-and-gate.md` — four outcomes, one recommendation |
| 9 | `08-implementation-plan.md` — tasks, dependencies, runtime |

## The measurement that shaped the design

**[FACT]** Two `/book?level=3` snapshots of BTC-USD, 61.8 seconds apart, diffed
by `order_id`:

| | |
|---|---|
| Orders unchanged | **107,205 of 107,429 — 99.8%** |
| Churn inferred from snapshots | 6.9 /s |
| **Matching-engine sequence delta** | **328 /s** |

**Snapshots understate order-book activity by 48×.** The book looks static
across a minute during which the engine emitted 20,269 messages. The difference
is orders placed and cancelled between snapshots — invisible by construction.

**Seven of the sixteen catalogued features cannot be computed from snapshots,
and they are the seven M93 exists to test.** A snapshot-only fallback does not
reduce M93's scope; it cancels it.

## Measured planning figures

| | |
|---|---|
| Event rate (planning) | **328 /s** |
| Trades | 2.6 /s |
| Resting orders | 107,429 |
| Snapshot | 6.62 MB, 2.29× gzip |
| Event stream compression | **4.39×** gzip |
| **30-day storage** | **~51 GB** gzipped |
| **Data cost** | **$0** |

## Minimum recording duration: 30 days

Set by power, not convenience. The frozen conditioning design gives 4,096 cells
requiring 40,960 observations; effective independent samples are `days × 86400 / h`.

| Horizon | 7 d | 14 d | 30 d |
|---|---|---|---|
| 1 s | ✅ | ✅ | ✅ |
| 5 s | ✅ | ✅ | ✅ |
| 30 s | ❌ | ⚠️ | ✅ |
| 60 s | ❌ | ❌ | ✅ |

**This corrects the 14-day figure in the Phase 3 roadmap**, which was chosen
before the conditioning design was fixed.

## The gate

No information test runs until reconstruction passes all four validation tiers:
`L20_agreement ≥ 99.9%`, byte-identical replay, independent rebuild agreement,
and **10 of 10 adversarial faults detected** — including a deliberate inversion
of the maker-side field, which is the M92 failure mode injected on purpose.

**If the gate fails, M93 reports Outcome D and stops.** No statement is made
about information content, because on an unvalidated book such a statement
would be unfalsifiable — the M86 Phase 1 failure exactly.

## The blocker

**[FACT]** A persistent host for 30 days of recording does not exist. The M92
recorders are built and tested and have never run. This is Phase 2 critical-path
item I-1 and it is the milestone's only true blocker.
