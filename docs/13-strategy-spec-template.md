# /docs/13-strategy-spec-template.md

# Project Aurum — Strategy Specification Template

| Field | Value |
|---|---|
| Document ID | DOC-13 |
| Status | APPROVED-DRAFT — the mandatory standard every strategy specification is written against |
| Version | 0.1.0 |
| Resolves | No blocker. B-07 (strategy approval) is *governed* by this document's §5 conformance gate but is not resolved by it — a template cannot approve a strategy |
| Written | Milestone 71 |
| Scope discipline | This document is a **standard for writing specifications**. It contains no strategy, no rule, no threshold, no indicator, and no market claim. Any concrete number appearing below is an illustration of *formatting*, never a value any strategy should adopt. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), RSK-xx (DOC-09), FP-xx (parameter register).

---

## 1. Purpose

Three strategy specifications already exist (`docs/14` Trend Pullback, `docs/24` Failed Breakout, `docs/25` Opening Drive). All three are **PROPOSED — UNAPPROVED**, and all three independently converged on the *same nineteen-section structure*. That convergence is the real finding behind this milestone: a template already existed in practice, enforced by nothing.

This document makes it explicit, and closes the gaps that being implicit allowed:

- **It was possible to write a conforming spec without stating a causal mechanism.** `research.hypotheses.register_hypothesis` *hard-rejects* an empty `mechanism_reasoning` — "DOC-15 §4.2 requires a stated causal mechanism, not just an observed correlation" — but the document format had no equivalent requirement. Code was stricter than prose. §4.2 fixes that.
- **No spec stated who is on the other side of its trades** (§4.3).
- **No spec stated its cost assumptions** (§4.10), despite `docs/11` §5 making cost a required, defaultless input.
- **Risk appeared only implicitly**, as a by-product of §9's stop and target geometry, with no section stating what the strategy actually requires of the Risk Engine (§4.11).
- **No spec stated how it would be monitored after promotion** (§4.13).

## 2. What This Template Is Not

- **Not a strategy.** It prescribes what a specification must *contain*, never what any strategy should *do*.
- **Not a source of thresholds, parameters, or indicators.** Every value in a conforming spec originates in that spec's own parameter register (§4.8) and carries its own `[PROPOSED]` / `[RESEARCH DEFAULT — UNVALIDATED]` labelling.
- **Not an approval mechanism.** §5's checklist is a *conformance* gate — it establishes that a spec is complete and reviewable. Approval is a human sign-off against B-07, and a fully conforming spec may still be rejected.
- **Not a replacement for the documents it references.** Risk authority remains `docs/09`'s; fill semantics remain `docs/11`'s; validation gates remain `docs/15`/`docs/27`'s. A spec *declares what it requires* from those documents and never restates or overrides them.

## 3. Conformance Levels

| Level | Meaning |
|---|---|
| **MUST** | Absence is a conformance failure. The spec cannot proceed to review |
| **MUST (or explicit N/A with reason)** | The section is mandatory but may legitimately not apply. Silent omission is a failure; a stated "not applicable, because …" is conforming |
| **SHOULD** | Expected; a spec omitting it must say why in its own §15 (Open Decisions) |

"Explicit N/A" exists because Aurum's disclosure discipline treats *undisclosed absence* as the failure mode, not absence itself. A spec that says "no counterparty is identifiable, and here is why that weakens the hypothesis" is conforming and honest. One that quietly omits the section is neither.

## 4. Mandatory Sections

The canonical structure. Sections **1–18 keep the exact numbers all three existing specs already use**; the three new sections needing a top-level home are appended as §§19–21, and Traceability moves 19 → 22 so it stays last. That is one renumbered section across the whole corpus (§6). Mechanism and counterparty are added as sub-sections of §1, so nothing below §1 shifts.

| § | Section | Status |
|---|---|---|
| 1 | Purpose and Hypothesis | existing |
| 1.1 | Mechanism Reasoning | **new** |
| 1.2 | Counterparty Reasoning | **new** |
| 2–18 | Dependencies … Failure Conditions | existing, unchanged numbering |
| 19 | Cost Assumptions | **new** |
| 20 | Risk Constraints | **new** |
| 21 | Monitoring Requirements | **new** |
| 22 | Traceability | existing, moved from §19 |

**Coverage of the twelve mandated elements**, so this can be checked rather than trusted:

