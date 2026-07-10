# ADR-0001 — Documentation Renumbering (docs 15–18 reassignment)

| Field | Value |
|---|---|
| ADR ID | ADR-0001 |
| Status | **Approved** |
| Date | 2026-07-10 |
| Amends | `docs/05-development-roadmap.md` §8 (Documentation Completion Checklist); all cross-references to the displaced filenames |
| Related | `docs/README.md` (renumbering note, status table) |

## Context

`docs/05` §8 originally reserved `docs/15`–`docs/18` for the four strategy specifications and the validation/promotion-gates document (15 failed-breakout, 16 opening-drive, 17 range-reversion, 18 validation-and-promotion-gates). When those slots were actually authored, `docs/15`, `16`, `17`, and `18` were assigned instead to the Research Framework, the Gold Market Behaviour knowledge base, the Market Regime Engine spec, and the Feature Engine spec, respectively — each of which flagged the collision in its own header ("Numbering note") and proposed displacing the four originally-planned documents to `docs/24`–`27`.

`docs/05` §8 itself was never updated to reflect this: its checklist table still named the strategy specs and gates doc using the old, now-occupied filenames. Numerous other documents (`docs/14`, `docs/15`) referred to the validation/promotion-gates document as "DOC-18," which after the collision incorrectly pointed at the Feature Engine spec instead.

## Decision

Adopt the renumbering scheme already documented in `docs/README.md`:

- `docs/24-strategy-failed-breakout.md` (previously would-have-been `docs/15`)
- `docs/25-strategy-opening-drive.md` (previously would-have-been `docs/16`)
- `docs/26-strategy-range-reversion.md` (previously would-have-been `docs/17`)
- `docs/27-validation-and-promotion-gates.md` (previously would-have-been `docs/18`; owns B-11)

`docs/05` §8 is updated so its checklist uses these canonical filenames directly and no longer references the displaced ones. Every document that referred to "DOC-18 (B-11)" or "DOC-18" meaning the validation/promotion-gates document (`docs/14`, `docs/15`) is updated to reference `docs/27 (B-11)` instead. `docs/17`'s and `docs/18`'s own "Numbering note" headers are updated from "pending" to "adopted."

## Consequences

- `docs/05` §8, `docs/14`, `docs/15`, `docs/17`, `docs/18`, and `docs/README.md` are amended by this ADR (see change summary in the accompanying commit/session record).
- `docs/24`–`27` do not exist yet; their filenames are now reserved and canonical. They remain required documents per `docs/05` §8 and are not authored by this ADR.
- No numbering collision remains unresolved in the current (00–05, 14–18) document set.
