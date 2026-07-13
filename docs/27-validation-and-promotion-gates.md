# /docs/27-validation-and-promotion-gates.md

# Project Aurum — Validation and Promotion Gates

| Field | Value |
|---|---|
| Document ID | DOC-27 |
| Status | APPROVED-DRAFT — **B-11 further resolved, not closed** (see §9: real, deterministic gates are activated; every numeric value below is a research default, not an empirically validated one) |
| Version | 0.1.0 |
| Resolves | B-11 (partially — see §9 for exactly what remains) |
| Renumbered from | Displaced `docs/18` per ADR-0001 (`docs/05` §8 item 13; `docs/README.md` "Renumbering amendment") |
| Written | Milestone 11, per direct instruction ("Create validation documentation if absent") and `docs/15`'s own explicit hand-off: "Numeric gates live in `docs/27` (B-11). This framework fixes the *invariants*." |
| Scope discipline | This document does **not** restate `docs/15`'s process invariants (partition discipline, trial accounting, review roles, promotion state machine) — see `docs/15` for all of that. This document owns *numbers*: every `[PROPOSED]` value `docs/15` deferred to here, fixed to a concrete threshold with a stated basis. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), VG-xx (this document's own threshold register, §4 — `registry.parameters` display aliases per ADR-0012), ADR-0004 (fingerprint tuple), ADR-0012 (parameter registry).

---

## 1. Purpose and Honesty Statement

`docs/15` §11 lists, verbatim, the numeric gates it deliberately left open: "minimum trade counts, OOS degradation tolerance, walk-forward scheme and efficiency floor, robustness bounds, shadow duration/trade minimum, holdout length," plus the multiplicity-adjustment method (§5.2) and complexity-budget ratio (§5.3). Every one of these was `[PROPOSED]` prose in `docs/15`, never a number a program could compare against. B-01 (real historical XAU/USD data) remains open, so **none of the values below has been checked against a single real trade** — this document cannot and does not claim otherwise.

What it does do, honestly: fix every open number to a concrete, stated, checkable value — sourced directly from `docs/15`'s own `[PROPOSED]` figures where one exists, or registered as an explicit `[RESEARCH DEFAULT — UNVALIDATED]` parameter with a stated rationale where `docs/15` left the number itself open. This is the identical discipline `docs/10` applied to regime thresholds (Milestone 9) and `docs/09` applied to risk thresholds (Milestone 10) — real numbers, honestly unvalidated, activating real deterministic behaviour instead of a permanent "insufficient evidence" placeholder.

**What activation changes**: before this document, `research.validation`'s stage functions (`check_in_sample`, `check_out_of_sample`, `check_walk_forward`, `check_multiplicity`, `check_holdout`, `check_robustness`) always returned `insufficient_evidence`, explicitly because "B-11 unset — numeric gate not available in `docs/27`." After this document, those same functions can compare real evidence (trade counts, walk-forward efficiency, robustness artifacts) against these real (if unvalidated) thresholds and emit a genuine `proceed`/`revise`/`reject` verdict — never a fabricated claim that a threshold is empirically correct, only an honest claim that a stated, documented rule was or wasn't met. Calling a function without supplying these gates (`gates=None`) preserves the exact prior "insufficient evidence, B-11 unset" behaviour unchanged — nothing that depended on the old behaviour breaks.

## 2. Scope: What This Document Fixes

Every `docs/15` cross-reference to `docs/27`, resolved here:

| `docs/15` reference | Resolved in |
|---|---|
| §5.1 holdout length | §4 VG-11 |
| §5.2 multiplicity adjustment method | §5 |
| §5.3 complexity budget ratio | §4 VG-05 |
| §6 minimum trade counts (IS/OOS) | §4 VG-01/VG-02 |
| §6 walk-forward efficiency | §4 VG-03/VG-04 |
| §6 robustness bounds | §4 VG-08/VG-09 |
| §7 shadow duration/trade minimum | §4 VG-12/VG-13 |
| §8.4 rollback drawdown trigger | §4 VG-14 |

