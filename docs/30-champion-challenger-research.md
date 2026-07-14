# /docs/30-champion-challenger-research.md

# Project Aurum — Champion-Challenger Research Laboratory

| Field | Value |
|---|---|
| Document ID | DOC-30 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 14, direct task instruction |
| Not a `docs/05` §8 checklist item | See §1 — like `docs/29` (Milestone 13), no slot in `docs/05`'s Documentation Completion Checklist or its 21 mandated capability items names "champion-challenger research". This document exists because ADR-0015 introduces a new module, not because a reserved document number was filled. |

Conventions: P-xx (docs/02), B-xx (docs/01 §7), `docs/15` (DOC-15, the research framework this module orchestrates rather than restates), `docs/27` (DOC-27, the numeric validation/promotion gates this module reuses directly), ADR-0012 (parameter registry — the pattern this module's own champion/challenger parameter sets follow without registering into the *global* registry), ADR-0015 (this module's own architecture decision).

---

## 1. Purpose and Honesty Statement

This document defines `aurum_core.challenger`: the deterministic scientific-experimentation framework every future strategy-*parameter* improvement must pass through before it can ever be considered for promotion. It is not a document that names any new strategy content, threshold, or trading rule — it is a governance layer, exactly like `docs/15`/`docs/27` are for the research framework beneath it.

**The philosophy is absolute, and stated here exactly as the task that created this module stated it**: AI proposes. Deterministic research validates. Human approves. Never violated. Concretely:

- No code path in this module ever mutates a live strategy's actual trading logic.
- No code path in this module ever starts a real shadow or paper trading session (no import path exists to `aurum_core.shadow`/`aurum_core.paper` at all — an import-linter contract, not a convention).
- No code path in this module ever promotes a challenger to champion without an explicit, already-recorded `PROMOTION_RECOMMENDED` decision **and** a non-empty human identity string supplied as an argument.

**What this module reuses, not duplicates** (task brief: "Reuse existing implementations. Do NOT duplicate logic"): hypothesis registration (`research.hypotheses`, unchanged since Milestone 3), the experiment tracker and trial counter (`research.experiments`, unchanged since Milestone 4), the backtest engine (`research.backtest.run_backtest`, unchanged), walk-forward window generation (`research.walkforward`, unchanged), the robustness toolkit — parameter perturbation, Monte Carlo drawdown, bootstrap confidence intervals (`research.robustness`, unchanged), the validation battery and its numeric gates (`research.validation`/`research.gates`, unchanged since Milestone 11/`docs/27`), the four-outcome research-progression promotion recommendation (`research.promotion`, unchanged), and `registry.record_strategy_state_event` — whose `validation_status` enum has carried `"challenger"`/`"champion"` as valid values since Milestone 5's Strategy Registry, unused by any caller until this milestone.

**What is genuinely new**: `Champion`/`Challenger` records and the one-variable-diff rule that relates them (§3/§4); a lifecycle state machine for a challenger's own journey (§5); an orchestration layer that drives a challenger through every research stage automatically (§6); two new eligibility checks this module invents because no existing implementation covers them (§7); a champion-vs-challenger comparison report (§8); and a binary promotion recommendation one level above `research.promotion`'s own four-outcome verdict (§9).

## 2. Scope and Non-Goals

In scope: champion/challenger data model, the single-variable Scientific Method rule, the challenger lifecycle, orchestrating existing research primitives into one pipeline call, Shadow/Paper structural eligibility, comparison reporting, the binary promotion recommendation, and the human-gated mechanical act of promotion itself.

