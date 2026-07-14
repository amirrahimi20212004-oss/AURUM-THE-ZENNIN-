# ADR-0016 — Holdout-Unlock Governance

| Field | Value |
|---|---|
| ADR ID | ADR-0016 |
| Status | **Approved** |
| Date | 2026-07-14 |
| Amends | Nothing in `docs/03`'s module map/import matrix/schema-ownership tables — no new module, no new schema, no new cross-module import edge. Strengthens `research.validation.check_holdout`'s existing enforcement of `docs/15` §5.4 ("exactly one holdout unlock per family") within the already-existing `research` schema. |
| Concerns | New table `research.holdout_unlocks`; new module `aurum_core.research.holdout_unlock`; Milestone 15 Part G |

## Context

The post-Milestone-14 audit found that `docs/15` §5.4's "exactly one holdout unlock per family" rule was enforced only *after the fact*, at validation time (`research.validation.check_holdout` counts existing `partition="holdout"` experiment rows and rejects a family with more than one). Nothing recorded *who* decided to spend a family's one holdout read, *when*, or *why* — the act of "unlocking" a holdout was indistinguishable, in the audit trail, from any other experiment write. Nothing stopped a second holdout attempt under a *different* `dataset_manifest_id` from being read as a fresh first look, since `check_holdout`'s own "more than one holdout-partition experiment" count is genuinely the only thing preventing that reuse today.

This is a real, if narrow, gap: `research.experiments.create_experiment` is a foundational, widely-depended-upon function with no concept of "authorization" at all — it accepts any `partition` value a caller supplies, including `"holdout"`, with no gate. Hard-gating `create_experiment` itself to require a prior authorization record would be a much larger, higher-blast-radius change (every existing caller across `research`/`challenger`/their test suites would need to supply one, for every partition, not just holdout), and was judged out of proportion to what this milestone was asked to fix. This ADR instead records a smaller, structurally-sound decision: **strengthen the validation-time check, not the write-time path**, while making the actual "who authorized this" record real, deterministic, and append-only rather than merely a documented convention.

## Decision

Add `research.holdout_unlock` (`aurum_core/research/holdout_unlock.py`) — a new, append-only `HoldoutUnlockRecord` and its one write path, `record_holdout_unlock(...)`, backed by a new table `research.holdout_unlocks` (Alembic migration `0020`, same schema/role as every other `research` table — additive only).

**Every unlock record carries**: `family_id`, `hypothesis_id`, `dataset_manifest_id`, `reviewer_identity` (a named, accountable human — never an AI agent, per P-08), `reason` (human-authored justification), `scope_note` (what this specific authorization covers, and by implication, what it does not), `authorized_at` (UTC, the reviewer's own stated decision time), and `recorded_at` (UTC, when the row was actually inserted).

**Exactly one unlock, ever, per family — never per manifest.** `family_id` is uniquely constrained at the database level on `research.holdout_unlocks`. `record_holdout_unlock` raises `HoldoutAlreadyUnlockedError` if a record already exists for `family_id`, regardless of the `dataset_manifest_id` supplied. A second dataset manifest is never treated as a permanent substitute for the family's first, already-consumed holdout read.

**No re-locking, no erasing history.** There is no update/delete function anywhere in this module — append-only (docs/02 P-06), identical to every other audit-adjacent ledger in this platform. An unlock can never be revoked, edited, or have its history rewritten.

**`research.validation.check_holdout` now requires a matching unlock record.** When exactly one holdout-partition experiment exists for a family (the existing precondition for even considering a verdict), `check_holdout` now also requires `get_holdout_unlock(family_id)` to return a record whose `dataset_manifest_id` matches the holdout experiment's own — otherwise the stage reports `insufficient_evidence` (never `proceed`, never `reject` — the evidence simply hasn't been authorized yet, which is not the same claim as "the evidence is bad"). This is a **strengthening only**: every existing path that previously reached `"proceed"` given a valid holdout run now additionally requires this record; no path that previously reached `"insufficient_evidence"`/`"reject"` can now reach `"proceed"` more easily.

**Deliberately out of scope, left to a future ADR if ever pursued**: gating `research.experiments.create_experiment` itself so an *unauthorized* holdout-partition experiment cannot even be written. Today, an operator can still write one (`check_holdout` will simply never let it validate past `insufficient_evidence` without a matching unlock record) — closing that remaining gap would touch a foundational function with many existing callers and deserves its own, separately-scoped decision rather than being bundled into this one.

## Consequences

- Three existing tests (`test_research_validation.py`'s `test_check_holdout_proceeds_when_gates_met_and_positive`, `test_check_holdout_rejects_when_avg_r_not_positive`, `test_check_holdout_rejects_when_below_minimum_trades`) and two existing `test_challenger_validation_pipeline.py` tests (`test_favourable_run_reaches_promotion_candidate`, `test_lifecycle_advances_through_every_expected_stage`) now call `record_holdout_unlock` before expecting their family's holdout stage to reach a metrics-based verdict — a disclosed, mechanical update, not a silent behavior change.
- `research.holdout_unlock` is exported from `aurum_core.research`'s public interface (`HoldoutUnlockRecord`, `HoldoutAlreadyUnlockedError`, `record_holdout_unlock`, `get_holdout_unlock`) — no other module needs to reach `research.holdout_unlock` directly.
- No import-linter contract changes: `research.holdout_unlock` only imports `research.db`/`research.models`/`common`, all already-permitted for `research`.
- `docs/15` §5.4's substantive rule ("exactly one holdout unlock per family") is unchanged; this ADR only changes *how confidently* that rule can now be attributed to an accountable human decision, and closes the "different manifest, fresh look" loophole the audit flagged.
- B-11 (strategy promotion thresholds) is unaffected — this ADR concerns *who may authorize spending the one holdout read*, not what threshold the holdout read must clear.
