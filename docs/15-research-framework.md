# /docs/15-research-framework.md

# Project Aurum — Research Framework (Research Intelligence Division)

| Field | Value |
|---|---|
| Document ID | DOC-15 |
| Status | APPROVED-DRAFT (thresholds pending B-11; every threshold below is [PROPOSED]) |
| Version | 0.1.0 |
| Normative for | How edges are discovered, tested, promoted, and retired. Defines process and standards only — **no trading strategy content appears in this document.** |
| Numbering note | DOC-05 §8 previously reserved `docs/15` for the Failed Breakout spec. This document takes 15; strategy specs 15–17 renumber to 24–26. Adopted via ADR-0001 (2026-07-10); DOC-05 §8 updated accordingly. |

Conventions: principles P-xx (DOC-02), blockers B-xx (DOC-01 §7), tests T-xx (DOC-02 §4), snapshot manifests (DOC-04 §6), fingerprints (DOC-04 §9), promotion-gates doc = `docs/27` (B-11; renumbered from displaced `docs/18` per ADR-0001).

---

## 1. Purpose

This framework exists to make edge discovery *survive contact with statistics*. Its premise: most apparent edges are noise, most backtests flatter, and the research process itself is the biggest source of overfitting. Therefore the division's primary product is not strategies — it is **trustworthy verdicts**, of which `reject` and `insufficient evidence` are the expected majority (the research analogue of P-12's No Trade).

## 2. Scope and Non-Goals

In scope: hypothesis lifecycle, pre-registration, anti-overfitting controls, statistical standards, the validation battery, experiment tracking, promotion/demotion governance, AI roles in research.

Non-goals: this document defines **no** entry rules, indicators, thresholds, or market opinions; it does not replace `docs/27` (which will fix numeric gates, B-11); it does not permit ML strategy generation (NG-03 stands — the framework governs rule-based candidates until an ADR says otherwise); it makes no claim that the process guarantees discovery of any edge (P-14).

## 3. Research Lifecycle

```mermaid
flowchart TD
    SRC[Sources:\nmistake intelligence, drift alerts,\nfailure/opportunity patterns,\nhuman ideas, AI hypothesis generator] --> H[Hypothesis document\nwritten + REGISTERED]
    H --> FEAS[Feasibility review\ndata exists? falsifiable? budgeted?]
    FEAS -->|reject| DEAD[Recorded: rejected\nnever silently discarded]
    FEAS -->|accept| DESIGN[Experiment design\npre-registered metrics, splits, trial budget]
    DESIGN --> IS[In-sample exploration]
    IS --> OOS[Out-of-sample test]
    OOS --> WF[Walk-forward]
    WF --> ROB[Robustness: parameter\nperturbation, Monte Carlo, stress]
    ROB --> REV[Research review\nDevil's Advocate critique]
    REV -->|revise| DESIGN
    REV -->|reject / insufficient evidence| DEAD
    REV -->|proceed| SPEC[Candidate strategy spec\nDOC-13 template, PROPOSED status]
    SPEC -->|owner approval| IMPL[Implementation + full\nDOC-05 P5 validation battery]
    IMPL --> HOLD[Final holdout: ONE read]
    HOLD --> SHADOW[Shadow campaign]
    SHADOW --> PROM{Promotion decision\nhuman, gated by docs/27}
    PROM -->|promote| LIVE[Live champion/challenger]
    PROM -->|reject| DEAD
    LIVE --> MON[Health monitoring, drift detection] --> SRC
```

No stage may be skipped; no arrow runs backward from OOS/holdout data into design except through a **new registered hypothesis** (§5.4).

## 4. Hypothesis Generation and Registration

### 4.1 Sources

Mistake-intelligence outputs (2×2 records, failure patterns), strategy-health drift alerts, opportunity-pattern discovery over *descriptive* market statistics, human observation, and the AI Hypothesis Generator. All sources feed the same queue; source is recorded (provenance matters when counting trials, §5.2).

### 4.2 Hypothesis document (registered schema)

Every hypothesis is a registry-recorded, immutable document (P-06) with:

