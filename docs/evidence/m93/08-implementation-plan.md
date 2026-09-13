# M93 Part 9 — Implementation Plan

**Milestone specification, ready for implementation.**

---

## 0. Hard prerequisites — M93 cannot start without these

| # | Prerequisite | Status |
|---|---|---|
| P1 | **Persistent host**, 30 days continuous, ~60 GB disk | **[FACT] NOT DONE.** Phase 2 critical-path item I-1. |
| P2 | **Free Coinbase API key** with WS authentication | **[FACT]** Required — the venue refuses `full` unauthenticated. Not started. |
| P3 | Pre-registration (Parts 2–5) committed and pushed | Written; **commit is the start signal** |

**P1 is the binding constraint.** The recorders built in M92 are tested and
have never run, because this environment is ephemeral.

## 1. Engineering tasks

### T-1 · Live schema and semantics verification — 2 days

**The [INFERENCE] tags in Part 1 become [FACT] or the spec changes.**

1. Authenticate; subscribe `full`; capture 1 hour.
2. Verify **sequence contiguity** — the gap-detection design depends on it.
3. Verify the **observed-message to sequence-delta ratio** — Part 6's 328/s
   planning rate assumes 1.0.
4. Enumerate every `type` and its fields; compare against Part 1 §2.
5. Verify **price-time FIFO** — F2 (queue position) is meaningless otherwise.
6. Measure real bytes/message; re-cost Part 6 storage.

**Exit:** a verification report converting every Part 1 [INFERENCE] to [FACT] or
amending the spec. **Any surprise here is cheaper now than after 30 days of
recording.**

### T-2 · Recorder — 3 days

Extends `aurum_core.orderflow.recorder`. Reuses `JsonlSink`, date partitioning,
the maker-side guard and `SemanticsViolationError` — all built and tested in M92.

- WS client with authentication, reconnect, exponential backoff
- Bootstrap per Part 1 §4 — **buffer first, snapshot second**
- Sequence gap detection → resync
- `level=3` checkpoint every 15 min to `snapshots/`
- `integrity/` written by the recorder, never derived from events
- **Halt on unknown message type or missing field** (F10)

**Exit:** 24-hour unattended run, zero unhandled exceptions, integrity log written.

### T-3 · Reconstruction engine — 4 days

Pure, deterministic, no I/O. Part 1 §6. Integer mantissa/scale prices
(ADR-0003/0010). Per-level FIFO order lists for queue position.

**Exit:** Tier 1 invariants on a 24-hour replay, zero hard violations.

### T-4 · Validation harness — 4 days

All four tiers of Part 2, as a runnable suite.

- Tier 2: replay, byte-identical check, `L20_agreement`, `LFULL_agreement`
- Tier 3: `level2_batch` cross-check; `/trades` reconciliation; **M92 maker-side
  test re-run against reconstructed matches**
- Tier 4: all ten corruption injectors, each asserting **detection**

**Exit:** gate report. **T-3.4 (independent rebuild) is commissioned here and
runs in parallel** — spec only, no shared code.

### T-5 · Feature layer — 4 days

Sixteen features from Part 3, as pure functions over reconstructed state. All
parameters imported from `m93_parameters.py`; **no numeric literal for any
threshold anywhere else.**

**Exit:** unit tests per feature on synthetic books with known answers.

### T-6 · Information-content tests — 5 days

Part 4. CMI, conditional entropy, partial correlation, permutation nulls, BH-FDR
over all 160, four negative controls including the synthetic-book control.

**T4 (model-based importance) is built but not run** until T1–T3 report.

**Exit:** the full 160-row table, published whatever it shows.

### T-7 · Audit and reproducibility — 2 days

Lockbox with `SEALED` file and loader-enforced access; `audit/m93.jsonl`;
fingerprints on every published number; byte-identical re-run gate.

**Exit:** any published result reproduces byte-for-byte from its fingerprint.

## 2. Dependency graph

