# Architecture Decision Records

| ADR | Title | Status | Date |
|---|---|---|---|
| [ADR-0001](adr-0001-documentation-renumbering.md) | Documentation renumbering (docs 15–18 reassignment) | **Approved** | 2026-07-10 |
| [ADR-0002](adr-0002-regime-taxonomy.md) | Market regime taxonomy: ten-regime, two-tier scheme | **Approved** | 2026-07-10 |
| [ADR-0003](adr-0003-numeric-determinism-representation.md) | Numeric determinism representation (Feature Engine) | **OPEN** — decision deferred pending a determinism + performance benchmark | opened 2026-07-10 |
| [ADR-0004](adr-0004-fingerprint-feature-tuple.md) | Reproducibility fingerprint: feature version tuple | **Approved** | 2026-07-10 |
| [ADR-0005](adr-0005-unified-parameter-registry.md) | Unified parameter registry governance (DOC-14/17/18) | **Candidate** — requirement recorded, implementation approach not yet decided | opened 2026-07-10 |

Format: one file per ADR, `adr-NNNN-title.md`. An ADR becomes immutable once its status is **Approved** (DOC-02 P-06 spirit); ADRs in **OPEN** or **Candidate** status are still subject to revision.

## Notes

- ADR-0003 must not be closed by guessing. Closure requires the benchmark described in its "Path to closure" section — a determinism check plus a performance comparison across candidate numeric representations. Do not select IEEE-754, `Decimal`, or fixed-point in code or config until this ADR is Approved.
- ADR-0005 records a requirement, not a design. The actual unification mechanism (which register absorbs the others, or a new neutral scheme) is deferred to a follow-up ADR once the real parameter surface exists (post `docs/10`, `docs/24`–`27`).
- Every ADR above is cross-referenced from the document(s) it amends. See each ADR's "Amends" / "Concerns" field for the exact sections touched.