| Field | Requirement |
|---|---|
| `hypothesis_id`, `family_id` | Family groups variants of one idea (§5.2 trial accounting unit) |
| Statement | Falsifiable, mechanism-stated ("X because Y"), no outcome promise |
| Predicted effect | Direction and rough magnitude of the measurable effect |
| Applicable regimes | From the DOC-10 regime set |
| Data requirements | Instruments, layers, period — must exist in `verified` data (P-11) |
| Pre-registered metrics | Exactly which metrics decide the verdict (§6) |
| Trial budget | Max experiments this family may run before mandatory review (§5.2) |
| Provenance | Source (human/AI/pattern-miner), prior related families |
| Status | registered → active → concluded(verdict) |

### 4.3 Pre-registration rule

**No experiment may touch data before its hypothesis and metrics are registered.** Retrofitting a hypothesis to an observed result ("HARKing") is a process violation; the experiment tracker refuses runs without a registered `hypothesis_id` (structural enforcement, in the spirit of P-05).

### 4.4 AI Hypothesis Generator constraints

Per P-04: the agent produces hypothesis *documents* (text + schema fields) into the review queue. It never runs experiments, computes statistics, sets thresholds, or self-approves. Its acceptance rate is tracked — an agent flooding the queue with low-quality hypotheses consumes human review budget and gets rate-limited by configuration.

## 5. Anti-Overfitting Rules (normative core)

### 5.1 Data partition discipline

| Partition | Use | Access rule |
|---|---|---|
| In-sample (IS) | Exploration, parameter search | Unlimited within trial budget |
| Out-of-sample (OOS) | First honest test | Read-only for evaluation; **never** for tuning. An OOS-informed change = new registered hypothesis in the same family (counts against budget) |
| Walk-forward windows | Temporal stability | Generated procedurally; window scheme fixed in `docs/27` |
| **Final holdout** | Last gate before shadow | See §5.4 |

Partition boundaries are set per snapshot manifest and recorded in `docs/27` [PROPOSED: holdout = most recent ~18 months, never less than 12; confirm in B-11].

### 5.2 Trial accounting and multiplicity

