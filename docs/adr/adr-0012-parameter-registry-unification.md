# ADR-0012 — Parameter Registry Unification (implements ADR-0005)

| Field | Value |
|---|---|
| ADR ID | ADR-0012 |
| Status | **Approved** |
| Date | 2026-07-11 |
| Amends | `docs/14-strategy-trend-pullback.md` §11 (parameter table — reference only, DOC-14 remains unapproved/B-07), `docs/17-market-regime-engine.md` §4.3 (RP-xx register), `docs/18-feature-engine.md` §5 (FP-xx register); supersedes ADR-0005's "not yet decided" status |
| Concerns | `registry` module (new `parameters`/`parameter_versions` tables) |

## Context

ADR-0005 recorded, without deciding, that DOC-14's bare-named strategy parameters (`k`, `leg_lookback`, `atr_period`, …), DOC-17's `RP-01`…`RP-21`, and DOC-18's `FP-xx` register must reconcile into one parameter registry, and explicitly left open which of three mechanisms would do it: FP-xx absorbing the others, a new neutral scheme, or a cross-reference/alias layer. Milestone 3 requires an actual, working parameter registry (task item 8) to make the foundational features it implements config-driven rather than literal-laden (FE-P4), so this decision can no longer be deferred.

## Decision

**FP-xx absorbs.** `docs/18` §5 already nominates itself as the nucleus of the unified register in its own text ("FP entries referenced by DOC-14... and DOC-17... must reconcile into one register"); adopting that as the actual global namespace, rather than inventing a fourth scheme, is the least-disruptive choice and matches the module (`intelligence`/Feature Engine) that will register the largest number of parameters first, since Milestone 3 implements features before any strategy or regime threshold exists.

### Mechanism

One registry table, owned by `registry` (the module already responsible for "immutable strategy/config/risk-profile versions" platform-wide, docs/03 §3, and already holding `transformation_versions` since Milestone 2 — parameters are the same kind of cross-cutting, versioned artifact):

- **`registry.parameters`** — the stable catalogue. Columns: `parameter_id` (globally unique, never reused, format `FP-NNNN` zero-padded four digits, e.g. `FP-0001`), `display_alias` (the document-local mnemonic this parameter is/was known by — `"k"`, `"RP-01"`, `"atr_period"`, `"leg_lookback"` — for human cross-referencing back to DOC-14/17/18 prose; **not** the identity, purely a label), `owner_module` (which module authored/may change it — `intelligence`, future `strategies`/`risk` when those exist), `description`, `unit` (era-safe unit string, e.g. `"candles"`, `"ATR-multiple"`, `"ratio"` — mirroring DOC-16 §6's era-safety requirement), `allowed_min`, `allowed_max` (nullable — the declared robustness-perturbation range, DOC-15 §5.3), `created_at`.
- **`registry.parameter_versions`** — the versioned *values*. Columns: `parameter_id` (FK), `version` (e.g. `"v1"`), `value` (stored as the same `DecimalValue`-shaped `(mantissa, scale)` pair as any other computed/config decimal quantity, per ADR-0010, for parameters that are numeric; a parameter whose value is inherently a count uses a plain integer column instead — declared per-parameter, not globally), `description`, `created_at`. Insert-only, exactly like every other `registry` table (P-06) — changing a parameter's value is a new version row, never an update; a recorded decision's fingerprint continues to resolve to the exact version it read (docs/04 §8 corrections policy, applied to parameters the same way it already applies to features/candles).
- `docs/14`'s bare names, `docs/17`'s `RP-xx`, and `docs/18`'s own `FP-xx` are all, going forward, **display aliases** into this one table — a document's prose may keep saying "RP-06" or "atr_period" for readability, but the authoritative, lineage-bearing identity any recorded decision, feature definition, or regime config actually binds to is the `FP-NNNN` `parameter_id`. Where DOC-17/DOC-14 assign a specific `RP-xx`/bare-name identifier to a not-yet-valued parameter, its `registry.parameters` row's `display_alias` records that exact string, so a future reader can find the DOC-17/DOC-14 prose that introduced it.
- No parameter value is fabricated by this ADR or by Milestone 3's implementation of it. Only the parameters this milestone's own foundational features genuinely need (rolling-window lengths, smoothing periods — mechanical computation parameters, not trading thresholds) receive real registered values; every DOC-14/17-specific threshold (`r_min`, `RP-01`..`RP-21` actual values, etc.) remains unset, exactly as those documents themselves insist, until B-06/B-07/B-11 resolve.

## Consequences

- `docs/18` §5, §16 item 1, and End-Matter §3 are updated to record this ADR (superseding ADR-0005) as the resolved unification mechanism.
- `docs/17` §4.3's RP-xx table is unchanged in content (no RP value is set by this ADR) but is now understood to be a *display-alias* layer over `registry.parameters`, not an independent numbering scheme, the next time any RP value is actually registered.
- `docs/14` §11's parameter table is unchanged in content for the same reason (DOC-14 remains PROPOSED/unapproved, B-07 open) — this ADR only fixes where a *future* approved version's parameter values would be registered.
- ADR-0005 is superseded by this ADR for the "which mechanism" question; ADR-0005 itself is left in place as the historical record of the requirement (not deleted — DOC-02 P-06 spirit: ADRs are not rewritten, superseded ADRs point forward).
- Any future strategy or regime-config parameter (once DOC-14/DOC-10 approve) registers into `registry.parameters`/`parameter_versions` using this same mechanism — no new registry is created for strategy or regime parameters specifically.