Non-goals: this document names no new strategy, no new numeric threshold beyond what `docs/27` already fixes, no ML/optimisation (NG-03 stands — a challenger's one varied value is always human- or AI-*proposed*, never machine-searched), no automatic promotion (NG-06), and no live execution of any kind. This module does not start a shadow or paper trading session; it only assesses whether a challenger is *structurally* ready for one to be started by something else, later, by a human decision.

## 3. Champion

A champion is the currently accepted research configuration for one strategy: a named, versioned set of parameter values (`aurum_core.challenger.champions.Champion`).

- **Immutable, never edited, never overwritten.** A `ChampionRow` is inserted exactly twice in this module's own code: `seed_initial_champion` (once, before any research-lab history exists for a strategy) and `create_promoted_champion` (called only by `promotion.promote_challenger`, after a human-approved promotion). Neither function ever performs an `UPDATE` — the database role itself (`aurum_challenger`) has no `UPDATE`/`DELETE` grant, a schema-level fact (§10), not merely an application convention.
- **Versioned by lineage, not by a mutable pointer.** Each strategy's champions form a simple, insert-only sequence (`champion_number`, 1, 2, 3, ...). "The current champion" is always derived as the highest `champion_number` for that `strategy_id` (`get_current_champion`) — there is no separate "current champion" column anywhere that could drift from the truth.
- **Parameter values are not registered into the global `registry.parameters` catalogue.** That catalogue (ADR-0012) exists for cross-cutting platform constants shared by many callers (`RSK-xx`, `VG-xx`); a champion's own parameter set is scoped to one strategy's one configuration and is stored directly on the `ChampionRow`/`ChallengerRow` as a content-addressed value map, exactly as `paper.session` already stores its own `instrument_metadata_ref`/`cost_assumptions_ref` content addresses (ADR-0014 precedent) rather than registering every simulated session's account facts globally.

## 4. Challenger and the Single-Variable Scientific Method Rule

A challenger represents one experimental variation of its parent champion (`aurum_core.challenger.challengers.Challenger`). **Exactly one named parameter may differ.**

This is enforced *structurally*, not merely checked after the fact: `create_challenger`'s public signature accepts only a single `varied_parameter_id`/`new_value` pair — never a full replacement parameter map a caller could accidentally diverge in more than one place. The function itself computes the challenger's full parameter set as "the champion's own values, with exactly one override," so a two-variable challenger is not a validation failure this API can even attempt — it is unrepresentable. `validate_single_variable_diff` exists alongside this as an independent, directly testable defense-in-depth check (and is exercised directly by a dedicated adversarial test reproducing the task brief's own example: "never allow ATR + Stop + Session in the same challenger") for any future caller that does construct two full parameter maps to compare.

**Nothing may exist without a hypothesis** (task brief, echoing `docs/15` §4.3 verbatim): `create_challenger` refuses to run unless `hypothesis_id` is already registered via `research.hypotheses.register_hypothesis` — reusing that module's own `latest_status` check by direct call, not re-derived.

## 5. Experiment Lifecycle

```
draft -> queued -> running -> {completed, failed}
completed -> validated
validated -> {rejected, promotion_candidate}
promotion_candidate -> {promoted, rejected}
{rejected, promoted, failed} -> archived
```

**Honesty note on the task brief's own lifecycle diagram**: it lists every reachable status as one downward chain, with `rejected` appearing after `validated` and before `promotion_candidate`. Read literally as a single mandatory path, this is impossible — a rejected challenger does not also become a promotion candidate afterwards. Read together with the brief's own "Promotion" section (a binary `PROMOTION_RECOMMENDED`/`DO_NOT_PROMOTE` branch) and its Audit Trail vocabulary (`rejected` as one of several final dispositions), the honest reading is that `rejected` is a **terminal branch from `validated`** (and, more rarely, from `promotion_candidate` itself, if a human declines a recommended promotion) — never a mandatory waypoint before promotion. `aurum_core.challenger.lifecycle` enforces exactly this reading via an explicit legal-transition table (`LifecycleError` on any other jump), not merely documentation.

A fourth, non-terminal outcome exists that the task brief's diagram does not separately name: when `research.promotion.recommend_promotion` reports `needs_more_evidence` or `continue_research` (evidence honestly incomplete — a walk-forward window or holdout stage simply has not run yet), the challenger **stays at `validated`**, neither advanced toward promotion nor rejected. This is not a gap in the lifecycle; it is the same discipline `docs/15` §7 already applies everywhere else ("insufficient evidence" is a legitimate majority outcome, never coerced into a false pass or a false failure). A later `run_challenger_validation` call for the same challenger, supplying the missing evidence, may still move it forward.

Status is never a mutable column: exactly `shadow`/`paper`'s own "current state is always the latest event" pattern, applied to `challenger_events` rows of `kind="lifecycle_status_changed"`. `archive_challenger` records a final disposition (`accepted`/`rejected`/`abandoned`/`superseded`/`failed`, task brief's own Audit Trail vocabulary) independent of the lifecycle status a challenger already reached.

## 6. Validation Pipeline

`aurum_core.challenger.validation_pipeline.run_challenger_validation` drives one challenger through every stage the task brief names, automatically, in order:

| Stage | Reused from |
|---|---|
| Backtest (in-sample, out-of-sample) | `research.backtest.run_backtest`, `research.experiments.create_experiment`/`.record_trade` |
| Walk Forward | Caller-supplied `WalkForwardWindow`s (`research.walkforward`), each re-run through `run_backtest`; `research.validation.check_walk_forward` |
| Robustness | `research.robustness.perturb_parameter` (applied to the challenger's own one varied parameter — the literal intersection of "one independent variable" and "plateau, not peak," `docs/15` §5.3), `.monte_carlo_trade_order_drawdown`, `.bootstrap_confidence_interval` |
| Validation Gates | `research.gates.ValidationGates`/`research_validation_gates()`, `research.validation.run_validation_pipeline` |
| Promotion Gates (research-progression) | `research.promotion.recommend_promotion` |
| Shadow Eligibility | New this milestone — §7 |
| Paper Eligibility | New this milestone — §7 |

A genuine failure (never a normal reject/insufficient-evidence outcome) halts the challenger (`failed`, an audit event recorded) and re-raises — mirroring `shadow.runner.run_shadow_cycle`/`paper.broker.run_paper_cycle`'s own halt-on-exception discipline exactly.

**A genuine, small production fix this milestone required, not a workaround**: `research.validation.check_contamination` flags a family as contaminated whenever a non-holdout partition's own `dataset_manifest_id` matches the holdout partition's — the same manifest-scoped gate `research.snapshots.assert_not_holdout` already enforces one level down. `run_challenger_validation` therefore requires a `holdout_dataset_manifest_id` distinct from `dataset_manifest_id` whenever a holdout window is supplied. This mirrors exactly how `test_research_validation.py`'s own contamination fixtures are already constructed — not a new rule invented for this module.

When a challenger reaches `promotion_candidate`, `run_challenger_validation` also calls `registry.record_strategy_state_event(validation_status="challenger", ...)` — a genuine, existing-mechanism integration (that value has been valid since Milestone 5) rather than a new, parallel status store.

## 7. Shadow and Paper Eligibility

`aurum_core.challenger.eligibility` provides two deterministic, reason-coded structural readiness checks — the two pipeline stages the task brief names with no existing implementation to reuse.

**"Eligible" means "this challenger's own evidence and the strategy's registry state present no structural reason a human could not decide to start a shadow (or paper) campaign for it" — it is never itself that decision, and it never starts one.** This module has no import path to `aurum_core.shadow`/`aurum_core.paper` at all (an import-linter contract, §10) — eligibility is computed entirely from the challenger's own already-computed `ValidationReport`/`PromotionAssessment` and the strategy's own registry operational state, never by reading or writing shadow/paper session data.

`evaluate_shadow_eligibility` requires: a clean holdout region, `research.promotion`'s own ceiling (`candidate_for_validation`), no rejected validation stage, a recorded strategy operational state, and that state not `health_state="suspended"`. `evaluate_paper_eligibility` requires shadow eligibility to already hold — paper trading fills simulated orders and evolves a real ledger (`docs/29` §1), a materially larger commitment than shadow's pure observation, so this module treats paper as the stricter of the two tiers rather than an independent parallel one. This ordering is this module's own policy choice, not a number `docs/15`/`docs/27`/`docs/29` already fixed.

## 8. Comparison Reports

`aurum_core.challenger.comparison.generate_comparison_report` produces champion-vs-challenger structured data only — **no AI-written conclusions**, exactly the task brief's own requirement. Every figure is either an already-persisted metric (`research.metrics`, or this module's own new `compute_session_breakdown`, §8.1) or a pure reduction over already-persisted `research.experiments`/`.trades` records, mirroring `research.reports`'s "generated from tracker records only" discipline (DOC-15 §7 AC-15-3) applied to a champion/challenger pair instead of one family.

Included: headline metric deltas (expectancy, profit factor, Sharpe, recovery factor, max drawdown, win rate, trade count — challenger minus champion, `None` when the champion has no recorded research evidence of its own, e.g. a `source="seed"` champion never run through this laboratory — honestly absent, never a fabricated zero or tie), regime and session breakdowns for both sides, a confidence reference (pointing at the bootstrap interval `validation_pipeline` already computed and persisted — never recomputed a second time with a possibly different seed), a calibration ratio, a stability summary, and parameter sensitivity.

### 8.1 Two Fields Defined Precisely, Because No Existing Document Names a Number for Them

- **Calibration.** This framework makes no probability predictions (no ML, NG-03 stands) — "calibration" cannot mean the usual "predicted probability vs. realised frequency." Defined here as the challenger's own out-of-sample/in-sample average-R ratio: the identical quantity `docs/27` VG-03's walk-forward efficiency ratio already uses, computed once at the whole-challenger level instead of per window. `1.0` reads as "OOS matched IS exactly"; further from `1.0` (particularly below it) reads as the classic overfitting signature. Descriptive only — never a pass/fail threshold; that remains VG-03/`research.validation`'s job.
- **Stability.** The count of walk-forward windows run and how many of them had a positive `average_r` — a plain, auditable summary of `per_window_metrics`, not a new statistic invented for this document.

**Session breakdown** (`aurum_core.challenger.metrics.compute_session_breakdown`) is the one grouping `research.metrics` did not already have — strategy and regime breakdowns existed since Milestone 11; session did not. It reuses `research.metrics.compute_metrics` for the per-group computation and `intelligence.sessions.classify_session` (docs/07, unchanged) for the label, mirroring `compute_regime_breakdown`'s own "reuse an existing pure classifier, add only the grouping" shape exactly.

**Parameter sensitivity** is read back from the raw perturbation trials `validation_pipeline` already persisted (`challenger_events`, `kind="parameter_sensitivity_recorded"`) — never recomputed a second time.

## 9. Promotion

**The framework never promotes automatically.** `aurum_core.challenger.promotion.evaluate_promotion_decision` produces exactly one of two outcomes — `PROMOTION_RECOMMENDED` or `DO_NOT_PROMOTE`, never anything else — from three inputs: the research-progression ceiling (`candidate_for_validation`, `docs/27` §8's own ceiling, never higher), shadow eligibility, and paper eligibility. Any one missing yields `DO_NOT_PROMOTE`, with every contributing reason surfaced.

`promote_challenger` is the **only** function anywhere in this package that may insert a new champion after the initial seed. It is never called by `validation_pipeline`, `comparison`, or any other function in this package (grep-verifiable — it appears nowhere but its own definition and its own tests). It structurally refuses to run without both:

- a stored `PROMOTION_RECOMMENDED` decision for that exact challenger (never re-evaluated at promotion time — trusts only what is already on record, `docs/15` §7's "generated from tracker records only" applied to a decision instead of a report), and
- a non-empty human `approved_by` identity string, plus a non-empty `approval_note` — mirroring DOC-15 §8.2's "human approval recorded with identity" and AC-15-4's "promotion without them must be impossible."

On success it inserts the new `ChampionRow`, advances the challenger's lifecycle to `promoted`, and reuses `registry.record_strategy_state_event` (already-existing mechanism, `validation_status="champion"` already a valid value) — never a second, parallel state store.

## 10. Audit Trail

Every table this module owns (`champions`, `challengers`, `challenger_events`) is append-only at the database level: the `aurum_challenger` role has `SELECT`/`INSERT` only, no `UPDATE`/`DELETE` — a schema-enforced fact, proven by dedicated tests (`test_challenger_schema_grants.py`), not merely a convention. **Nothing may be deleted, and nothing is** — a rejected, abandoned, or superseded challenger remains queryable forever via `list_challengers_for_champion`/`list_status_history`, exactly like a failed research experiment already does in `research.experiments`.

## 11. Future AI Compatibility

A future AI research agent may call exactly two functions in this whole package without first requiring a human identity: `research.hypotheses.register_hypothesis` (proposing a hypothesis document) and `challenger.create_challenger` (proposing one single-variable configuration). Nothing else in this package is reachable without a human identity string already required as an argument — `promote_challenger` requires `approved_by`; nothing autonomously calls it. This satisfies the task brief's own constraint precisely: AI may create hypotheses and challenger configurations; it may never modify a champion, change a live parameter, promote itself, or rewrite strategy code — none of those capabilities exist anywhere in this module's own call graph reachable from hypothesis/challenger creation alone.

## 12. Database

New schema `challenger` (migration `0018`), role `aurum_challenger` (`SELECT`/`INSERT` only), three tables: `champions`, `challengers`, `challenger_events` (the last, a generic append-only `kind`-discriminated log, mirrors `shadow_events`/`paper_events` exactly). Additive only — no existing schema, table, column, or role is modified.

## 13. Resolution Status

**Resolves nothing new.** B-01 (real vendor data), B-03 (spread), B-04/B-05 (account/sizing model), B-06 (regime thresholds), B-07 (strategy §16 sign-off), B-09 (fill-model magnitudes), B-10 (news calendar), B-11 (validation/promotion gates), B-12 (alert delivery), and B-14 (broker integration) are all unchanged — this module is a governance/orchestration layer over already-existing research primitives, not a new source of real trade data, real broker facts, or real gate thresholds.

**What genuinely is new**: the platform's first structural mechanism relating a "champion" and a "challenger" configuration for the same strategy, the first structural enforcement of the single-variable Scientific Method rule, and the first binary (`PROMOTION_RECOMMENDED`/`DO_NOT_PROMOTE`) synthesis of research evidence plus operational eligibility — always human-gated, never autonomous.

## 14. Acceptance Criteria for This Document

- [x] AC-30-1: A challenger can never be created varying more than one parameter — proven structurally (API shape) and by a dedicated adversarial test (§4).
- [x] AC-30-2: No experiment may exist without a registered hypothesis — proven by a dedicated test refusing an unregistered `hypothesis_id` (§4).
- [x] AC-30-3: Every lifecycle transition is checked against an explicit legal-transition table; illegal transitions raise (§5).
- [x] AC-30-4: The validation pipeline reuses every existing research primitive by direct call — no statistic, gate, or fill rule is re-derived (§6).
- [x] AC-30-5: `promote_challenger` is unreachable without both a recorded `PROMOTION_RECOMMENDED` decision and a non-empty human identity — proven by dedicated adversarial tests (§9).
- [x] AC-30-6: This module has no import path to `aurum_core.shadow`/`aurum_core.paper`/`aurum_core.pipeline`/`aurum_core.api`/`aurum_core.ai_gateway`/`aurum_core.signals` — enforced by import-linter, not documentation alone (§7, §10).
- [x] AC-30-7: Every table this module owns is append-only at the database level, proven by dedicated schema-grant tests (§10).

---
*End of DOC-30.*