- Every experiment run is counted against its `family_id`. The tracker stores the family's cumulative trial count `N`.
- Verdict statistics must be adjusted for `N` (multiplicity correction). [PROPOSED: report both raw and multiplicity-adjusted results; adjustment method — e.g., deflated performance metrics / White's reality-check-style resampling — selected in `docs/27`.]
- Exceeding the trial budget freezes the family pending review; the review may extend the budget only with a written justification (audited).
- **All runs are reported** — failed variants appear in the family's final report. Survivorship inside the research process is itself an overfitting mechanism (P-14: honest reporting applies to research, not just live results).

### 5.3 Complexity budget

[PROPOSED, ratios finalized in `docs/27`] A candidate's free parameters must be small relative to its IS trade count (e.g., ≥ 30 trades per free parameter); rule count and feature count are recorded and reviewed; when two variants tie within confidence bounds, the simpler one proceeds. Parameter acceptance requires **plateaus, not peaks**: performance must degrade gracefully across each parameter's allowed range; a cliff at a tuned value is a rejection signal.

### 5.4 Final holdout protocol

- The holdout region is structurally unreadable by research runs (manifest-level exclusion) except through a single **holdout unlock**: one evaluation, of one frozen candidate (spec + config versions locked), logged in the registry. **Milestone 15 Part G / ADR-0016** implements this logging concretely: `research.holdout_unlock.record_holdout_unlock` writes a deterministic, human-authorised, append-only record (reviewer identity, timestamp, hypothesis/family, dataset manifest, reason, bounded scope) to `research.holdout_unlocks`, and `research.validation.check_holdout` refuses to report anything but `insufficient_evidence` for a family's holdout stage until a matching record exists — a new `dataset_manifest_id` is never accepted as a substitute for a family's one already-consumed unlock.
- The unlock consumes the holdout for that family. A failed holdout ⇒ the family cannot re-test against the same holdout; it must wait for new live history to accumulate a fresh holdout period.
- Holdout contamination (any earlier read, however indirect) quarantines the family: all its results are marked contaminated and a new family with fresh partitions is required. Detection: the tracker logs every manifest region every run reads (T-LINEAGE).

### 5.5 Determinism

Every experiment: seeded randomness only, fingerprinted per DOC-04 §9, replayable byte-identically (T-REPLAY). A non-reproducible result is treated as *no result*.

### 5.6 Cost realism

No verdict may be computed without transaction costs from the fill model (DOC-11/B-09) including spread (B-03). Frictionless results may be shown only as diagnostics, clearly labelled, never in verdict metrics.

## 6. Statistical Requirements

All statistics are computed by deterministic code (P-04); AI agents may *discuss* them, never produce them.

| Requirement | Standard |
|---|---|
| Minimum evidence | Minimum trade counts per verdict tier [PROPOSED: ≥ 100 IS / ≥ 40 OOS; final in `docs/27`]. Below minimum ⇒ `insufficient evidence`, not a weaker pass |
| Uncertainty | Every headline metric (expectancy, drawdown, hit rate) reported with resampled confidence intervals (seeded bootstrap / Monte Carlo over trade sequences) — point estimates alone are non-conforming |
| Multiplicity | §5.2 adjustment applied and disclosed alongside family trial count `N` |
| Regime conditioning | Metrics broken down per regime and per year; an edge concentrated in one regime must be claimed *as such* by the hypothesis, or the concentration is a red flag |
| Temporal stability | Walk-forward efficiency (OOS-window vs IS-window performance ratio) reported; monotone degradation across time is a rejection signal |
| Drawdown realism | Monte Carlo distribution of drawdowns, not just the historical path |
| No target metrics | The framework defines *how* to measure, `docs/27` defines pass/fail lines. Nothing here or there may be phrased as an expected-return promise (P-14) |

## 7. Validation Battery (stage standards)

Stages run in order; each stage's runs are experiments under §5. Exit verdicts per stage: `proceed | revise | reject | insufficient evidence`.

| Stage | Question | Minimum content |
|---|---|---|
| Feasibility | Is it testable at all? | Data exists (`verified`, depth per B-02); falsifiable; budgeted |
| IS exploration | Does the effect exist anywhere? | Effect present with costs (§5.6); complexity within budget (§5.3) |
| OOS | Does it survive unseen data? | Pre-registered metrics on untouched partition |
| Walk-forward | Is it temporally stable? | Window scheme per `docs/27`; efficiency ratio reported |
| Robustness | Is it a plateau? | Parameter perturbation across full allowed ranges; seeded Monte Carlo; stress scenarios (gaps, spread shocks, regime-transition windows) |
| Research review | Would a hostile reviewer sign it? | Devil's Advocate critique (structured objections, §9.3) answered in writing |
| Spec + implementation | Is it deterministic? | DOC-13-template spec; DOC-05 P5 acceptance criteria; T-LOOKAHEAD/T-REPLAY green |
| Holdout | One honest final read | §5.4 protocol |
| Shadow | Does it survive the present? | Full pipeline, no publication, duration per `docs/27` [PROPOSED ≥ 4 weeks and ≥ minimum shadow trade count] |

## 8. Promotion, Demotion, Rollback

### 8.1 States

`registered → validated → shadow → challenger → champion` (live), with `rejected`, `insufficient_evidence`, `retired`, `rolled_back` as terminal/exit states. State transitions are registry events (P-06, P-13).

### 8.2 Promotion criteria

Numeric gates live in `docs/27` (B-11). This framework fixes the *invariants*: promotion requires every §7 stage verdict = `proceed`; a written review answering the Devil's Advocate critique; disclosure of family trial count and multiplicity-adjusted results; a human approval recorded with identity (NG-06 — no autonomous promotion, ever); Risk Engine compatibility check (the candidate's declared risk profile validates against PD-12 rules).

### 8.3 Champion/Challenger

At most one champion per strategy slot publishes live; challengers run in shadow with segregated records (DOC-05 P8). A challenger may replace a champion only through the same human-gated promotion decision, compared on shadow-period evidence — never on backtest superiority alone.

### 8.4 Demotion and rollback

Automatic rollback triggers (deterministic, monitored by strategy health): breach of validation-time drawdown bounds, drift beyond declared regimes, replay mismatch (P-01), data-quality dependency failure. Rollback disables publication immediately and notifies the operator; *re*-promotion requires a new review, not a timer. Demotion is never treated as a failure of the framework — it is the framework working.

## 9. Experiment Tracking and Governance

### 9.1 Tracking (research schema + MLflow artifacts)

