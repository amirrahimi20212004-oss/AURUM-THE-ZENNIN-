# ACI Timestamp Specification v1.1 (change record)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner post-implementation review, item 1 ("ACI timestamp integrity") |
| Supersedes | The late-fact rule of ACI v1.0 (commit `9095404`, `research/aci/store.py`). Also the live-availability sentence of `research/gmi_review/WS_A_ACI_REFINEMENT.md` §5.1 and the GR-36 draft text in `research/mission/GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md`. Those files are unchanged; this document records the change |
| Defect corrected | v1.0 re-stamped a late fact by **overwriting** `available_time` with frontier + 1 ns. The source availability time was lost. v1.0 also let a fact received inside the lateness window keep its source availability, so a record could reflect information **before it was received** |

## 1. The four timestamps of a fact

| Field | Set by | When | Mutable? |
|---|---|---|---|
| `source_event_time` | Source | — | **Never** |
| `source_available_time` | The source's documented availability rule (for example bar end + 1 s) | — | **Never** |
| `received_at` | The store, at ingestion | Once | Never after ingestion |
| `effective_available_at` | The store, at ingestion (§2) | Once | Never after ingestion |

**Supporting fields:**
* `receipt_basis`: OBSERVED_RECEIPT (live), or ASSUMED_AT_SOURCE_AVAILABILITY (replay of held data, where receipt
  is taken as the documented availability).
* `quality`.
* `revision_of`: corrections only.

**Visibility.** `as_of(T)` and every evaluation use **only `effective_available_at`**.

The content id excludes all delivery fields (`received_at`, `effective_available_at`, `receipt_basis`, `quality`), so
a re-delivery is recognised as the same content.

## 2. Effective-availability rule (exact)

At ingestion, with receipt time r and processed frontier W (the coordinator's committed watermark; none in a pure
replay load):

```
e0 = max(source_available_time, r)
if W is given and e0 <= W:   effective_available_at = W + 1 ns   quality = LATE_AFTER_FRONTIER
else:                        effective_available_at = e0         quality = DELAYED_RECEIPT if r > source_available_time
                                                                           else OK
```

**Consequences:**
* effective ≥ received_at ≥ ingestion, and effective ≥ source_available_time. **Nothing is back-dated.**
* A fact can never enter an interval that has already been processed and committed.
* The LATE_AFTER_FRONTIER branch arises only when a receipt stamp lies at or behind the frontier (for example a batch
  carrying stale vendor receipt stamps). A live receipt stamped at "now" is always ahead of a frontier that lags by
  the lateness window.

**Reprocessing.**
* `load_recorded()` re-ingests stored facts with their stored timestamps. It validates them and **never recomputes**
  them, so replaying an ingestion log is deterministic.
* Validation refuses any stored fact whose effective time is earlier than its receipt or its source availability.

**Corrections.**
* A correction is a new vintage with `revision_of` = the corrected version's content id.
* All vintages are retained (`provenance()`).
* `as_of` returns the highest vintage whose effective time ≤ T.

## 3. Demonstrations (tests; `research/aci/tests/`)

| Owner requirement | Test(s) |
|---|---|
| Late facts cannot be used before receipt | `test_timestamps.py::test_1_no_use_before_receipt`: every fact visible at every record time has received_at ≤ t<br>`test_inv9_causal_ordering.py::test_delayed_fact_effective_at_receipt`: records before receipt are identical to a run without the fact |
| Reprocessing is deterministic | `test_timestamps.py::test_2_reprocessing_deterministic`: an ingestion log reloaded in 3 shuffled orders gives identical effective times and output head |
| Replay results do not depend on arrival order | `test_timestamps.py::test_3_replay_independent_of_arrival_order` (4 insertion orders → 1 head = full recompute)<br>`test_inv9_causal_ordering.py::test_delivery_order_irrelevant_given_receipts` |
| Corrections preserve original provenance | `test_timestamps.py::test_4_corrections_preserve_provenance`: v1 retained unaltered; v2 cites v1; as_of switches exactly at v2's effective time; a correction without `revision_of` is refused |
| Historical information is never silently back-dated | `test_timestamps.py::test_5_never_backdated`: effective ≥ receipt and ≥ source; source times equal the delivered ones; a back-dated stored record is refused; receipt times cannot be pre-set on `add()`<br>`test_inv9_causal_ordering.py::test_receipt_behind_frontier_becomes_effective_after_frontier` |

**Result:** 38 passed (2026-11-20).

**Mutation check (in-memory, not committed).** Restoring a v1.0-style rule (effective = source availability,
ignoring receipt and frontier) makes 6 of the 8 timestamp and ordering tests fail.

## 4. Proposed wording change to the GR-36 draft (for the decision document; not ratified)

> "In live operation, `effective_available_at` = max(source availability, receipt time). If that value is at or
> behind the processed frontier, it is set to the frontier plus one tick and marked LATE_AFTER_FRONTIER. Source
> timestamps are never modified and a fact is never back-dated."

This replaces the v1 draft sentence about "received before the processed frontier … keeps its source-defined
availability".