| Required element | Section | Rule | Status before DOC-13 |
|---|---|---|---|
| hypothesis | §1 | §4.1 | present |
| mechanism reasoning | §1.1 | §4.2 | prose only, not required |
| counterparty reasoning | §1.2 | §4.3 | **absent** |
| market regime assumptions | §3 | §4.5 | present |
| data requirements | §4 | §4.6 | present |
| entry conditions | §7 | §4.7 | present |
| exit conditions | §8, §9 | §4.7 | present |
| risk constraints | §20 | §4.11 | implicit in §9 |
| validation requirements | §13 | §4.12 | present, incomplete |
| cost assumptions | §19 | §4.10 | **absent** |
| failure conditions | §18 | §4.16 | present |
| monitoring requirements | §21 | §4.13 | **absent** |

### 4.1 §1 — Purpose and Hypothesis · MUST

A falsifiable hypothesis, stated as something to be tested rather than assumed. Must be phrased so a validation campaign could return "rejected."

**Must not contain**: a performance claim, an expected return, a win rate, or any statement that presumes the hypothesis holds.

### 4.2 §1.1 — Mechanism Reasoning · MUST

**Why this edge would exist**, as a causal claim about market participants or structure — not a description of the pattern. "Price tends to do X after Y" is a restatement of the pattern, not a mechanism. "Participant class Z is structurally obliged to act at time T, and that obligation produces Y" is a mechanism.

This mirrors the constraint `research.hypotheses.register_hypothesis` already enforces at the write path, so a spec and its registered hypothesis cannot diverge: the registry rejects an empty `mechanism_reasoning`, and now so does spec review.

**Must not contain**: a mechanism inferred *from* the backtest. If the mechanism was discovered by looking at what worked, say so explicitly here — that is a materially weaker claim and reviewers must be able to see it.

### 4.3 §1.2 — Counterparty Reasoning · MUST (or explicit N/A with reason)

**Who is on the other side, and why do they trade anyway?** A profitable strategy implies a systematically less-profitable counterparty. Name them, and name the structural reason they accept the other side: a mandate obligation, a hedging requirement, a liquidity need, a rebalancing rule, an information disadvantage.

If no counterparty is identifiable, say so plainly and treat it as a **weakness of the hypothesis to be examined during validation**, not a formality to be waved through. A spec whose §1.1 mechanism has no corresponding participant in §1.2 is describing a pattern, not an edge.

*Provenance note*: this section is new in DOC-13. It is not imported from a vendor framework — it arose from external research evaluated under the AURUM RESEARCH protocol, where "name the structural loser" reached two independent sources. It is placed in the spec (a human-authored design document) rather than as a database field, because the answer is a design argument, not an enumerable value.

### 4.4 §2 — Dependencies and Interactions · MUST

Every Aurum module, document, and blocker the spec relies on. Must state what happens when each dependency is unavailable, deferring to §18 (Failure Conditions) for the mechanics.

### 4.5 §3 — Market Regime Assumptions · MUST

Which `docs/10` Tier-A regimes the strategy claims compatibility with, which it is prohibited in, and **why** for each. Must use the `docs/10` §5 taxonomy verbatim — a spec may not invent a regime name.

**Must state explicitly** whether the strategy's viability depends on regime classification being *validated*. Per `docs/10` §9, every `RP-xx` threshold is a research default; per `docs/10` §12, no threshold has yet been exercised against real data. A spec may reference regime *concepts* qualitatively, but may not claim its regime gating is empirically supported.

### 4.6 §4 — Required Data and Features · MUST

The strategy manifest: instruments, timeframes, features (by registered `feature_id` and version), market context, and news context. Every feature must already exist in `intelligence`'s registry or be declared as a dependency on new feature work.

**Must state** the minimum history required before the strategy can produce its first valid evaluation — including any feature's own warm-up. `docs/10` §12.3 records what happens when this is not checked: `ema_close_1h`'s 600-candle burn-in silently made every classification `uncertain` across an entire campaign.

### 4.7 §§5–9 — Deterministic Definitions, Setup State Machine, Entry Conditions, Invalidation and Expiry, Entry/Stop/Target · MUST