Mandatory record per run: `hypothesis_id`/`family_id`, snapshot manifest ID, partition used, application commit hash, config version, seed, fill-model version, metrics + intervals, verdict, trial counter after this run, manifest regions read (for §5.4 enforcement). Runs lacking any field are invalid (tracker refuses). Reports are generated from records — never hand-assembled (T-LINEAGE for research).

### 9.2 Roles

| Role | Authority |
|---|---|
| Research lead (human) | Approves hypotheses to active, extends trial budgets, signs promotions |
| Deterministic tooling | Computes all statistics, enforces partitions/budgets/holdout locks |
| AI Hypothesis Generator | Proposes documents (§4.4) |
| AI Devil's Advocate | Produces structured objections from fixed categories (overfitting-suspicion, regime-concentration, sample-size, complexity, data-quality, cost-sensitivity) attached to reviews |
| AI Mistake Investigator | Classifies closed-trade patterns (fixed taxonomy) as *inputs* to §4.1 |

No AI role has any authority in §8 decisions (P-04); their outputs are advisory records (DOC-03 §7.3).

### 9.3 Review discipline

Every research review is recorded: critique, responses, decision, dissent if any. The person proposing a candidate is by definition enthusiastic; the process compensates structurally — the Devil's Advocate critique is mandatory, and the promotion signer must address each objection category explicitly in writing.

## 10. Failure Conditions

| Condition | Response |
|---|---|
| Holdout contamination | Family quarantined (§5.4); incident recorded |
| Trial budget exceeded without review | Family frozen by tracker; runs rejected |
| Non-reproducible experiment | Result void; Sev per P-01; tooling bug investigation |
| Metrics computed outside deterministic tooling | Run invalid; process violation recorded |
| Verdict published without cost model | Run invalid (§5.6) |
| Live health rollback trigger | §8.4 immediate demotion |

## 11. Unresolved Decisions

- All numeric gates → `docs/27` (B-11): minimum trade counts, OOS degradation tolerance, walk-forward scheme and efficiency floor, robustness bounds, shadow duration/trade minimum, holdout length.
- Multiplicity adjustment method selection (§5.2) and complexity-budget ratios (§5.3).
- Trial-budget defaults per family and review cadence.
- Definition boundaries of a hypothesis *family* (when is a variant a new family?) — proposal: same mechanism statement = same family; confirm.
- Whether opportunity-pattern mining over descriptive statistics is enabled in v1 or deferred (it multiplies trial counts fastest).
- Fill-model (B-09) and spread data (B-03) prerequisites — the battery cannot produce verdicts before these exist.
- DOC-05 renumbering amendment (see header note).

## 12. Acceptance Criteria for This Document

- [ ] AC-15-1: Experiment tracker structurally refuses runs without registered hypothesis, manifest ID, seed, and cost model (verified by T-INT on the tracker).
- [ ] AC-15-2: Holdout regions are unreadable by research runs except via logged unlock (T-LINEAGE + T-FAIL case).
- [ ] AC-15-3: Every §7 stage has a report template generated from tracker records only.
- [ ] AC-15-4: Promotion API requires human identity + all-stage `proceed` verdicts (T-VETO-style adversarial test: promotion without them must be impossible).
- [ ] AC-15-5: AI research roles write only DOC-03 §7.3 record types (T-SCHEMA).
- [ ] AC-15-6: A dry-run of the full lifecycle on a deliberately null hypothesis (known no-effect fixture) ends in `reject`/`insufficient evidence` — the framework must be demonstrated capable of saying no before it is trusted to say yes.
- [ ] AC-15-7: `docs/27` exists and fixes every [PROPOSED] threshold before any promotion decision.

## 13. Traceability

| Section | Tests | Principles / blockers |
|---|---|---|
| §4 registration | T-INT (tracker refusal) | P-06, P-13 |
| §5 partitions/holdout | T-LINEAGE, T-FAIL | P-02 (temporal honesty), B-11 |
| §5.5 determinism | T-REPLAY | P-01, P-07 |
| §6 statistics | T-UNIT/T-PROP on metric code | P-04, P-14 |
| §8 promotion | adversarial T-VETO-style suite | P-05 spirit, NG-06 |
| §9 tracking | T-LINEAGE, T-SCHEMA | P-13, P-04 |

---
*End of DOC-15.*
