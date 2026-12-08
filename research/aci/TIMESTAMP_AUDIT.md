# ACI Timestamp Integrity: Technical Audit of v1.1 (`fbd2953`)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Scope | `research/aci/TIMESTAMP_SPEC.md` v1.1 and its implementation (`store.py`, `schemas.py`, `coordinator.py`). **Review only. No code changed** |
| Method | Code reading, plus five synthetic probes (P1–P5) run in memory on test fixtures under the GMI-1 isolation hook. No files were written and no market data was used |
| Verdict | The four timestamp guarantees **hold under stated conditions**. TIMESTAMP_SPEC §3 **overstates two of them** (arrival-order independence; the "frontier" guarantee). Four implementation gaps (D-1 … D-4) are open and **not fixed (fixes need authorisation)** |

## 1. The four properties, precisely

| Property | Precise statement that the code supports | Code | Tests |
|---|---|---|---|
| **Replay determinism** | Given the same set of stored facts (all four times recorded) and the same stream version, the outputs are byte-identical regardless of load order. Basis: `load_recorded()` never recomputes times, and processing order is (effective_available_at, content_id) | `store.py:81–87` (`load_recorded`); `store.py:93–100` (ordering); `coordinator.py:90–96` | `test_timestamps.py::test_2_reprocessing_deterministic`; `test_inv1_determinism.py::*` |
| **Arrival-order independence** | Holds **only if**:<br>**(C1)** each identity is delivered once, or every copy has identical content **and** an identical `received_at`;<br>**(C2)** no conflicting duplicates occur;<br>**(C3)** no fact takes the LATE_AFTER_FRONTIER branch, or the ingestion / advance interleaving is identical | `store.py:54–67` (first-admitted copy wins); `store.py:31–36` (rule depends on the frontier at ingestion) | `test_timestamps.py::test_3_replay_independent_of_arrival_order` and `test_inv9_causal_ordering.py::test_delivery_order_irrelevant_given_receipts`. **Both use unique facts only (C1–C3 satisfied)**. Probes P1 / P2 show order dependence when C1 / C2 fail |
| **Live causality** | No record at evaluation time t uses a fact whose **recorded** `received_at` > t. Enforced by `effective ≥ received_at` (schema) and visibility on the effective time only. **Relative to the recorded receipt stamp**: the store cannot verify that a caller-supplied `received_at` is the true receipt. In replay, receipt is ASSUMED_AT_SOURCE_AVAILABILITY | `schemas.py:87–92`; `store.py:102–109` (`as_of`); `store.py:74–75` | `test_timestamps.py::test_1_no_use_before_receipt`; `test_inv9_causal_ordering.py::test_delayed_fact_effective_at_receipt` (records before receipt identical to a run without the fact) |
| **Frontier handling** | **If the caller passes `frontier = coordinator.watermark`**, a fact with max(source availability, receipt) ≤ frontier becomes effective at frontier + 1 ns (LATE_AFTER_FRONTIER). It is processed at the next advance and never enters processed history. **If the caller omits `frontier`, nothing prevents effective ≤ watermark** (D-1) | `store.py:31–36`, `store.py:69–79`; `coordinator.py:91,96` | `test_inv9_causal_ordering.py::test_receipt_behind_frontier_becomes_effective_after_frontier` (frontier passed). **No test of the omitted-frontier path**. Probe P3 shows the gap |

## 2. Confirmations

| Claim | Status | Evidence |
|---|---|---|
| Original source timestamps are immutable | **Confirmed** | `Fact` is a frozen dataclass (`schemas.py:36`). `add()` changes only received_at, effective_available_at, quality and receipt_basis via `replace()` (`store.py:77`). A re-delivery with a different source time but the same identity has a different content id and is QUARANTINED, not overwritten (`store.py:57`). Test: `test_5_never_backdated` (source times equal the delivered ones) |
| Corrections create new versions and preserve provenance | **Confirmed, with D-2** | New vintage; v1 retained; `provenance()` (`store.py:114–116`); vintage > 1 must cite `revision_of` (`schemas.py:94`). **Not checked: that `revision_of` names an existing accepted version** (probe P4: a correction citing a non-existent id is ACCEPTED). Test: `test_4_corrections_preserve_provenance` |
| Effective availability cannot be back-dated | **Confirmed relative to receipt and source availability** (schema check `schemas.py:90–91`; `load_recorded` refuses back-dated records). **Not guaranteed relative to the processing frontier** unless the caller passes it (D-1) | `test_5_never_backdated` |
| Reprocessing does not silently rewrite historical knowledge | **Confirmed for committed outputs**: the coordinator's segments are hash-verified, version namespaces are immutable (INV-5, INV-6), and `load_recorded` does not recompute times. **Not guaranteed for the fact set**: under D-1 a fact can be admitted with effective ≤ watermark. A later full recompute would then differ from the committed history (probe P3: incremental ≠ full). FactStore is in memory only (D-3) | `test_inv5_recovery.py`, `test_inv6_reprocessing.py`, `test_timestamps.py::test_2_*` |
| The tests establish the claimed guarantees | **Partly** | See §3 |

