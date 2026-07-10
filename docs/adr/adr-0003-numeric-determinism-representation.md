# ADR-0003 — Numeric Determinism Representation (Feature Engine)

| Field | Value |
|---|---|
| ADR ID | ADR-0003 |
| Status | **OPEN — decision deferred** |
| Date opened | 2026-07-10 |
| Concerns | `docs/18-feature-engine.md` §8.3 (numeric determinism policy); AC-18-7 |

## Context

`docs/18` §8.3 requires bit-stable reproducibility (FE-P1) for feature values and vectors, which requires an explicit floating-point/representation policy: pinned dependency versions, order-invariant or fixed-order aggregation, documented rounding at serialization boundaries. The one open question the policy does not answer is the underlying numeric representation: IEEE-754 double-precision floats with exact bit equality, versus fixed-precision decimal arithmetic. Both can satisfy determinism; they differ in performance, storage cost, cross-platform/cross-library hash stability, and interaction with existing numeric libraries (NumPy/pandas typically assume IEEE-754).

## Decision

**No decision is made by this ADR.** IEEE-754, `Decimal`, and fixed-point representations remain open candidates. This document exists to record that the question is tracked and to state the acceptance bar for closing it.

## Path to closure

Before this ADR can move to Approved, a focused benchmark must produce:

1. A determinism check: byte-identical hash reproduction of a representative feature vector across at least two platforms/architectures (per AC-18-7's cross-platform hash test requirement) for each candidate representation.
2. A performance comparison: throughput/latency of feature computation and vector assembly under realistic backfill and live-cadence workloads, for each candidate representation, against the NFR-03 latency budget (`docs/00` §5) and the Phase 3 backfill-throughput target (`docs/18` §11, "Performance").
3. A storage-cost comparison for L3 append-only persistence at the data volumes implied by the research period (`docs/04` §1, PD-04/PD-05).

## Consequences (of remaining open)

- `docs/18` AC-18-7 remains unchecked; Phase 3 exit (`docs/05`) cannot be claimed until this ADR is approved and its cross-platform hash test passes.
- No code, schema, or serialization format may assume a specific numeric representation until this ADR is approved — implementers must treat the representation as a configuration-level unknown, not default silently to IEEE-754 doubles.