**Not resolved here, and explicitly out of this milestone's scope** (§9): the complexity-budget ratio's *statistical justification*, the "family boundary" definition (`docs/15` §11), and anything about shadow trading or rollback *execution* — no shadow-trading system exists yet (NG per this milestone's own instructions: no live execution), so VG-11/VG-12/VG-13/VG-14 are documented, registered numbers with no consuming code this milestone — see §6.

## 3. Walk-Forward Methodology

`research.walkforward` (Milestone 4, extended Milestone 11) implements two window-generation schemes, both pure timestamp arithmetic — no candle data is read to generate a window, so no look-ahead is even structurally possible:

- **Rolling** (`scheme_version="v1-rolling"`, unchanged since Milestone 4): each window's train period is a fixed-length span that slides forward by `step` (default: equal to the test span, so windows tile with no gap and no overlap). `train_end == test_start` exactly, by construction (`WalkForwardWindow.__post_init__` enforces this, not merely a convention).
- **Expanding** (`scheme_version="v1-expanding"`, new this milestone): each window's train period starts at the *same* fixed anchor (`start`) and grows — `train_end` advances by `step` each window while `train_start` never moves. Test span and separation guarantee are identical to rolling. Chosen because both are named explicitly in `docs/15`'s own vocabulary ("Walk-forward windows | Temporal stability | Generated procedurally") without picking one — a real strategy family may prefer either (rolling discounts old regimes; expanding uses all available history), and neither is empirically preferred over the other absent real data.

Both schemes are deterministic given `(start, end, train_span, test_span, step)` — the identical five inputs always produce the identical window sequence, satisfying `docs/02` P-01/P-07 (no randomness anywhere in window generation) and DOC-15 §5.5 (replayability).

## 4. Threshold Register (all `[RESEARCH DEFAULT — UNVALIDATED]` unless marked `docs/15`-sourced)

Registered in `registry.parameters` under `parameter_id` `FP-0016`–`FP-0027` (continuing the FP-xx sequence from Milestone 10's `FP-0015` — ADR-0012), `display_alias` `VG-01`…`VG-12`. Two are documented but not registered/consumed by code this milestone (§6): VG-13/VG-14.

| Alias | Name | v1 Default | Source / Rationale |
|---|---|---|---|
| VG-01 | `min_in_sample_trades` | **100** | **`docs/15` §6-sourced** ("Minimum evidence... ≥ 100 IS"). |
| VG-02 | `min_out_of_sample_trades` | **40** | **`docs/15` §6-sourced** ("≥ 40 OOS"). |
| VG-03 | `walk_forward_efficiency_floor` | **0.5** | Research default. The ratio of OOS-window average R to IS-window average R (`docs/15` §6's "walk-forward efficiency") falling below half indicates the effect is materially decaying out of sample — a conservative round fraction chosen as a plateau/degradation criterion, not fit to any observed data. |
| VG-04 | `min_walk_forward_windows` | **3** | Research default. Fewer than three temporal windows cannot distinguish a genuine trend from a single data point — three is the smallest count that supports a trend judgement at all. |
| VG-05 | `complexity_budget_trades_per_parameter` | **30** | **`docs/15` §5.3-sourced** ("≥ 30 trades per free parameter"). |
| VG-06 | `trial_budget_per_family` | **20** | Research default. Conservative cap chosen so genuine walk-forward/robustness variation (§3's two schemes alone can produce several legitimate trials) is not immediately flagged, while still catching runaway multiplicity before it silently balloons unnoticed (`docs/15` §5.2). |
| VG-07 | `multiplicity_base_confidence_level` | **0.95** | Standard statistical convention — the same default `research.robustness.bootstrap_confidence_interval` already uses. See §5 for how `trial_budget_per_family`'s companion, the family's actual trial count `N`, adjusts this base level; this VG is the *unadjusted* starting point, not itself the applied threshold. |
| VG-08 | `robustness_drawdown_multiple` | **2.0** | Research default. The seeded Monte Carlo worst-case drawdown (`research.robustness.monte_carlo_trade_order_drawdown`, already implemented) must not exceed this multiple of the single historical max drawdown actually observed — a worse multiple indicates the one historical trade sequence was unusually forgiving compared to plausible reorderings of the same trades. |
| VG-09 | `robustness_min_perturbation_trials` | **5** | Research default. Fewer than five parameter-perturbation draws (`research.robustness.perturb_parameter`) cannot support a "plateau, not peak" judgement (`docs/15` §5.3). |
| VG-10 | `holdout_min_trades` | **20** | Research default, deliberately lower than VG-01/VG-02 — the holdout protocol (`docs/15` §5.4) permits exactly *one* evaluation ever, so its own minimum-evidence bar is necessarily smaller than a partition a family can re-visit. |
| VG-11 | `holdout_length_months` | **18** (never below **12**) | **`docs/15` §5.1-sourced** ("[PROPOSED: holdout = most recent ~18 months, never less than 12; confirm in B-11]") — adopted verbatim, not re-derived. |
| VG-12 | `shadow_duration_weeks` | **4** | **`docs/15` §7-sourced** ("[PROPOSED ≥ 4 weeks...]"). |
| — | `shadow_min_trades` (VG-13) | **15** | Research default — `docs/15` §7 left the "minimum shadow trade count" wholly unresolved; a small, round, conservative floor, not registered this milestone (§6). |
| — | `rollback_drawdown_multiple` (VG-14) | **1.5** | Research default — a live/shadow drawdown exceeding this multiple of the strategy's own validation-time `max_drawdown_r` triggers the automatic rollback `docs/15` §8.4 already names as an invariant; not registered this milestone (§6). |

## 5. Multiplicity Adjustment Method

`docs/15` §5.2 left the adjustment method itself open ("deflated performance metrics / White's reality-check-style resampling — selected in `docs/27`"). This document selects the simplest, most conservative, textbook-standard option: a **Bonferroni correction** applied to the confidence level `research.robustness.bootstrap_confidence_interval` already computes.

```
adjusted_alpha = (1 − VG-07) / N
adjusted_confidence_level = 1 − adjusted_alpha
```

where `N` is the family's actual trial count (`research.experiments.next_trial_number` minus one — the true count read from the append-only ledger, never caller-supplied, `docs/15` §5.2's own requirement). A family with `N=1` uses the unadjusted `VG-07=0.95`; a family with `N=20` (at `trial_budget_per_family`, VG-06) uses `1 − 0.05/20 = 0.9975` — a much wider, more conservative interval, exactly the intended effect of a multiplicity correction (more trials ⇒ a stricter bar before any one of them is trusted). Bonferroni is deliberately the most conservative common method available (it does not assume independence between trials, unlike some alternatives) — chosen because a false-conservative result (missing a real edge) is the honest failure mode this platform prefers (`docs/01` §6: "Aurum prefers a missed signal over a wrong signal"), never the reverse.

## 6. Explicitly Not Wired to Code This Milestone

VG-11 (holdout length), VG-12 (shadow duration), VG-13 (shadow minimum trades), and VG-14 (rollback drawdown multiple) are documented and given a stated value, satisfying `docs/15`'s own request that these numbers be fixed *somewhere*. None is registered via `registry.parameters` or consumed by any function this milestone — there is no shadow-trading system, no live/rollback monitor, and no holdout-region *creator* (only `research.snapshots.assert_not_holdout`'s existing *read-gate*, which already consumes `holdout_start` as a caller-supplied manifest field, not this document's VG-11) for this code to attach to yet. Wiring them now would mean building unused plumbing for a system phase (`docs/05` Phase 7+) this milestone does not reach — an honest deferral, not an oversight. VG-10 (holdout minimum trades) *is* wired (§7) — the holdout **read-gate** already exists (`assert_not_holdout`) and `research.validation.check_holdout` already exists to attach a real minimum-evidence bar to.

## 7. Validation Gate Consumption (`research.gates`/`research.validation`)

`research.gates.ValidationGates` bundles VG-01 through VG-10 (every gate this milestone's code actually consumes) plus a `version` string, registered/read back via `registry.parameters`/`parameter_versions` exactly as `risk.profile.RiskProfile` already does for `docs/09`'s RSK-xx register (same mechanism, ADR-0012, no new registry). `research.validation`'s stage-check functions each gain an optional `gates: ValidationGates | None` parameter:

- `gates=None` (default): **unchanged** prior behaviour — every gated stage reports `insufficient_evidence` with its existing `"...(B-11 unset)"` reason, exactly as before this document existed.
- `gates=<a real ValidationGates>`: the stage compares its actual evidence (trade counts, walk-forward efficiency ratio, robustness artifact bounds, holdout trade count) against the supplied thresholds and reports a genuine `proceed`/`revise`/`reject` — never fabricating that the threshold itself is empirically correct, only honestly applying a documented, stated rule.

## 8. Promotion Recommendation (`research.promotion`)

A **research-progression** recommendation, deliberately distinct from `docs/15` §8.1's live promotion state machine (`registered → validated → shadow → challenger → champion`) and from this framework's own per-stage `Verdict` (`proceed | revise | reject | insufficient_evidence`, `docs/15` §7). Four outcomes only, synthesised deterministically from a family's `ValidationReport` plus its trial/contamination/holdout status:

- **`continue_research`** — every stage so far is `proceed`, more stages remain to run (walk-forward/robustness/holdout not yet attempted, or in progress).
- **`needs_more_evidence`** — a stage reports `insufficient_evidence` (trade counts below VG-01/VG-02/VG-10, too few walk-forward windows/perturbation trials) but nothing has actively failed.
- **`candidate_for_validation`** — every §7 stage this framework runs has reached `proceed` through the holdout stage, `contamination_status == "clean"`, and the family's trial count has not exceeded `trial_budget_per_family` (VG-06) without a review. This is the ceiling this document's own automation may ever recommend — `docs/15` §8.2's own invariants (written Devil's Advocate review, human-signed approval, Risk Engine compatibility check) still gate actual promotion, and none of those exist in this milestone's scope.
- **`reject`** — any stage reports `reject` (structural failure, holdout failure, contamination), or robustness bounds are breached.

**No `"live_approved"` (or equivalent) outcome exists anywhere in this document, its threshold register, or its implementation** — `docs/15` §8.2 requires a human-signed review this framework cannot and does not perform, and NG-06 (`docs/01` §5) forbids autonomous promotion regardless of what any deterministic computation concludes.

## 9. B-11 Resolution Status

**Partially resolved — real gates activated, not empirically validated.**

- **RESOLVED**: every numeric gate `docs/15` named as open (§11) now has a concrete, sourced-or-registered value (§4); the multiplicity-adjustment method is selected and specified (§5); `research.validation`'s stage functions can now produce genuine, non-placeholder verdicts when supplied these gates (§7); a deterministic, four-outcome research-progression recommendation exists with no path to a live-approval-equivalent state (§8).
- **NOT RESOLVED**: none of §4's thresholds have been checked against real trade data — B-01 remains open, so the validation battery this document activates has never yet run against anything but fixture/synthetic trades. The complexity-budget ratio (VG-05) carries no statistical derivation beyond `docs/15`'s own proposal. Shadow/rollback numbers (VG-12/13/14) are documented but unconsumed (§6) pending a shadow-trading system that does not exist. `docs/15` §11's "family boundary" definition remains open.

### Acceptance steps to fully resolve B-11 (none require guessing)

1. Resolve B-01 (real historical XAU/USD data) and B-03/B-09 (spread/fill model — cost realism, `docs/15` §5.6, already structurally enforced by `check_frictionless_gate`).
2. Run the full `docs/15` §7 battery, with this document's gates, against real data for at least one strategy family.
3. Compare this document's §4 defaults against the resulting real evidence; tighten, loosen, or retain each with a written finding — an "unchanged, insufficient evidence to move it" result is valid and honest (P-14), not a failure.
4. Only then does a validated (not merely activated) gate register replace this v1 research-default set — this document's values remain research defaults, never silently promoted to validated by mere disuse of the word "default."

## 10. Acceptance Criteria for This Document

- [x] AC-27-1: Every `docs/15` `[PROPOSED]` numeric value is reproduced exactly where one existed (VG-01/02/05/11/12), never re-derived.
- [x] AC-27-2: Every other threshold is `[RESEARCH DEFAULT — UNVALIDATED]` with a stated, checkable rationale (§4) — none presented as validated.
- [x] AC-27-3: The multiplicity-adjustment method is concrete and implementable (§5), resolving `docs/15` §5.2's open item.
- [x] AC-27-4: Walk-forward methodology names and specifies both schemes named in `docs/15`'s own vocabulary (§3).
- [x] AC-27-5: The promotion-recommendation outcome set contains no live-approval-equivalent state (§8), consistent with NG-06.
- [x] AC-27-6: B-11's resolution status is stated precisely — activated, not validated — with explicit, actionable next steps (§9).

---
*End of DOC-27.*