## 3. Do the tests establish the guarantees?

| Spec claim (TIMESTAMP_SPEC §3) | Test adequacy |
|---|---|
| Not used before receipt | **Adequate**: `test_delayed_fact_effective_at_receipt` is a counterfactual comparison. `test_1` is weaker (it checks the store's `as_of`, which follows from the schema invariant) |
| Reprocessing deterministic | **Adequate for in-memory recorded facts.** A durable ingestion log does not exist (D-3), so "identical immutable ingestion logs" is not yet a testable artefact |
| Replay independent of arrival order | **Over-claimed.** Established only for unique facts (C1–C3). Probes P1 (conflicting duplicates) and P2 (duplicate copies with different receipt stamps) produce order-dependent results |
| Corrections preserve provenance | **Adequate** for retention and visibility switching. **Does not test** `revision_of` integrity (D-2) |
| Never back-dated | **Adequate** relative to receipt and source. **Does not test** the omitted-frontier path (D-1) |

**Mutation check reported in `fbd2953`.** Reverting to a v1.0-style rule fails 6 of 8 timestamp and ordering tests.
This confirms the tests detect *that* regression. It does not cover D-1 … D-4.

## 4. Open defects and ambiguities (not fixed; each needs authorisation)

| ID | Defect | Probe result | Proposed fix (for authorisation) |
|---|---|---|---|
| **D-1** | The frontier is optional in `FactStore.add()`. A fact ingested after an advance without `frontier` can get effective ≤ watermark. It is then silently absent from committed history, and incremental ≠ full recompute | P3: status ACCEPTED; effective ≤ W; incremental ≠ full | The store holds its own committed frontier (set by the coordinator at commit) and applies the rule unconditionally. Add a test for the omitted-frontier path |
| **D-2** | `revision_of` is not checked against an existing accepted version, and vintage ordering is not checked | P4: correction to a non-existent id ACCEPTED | Require `revision_of` ∈ accepted content ids of the same base identity with a lower vintage; otherwise QUARANTINE |
| **D-3** | No durable, append-only ingestion log. `FactStore` and its `ingestion_log` are in memory, so replay determinism depends on the caller preserving accepted facts | P5: no persistence API | A hash-chained JSONL fact log (reuse `mr1/ledger.ChainLog`) written before admission; `load_recorded` reads from it |
| **D-4** | Duplicate policy is first-admitted-wins. Copies with different receipt stamps keep the first-processed copy's receipt, and conflicting copies keep the first. **Results are order-dependent when C1 / C2 fail** | P1: heads differ; P2: effective differs | Either (a) document C1–C3 as preconditions (spec text), or (b) make the rule order-free: keep the earliest `received_at` among identical copies (only if no evaluation has passed it), and quarantine **both** conflicting versions pending review |
| A-1 (ambiguity) | `received_at` is caller-supplied; live causality is only as good as the receipt stamp | — | The live ingestion adapter stamps receipt from the clock plane itself (not the caller); documented |
| A-2 (ambiguity) | TIMESTAMP_SPEC §3 wording ("Replay results do not depend on arrival order") is broader than the code | — | Restate with C1–C3 (or implement D-4 (b)) |

## 5. Bottom line

* **Hold now:** source times are immutable; nothing becomes effective before its recorded receipt or source
  availability; recorded facts reprocess deterministically.
* **Hold only conditionally:** arrival-order independence (C1–C3) and frontier protection (caller-passed frontier).
* **GR-36 compliance** (draft) should not be asserted for live use until D-1, D-3 and D-4 are resolved.