```mermaid
graph TD
  P1["P1 · Persistent host<br/>NOT DONE"] --> T2
  P2["P2 · Coinbase API key"] --> T1
  P3["P3 · Pre-registration commit"] --> T2
  T1["T-1 · Schema verification<br/>2d"] --> T2["T-2 · Recorder<br/>3d"]
  T1 --> T3["T-3 · Reconstruction engine<br/>4d"]
  T2 --> REC["30-day recording<br/>runs in background"]
  T3 --> T4["T-4 · Validation harness<br/>4d"]
  T2 --> T4
  T4 --> GATE{"Part 2 gate<br/>L20 >= 99.9%"}
  GATE -->|fail| D["Outcome D<br/>remediate, STOP"]
  GATE -->|pass| T5["T-5 · Feature layer<br/>4d"]
  REC --> T5
  T5 --> T6["T-6 · Information tests<br/>5d"]
  T6 --> T7["T-7 · Audit + reproducibility<br/>2d"]
  T7 --> OUT{"Outcome A / B / C"}
  T4 -.parallel, spec only.-> IND["T-3.4 · Independent rebuild"]
  IND --> GATE

  classDef block fill:#F3E1DE,stroke:#8C3A31,color:#3A1714
  classDef gate fill:#F0E4CF,stroke:#9A6B24,color:#3A2A10
  class P1,D block
  class GATE,OUT gate
```

**The critical path is the 30-day recording, not the engineering.** T-1 through
T-4 (13 days) complete while recording runs; T-5 onward needs the full window.

## 3. Testing sequence — strictly ordered

```
1. T-1 schema verification         ── no code trusted before the venue is
2. Tier 1 invariants (continuous)     characterised
3. Tier 2 replay + byte-identical
4. Tier 3 independent rebuild
5. Tier 4 adversarial corruption   ── GATE. Failure stops here.
6. Feature unit tests
7. Negative controls FIRST         ── before any real statistic is computed
8. T1–T3 information tests
9. T4 model importance             ── only if T1–T3 are non-null; seal broken once
```

**Step 7 before step 8 is deliberate.** Running the controls first means the
apparatus is shown to produce nothing on nothing **before** it is shown to
produce something on something.

## 4. Runtime, storage, compute

| | Estimate | Basis |
|---|---|---|
| **Engineering** | **24 days** (T-1…T-7), ~13 of them parallel with recording | task estimates above |
| **Recording** | **30 days** wall-clock | **[FACT]** power analysis, Part 6 §4 |
| **Total wall-clock** | **~6 weeks** | recording dominates |
| **Storage** | **~51 GB** gzipped — 42.6 events + 8.7 snapshots | **[FACT]** measured rates and ratios |
| **Compute — replay** | ~850M events, single-pass, O(1) per event | **[INFERENCE]** hours, not days |
| **Compute — features** | 16 features × 2.6M one-second samples | **[INFERENCE]** hours |
| **Compute — tests** | 160 tests × 400 permutations | **[INFERENCE]** the heaviest step; ~1–2 days. M92's comparable permutation runs took minutes at 2.4M rows, and this is ~1000× the work |
| **Data cost** | **$0** | **[FACT]** all sources free |

## 5. Deliverables

| # | Deliverable |
|---|---|
| 1 | T-1 verification report — every Part 1 [INFERENCE] resolved |
| 2 | Recorder + reconstruction engine, in `aurum_core.orderflow` |
| 3 | Four-tier validation report with `L20_agreement` and `LFULL_agreement` |
| 4 | 30-day event corpus with integrity log |
| 5 | **The full 160-row information-content table**, published whatever it shows |
| 6 | Per-day results for every day in the window |
| 7 | Audit trail, fingerprints, and the holdout's seal state |
| 8 | **Exactly one Part 8 recommendation** |

## 6. Risk register

| Risk | P | Impact | Mitigation |
|---|---|---|---|
| P1 persistent host not provisioned | **[INFERENCE] high** | **blocks everything** | Escalate now. This is the milestone's only true blocker. |
| Sequence not contiguous | 0.2 | redesign gap detection | T-1 catches it in 2 days |
| `full` rate ≫ 328/s | 0.25 | storage and compute scale up | T-1 measures it; re-cost before recording |
| Reconstruction fails the gate | **0.30** | Outcome D | Expected. Budgeted as T-3/T-4, not a surprise. |
| Venue changes schema mid-window | 0.1 | partial window loss | F10 halts loudly; window truncates cleanly |
| Recording interrupted | 0.3 | reduced effective days | Resync + integrity log; extend the window rather than interpolate |
| All controls fire (KR-6) | 0.15 | campaign invalidated | Reported as invalidated. **[FACT]** M92 precedent: this fired twice and was reported. |

## 7. What M93 does not do

No strategy. No alpha claim. No trading recommendation. No position sizing, no
backtest, no return estimate. No statement about any asset class other than
BTC-USD. No statement about exploitability at any horizon.

**M93 answers one question: does order-book state contain measurable information
that price alone does not — and can Aurum reconstruct a book well enough to be
believed when it answers?**
