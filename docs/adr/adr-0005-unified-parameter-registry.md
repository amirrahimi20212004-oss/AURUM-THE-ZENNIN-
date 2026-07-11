# ADR-0005 — Unified Parameter Registry Governance (candidate)

| Field | Value |
|---|---|
| ADR ID | ADR-0005 |
| Status | **Superseded by ADR-0012 (2026-07-11)** for the "which mechanism" question — FP-xx absorbs, implemented as `registry.parameters`/`parameter_versions`. Retained as the historical record of the requirement (DOC-02 P-06 spirit: ADRs are not rewritten). |
| Date opened | 2026-07-10 |
| Concerns | `docs/14-strategy-trend-pullback.md` §11 (strategy parameters); `docs/17-market-regime-engine.md` §4.3 (RP-xx register); `docs/18-feature-engine.md` §5 (FP-xx register) |

## Context

Three normative documents currently define overlapping-but-distinct parameter-numbering schemes with no reconciliation owner:

- `docs/14` §11 defines strategy-specific parameters (`k`, `leg_lookback`, `atr_period`, `ema_period`, …) directly in its own table, with defaults and allowed ranges, but no stable global ID scheme.
- `docs/17` §4.3 defines `RP-01`…`RP-21` (Regime Parameters) as its own register, explicitly deferring all values as unset pending B-06.
- `docs/18` §5 defines `FP-xx` (Feature Parameters) as, in its own words, the intended canonical register for "every numeric parameter (lookbacks, smoothing constants, percentile windows, swing width k, envelope definitions…)," and explicitly states that "FP entries referenced by DOC-14 (k, atr_period, ema_period…) and DOC-17 (RP-01…RP-21 map onto FP entries or engine-side config) must reconcile into one register at implementation time (open decision, §16)."

No document currently owns the reconciliation. Left unresolved, three parameter-ID schemes will independently acquire values, ranges, and ownership records, then require a retroactive merge — exactly the kind of unversioned-shadow-model drift `docs/18` §1 warns against for feature logic generally.

## Decision (recorded requirement, not yet implemented)

This ADR records, without yet approving an implementation:

**DOC-14 strategy parameters, DOC-17 RP-xx parameters, and DOC-18 FP-xx parameters must ultimately resolve into one parameter registry** with:

- globally unique, stable parameter IDs (never reused, even after deprecation — mirroring `docs/18` §5's `feature_id` discipline);
- a single declared owner per parameter (which module/config authored and may change it);
- independent versioning per parameter, immutable once referenced by any recorded decision (P-06);
- full lineage (which features/strategies/regimes consume each parameter, and which registered value/version they bind to).

**Not decided by this ADR:** whether the unification takes the form of FP-xx absorbing RP-xx and DOC-14's parameters, a new neutral ID scheme replacing all three, or a cross-reference/alias layer over the existing three registers. That is an implementation-time design question requiring its own follow-up ADR once `docs/10`, `docs/24`–`26`, and `docs/27` exist and the actual parameter surface is known.

## Consequences

- `docs/18` §16 item 1 and End-Matter §3 are updated to point at this ADR as the tracked (not yet resolved) form of the FP/RP unification requirement.
- No parameter numbering work should proceed on the assumption that DOC-14/17/18's current schemes are permanent — implementers should treat `k`, `atr_period`, `RP-xx`, and `FP-xx` identifiers as provisional until this ADR is superseded by an approved unification design.
- This ADR does not block any Phase 1–3 work, since no RP-xx or FP-xx value is set yet and DOC-14 remains unapproved (B-07 open).
