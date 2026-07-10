# ADR-0002 — Market Regime Taxonomy (ten-regime, two-tier scheme)

| Field | Value |
|---|---|
| ADR ID | ADR-0002 |
| Status | **Approved** |
| Date | 2026-07-10 |
| Amends | `docs/01-vision-and-scope.md` (B-06 blocker description); supersedes the six-regime sketch in `docs/00-architecture-foundation.md` §4 FR-INTEL-02 |
| Related | `docs/17-market-regime-engine.md` §3 (taxonomy structure, unchanged in content by this ADR) |

## Context

`docs/00` §4 FR-INTEL-02 (the historical/companion architectural foundation document, not part of the living 01–05 doc set) sketched a six-regime classification: `{bullish trend, bearish trend, balanced range, volatility expansion, transition, uncertain}`. `docs/01` §7 B-06 references "the six regimes" using this same count. `docs/17-market-regime-engine.md` §3.1, written later, defines a more complete ten-regime, two-tier taxonomy and states it "supersedes the six-regime list in DOC-01 §Planned-regimes" — an incorrect citation: `docs/01` contains no section named "Planned-regimes" and no regime list of its own; the six-regime sketch actually originates in `docs/00`, a historical/companion document that is not independently versioned going forward. This ADR corrects that citation and formally adopts DOC-17's taxonomy as authoritative.

## Decision

Adopt the ten-regime, two-tier taxonomy defined in `docs/17-market-regime-engine.md` §3.2, unchanged from its current text:

**Tier A — eligible for v1 research (classifiable by deterministic rules, thresholds pending B-06/`docs/10`):**
- Bull Trend
- Bear Trend
- Bull Expansion
- Bear Expansion
- Balanced Range
- Compression
- Transition
- Uncertain

**Tier B — defined, disabled (deterministic detectability unproven):**
- Accumulation
- Distribution

Tier B regimes remain in the taxonomy (stable IDs, schema slots) but the v1 classifier never emits them. Enabling either requires a successful `docs/15`-governed validation campaign and a new engine version, per `docs/17` §14 and this ADR.

## Consequences

- `docs/17` §3.1's "[DECISION FLAG]" is resolved; its citation is corrected to point at `docs/00` §4 FR-INTEL-02 rather than a nonexistent `docs/01` section.
- `docs/01` B-06 is reworded to reference the ten-regime taxonomy and to note that taxonomy *structure* is now settled — B-06 itself remains open because it also covers the RP-xx threshold *values* and the validation campaign, which are not decided by this ADR.
- `docs/17` AC-17-5 ("Taxonomy ADR approved") is satisfied by this ADR.
- This ADR does **not** set any RP-xx threshold value, dwell/hysteresis parameter, or precedence order — those remain owned by `docs/10-regime-definitions.md` (not yet written; see the DOC-10/DOC-17 responsibility split recorded in `docs/17`).
- `docs/00` is left unedited, as a historical/companion document superseded in this respect by `docs/01`/`docs/17`, not amended in place.