The executable core. Every term used in a condition must be defined in §5 before use. Conditions must be evaluable by two independent readers arriving at identical logic (§5's conformance test).

**Must not contain** any tolerance, discretion, or "approximately." Ambiguity is resolved per `docs/11` §1's convention — always in the direction worse for the simulated trader — and a spec may not introduce a case where a reader must choose.

### 4.8 §§10–11 — SetupCandidate Payload and Parameters · MUST

The exact `SetupCandidate` fields produced, and every parameter with its identifier, default, allowed range, and unit.

**Every default MUST carry an epistemic label** — `[PROPOSED]` or `[RESEARCH DEFAULT — UNVALIDATED]` — with a stated basis. A value with no basis is a conformance failure. A basis of "chosen because it backtested well" must be labelled as such and is grounds for review rejection, not a valid basis.

### 4.9 §12 — What This Strategy Does NOT Do · MUST

An explicit boundary restatement. Prevents scope drift between spec and implementation.

### 4.10 §19 — Cost Assumptions · MUST *(new in DOC-13)*

What the strategy assumes about execution cost, and **how sensitive its hypothesis is to being wrong**.

Must state: the cost components consumed (`docs/11` §5's three: spread, slippage, commission); whether the edge is claimed to survive realistic costs; and at what cost level the hypothesis would fail.

**Must not invent magnitudes.** `docs/11` §5 deliberately gives the three components no built-in default, because "any concrete number here would be an unverified market claim," and B-03 (bid/ask availability) remains open — confirmed after Milestone 65 against the real corpus, which carries no bid/ask at any layer (`docs/11` §11). A conforming spec states its cost *sensitivity* and defers magnitudes to `docs/11` §5 once M70a closes.

A spec claiming an edge of a few basis points, in a system whose spread magnitude is unknown, **must say that its hypothesis is untestable until B-03 resolves.** That is a conforming answer.

**Frictionless runs are not a way around this.** `docs/11` §5 permits an all-zero `CostModel`, but tags the run `frictionless_diagnostic_only=True`, and `research.validation` refuses to advance such a run past the `feasibility` stage toward any verdict. A spec may cite frictionless results as a diagnostic and must not cite them as evidence for promotion.

### 4.11 §20 — Risk Constraints · MUST *(new in DOC-13)*

What the strategy *requires* of the Risk Engine — not what it does about risk. Risk authority is `docs/09`'s alone, and a spec may not size a position, override a veto, or define a loss limit.

Must state: reward:risk geometry the strategy produces (RSK-07 is the gate), stop-distance characteristics relative to RSK-08/09, and any `docs/09` veto the strategy expects to encounter routinely. A strategy that would routinely trip a veto is misdesigned, and this section is where that becomes visible before implementation.

### 4.12 §13 — Validation Requirements · MUST

The pre-promotion battery, per `docs/15` and `docs/27`. Must specify in-sample/OOS split, walk-forward, parameter perturbation across §11's ranges, seeded Monte Carlo, stress scenarios, and regime-conditional breakdown.

**Must additionally state** two requirements later milestones showed are easy to omit:

- **Multiplicity.** The trial budget consumed (`docs/27` §5's Bonferroni adjustment; `trial_budget_per_family`). `research.experiments.next_trial_number` counts every experiment for the family and cannot be supplied by a caller — a spec must anticipate that its own iteration inflates `N`.
- **Regime coverage.** Which `docs/10` §5 regimes the evidence window actually contained. Per `docs/10` §12.4.1, absence of a regime from the evidence window is not evidence about that regime, and a spec must record "insufficient evidence" for any claim covering a regime its data never produced. Clearing a feature warm-up is a floor, not a sufficient condition.

**Must not contain** a predicted performance figure. Verdicts are `promote-to-shadow`, `revise`, or `insufficient evidence` — never a number the spec hopes to hit.

### 4.13 §21 — Monitoring Requirements · MUST *(new in DOC-13)*

How the strategy is monitored **after** promotion, and what would cause it to be pulled.

Must state: which `docs/19` §3 catalogue metrics apply; the strategy-specific degradation signal (what "this has stopped working" looks like, stated in advance and not after a drawdown); and the lifecycle transition that signal should trigger.

**Must be written before promotion, not after a loss.** This is the same preregistration discipline `create_experiment` enforces by refusing an unregistered or still-`draft` hypothesis: a degradation threshold chosen after seeing the drawdown is not a threshold, it is a rationalisation.

**Reuse the existing surface** rather than proposing new monitoring infrastructure:

- `docs/19` §3's metrics catalogue — provider uptime/latency, missing and late candles, per-stage failures, shadow approvals and vetoes, `shadow.health.compute_system_health`.
- `research.edge_lifecycle`'s real seven-state `EdgeStatus` machine (`candidate` → `validated` → `active` → `monitoring` → `weakening` → `under_review` → `retired`). A degradation signal should name the transition it triggers — normally `EdgeWeakeningDetected`, moving the edge `monitoring` → `weakening` — and a spec must say what evidence would instead justify `retire_edge()`.

A spec requiring monitoring that does not exist must declare it as a dependency in §2 rather than assuming it.

### 4.14 §§14–16 — Non-Goals, Open Decisions, Approval Checklist · MUST

Open decisions must be *listed*, not resolved by omission. The approval checklist gates B-07 for that strategy.

### 4.15 §17 — Acceptance Criteria (implementation) · MUST

What must be true of the code once written, testable and specific.

### 4.16 §18 — Failure Conditions · MUST

Every way the strategy declines to act, mapped to a real reason code. Must be exhaustive over its declared dependencies (§2): every dependency that can be unavailable needs a stated behaviour, and that behaviour must fail closed (P-08).

### 4.17 §22 — Traceability · MUST

Mapping from every section to the governing document, principle, or blocker. Stays last, which is why it moves from §19 when §§19–21 are inserted — the only renumbering this template imposes.

## 5. Conformance Checklist

A spec is **conforming** — reviewable, not approved — when all hold:

- [ ] C-1: Falsifiable hypothesis, no performance claim (§4.1)
- [ ] C-2: Causal mechanism stated, distinct from pattern restatement; backtest-derived mechanisms disclosed as such (§4.2)
- [ ] C-3: Counterparty named with a structural reason, or explicit N/A with reason (§4.3)
- [ ] C-4: Regime compatibility uses `docs/10` §5 vocabulary; no claim that regime gating is validated (§4.5)
- [ ] C-5: Data requirements include minimum history and every feature warm-up (§4.6)
- [ ] C-6: Entry/exit/invalidation contain no discretion or tolerance (§4.7)
- [ ] C-7: Every parameter carries an epistemic label and a stated basis; none is "it backtested well" (§4.8)
- [ ] C-8: Cost assumptions stated with sensitivity; **no invented magnitudes** (§4.10)
- [ ] C-9: Risk section declares requirements only; sizes nothing, overrides nothing (§4.11)
- [ ] C-10: Validation includes multiplicity accounting and regime coverage (§4.12)
- [ ] C-11: Monitoring and degradation signals stated **before** promotion (§4.13)
- [ ] C-12: Failure conditions exhaustive over §2's dependencies, all fail closed (§4.16)
- [ ] C-13: Two independent readers implementing the spec arrive at identical logic

C-13 is the spec's own reason for existing; the rest are its preconditions.

## 6. Retrofitting Existing Specs

`docs/14`, `docs/24`, and `docs/25` already carry the identical nineteen-section structure — verified header-by-header, all three match exactly. Retrofit is therefore **additive**, and M72 should not rewrite what conforms:

| Existing spec has | Action |
|---|---|
| §§1–18 as written | Keep verbatim. No renumbering |
| Mechanism inside §1 prose | Promote to an explicit §1.1 (§4.2) |
| No counterparty section | Add §1.2 — including an explicit N/A if that is the honest answer (§4.3) |
| §13 Validation Requirements | Extend with multiplicity and regime coverage (§4.12) |
| No cost assumptions | Add §19 (§4.10) |
| Risk implicit in §9 | Add §20 stating requirements on `docs/09` (§4.11) |
| No monitoring | Add §21 (§4.13) |
| §19 Traceability | Renumber to §22 and extend to cover the new sections |

Retrofit does **not** authorise changing any rule, threshold, or parameter. A retrofitted spec must produce identical logic to its pre-retrofit self, or the change is a spec revision requiring its own review.

## 7. Acceptance Criteria for This Document

- [x] AC-13-1: Generic enough to retrofit any of the three existing draft specs, not written around Trend Pullback (§6 maps all three uniformly).
- [x] AC-13-2: Contains no strategy, rule, threshold, indicator, or market claim (§2).
- [x] AC-13-3: Every element required by M71 is a MUST or an explicit-N/A MUST, with the five previously absent or merely implicit in existing specs identified as new (§1, §4).
- [x] AC-13-4: Defers risk authority to `docs/09`, fill semantics to `docs/11`, and validation gates to `docs/15`/`docs/27` without restating or overriding them (§2, §4.11).
- [x] AC-13-5: Forbids invented cost magnitudes while B-03 is open, and states that "untestable until B-03 resolves" is a conforming answer (§4.10).
- [x] AC-13-6: Conformance is distinguished from approval; a fully conforming spec may still be rejected (§2, §5).

---
*End of DOC-13.*
