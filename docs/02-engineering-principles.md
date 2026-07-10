# /docs/02-engineering-principles.md

# Project Aurum — Engineering Principles

| Field | Value |
|---|---|
| Document ID | DOC-02 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Binding on | Every module, PR, and design decision. A PR that violates a principle is rejected regardless of usefulness. |

This document defines *rules and their enforcement*. Structural mechanics live in DOC-03; data mechanics in DOC-04. Blocker IDs (B-xx), goals (G-xx) and non-goals (NG-xx) are defined in DOC-01.

---

## 1. Principle Catalogue

Each principle states: the rule, the **enforcement mechanism** (what makes violation structurally hard, not just forbidden), the **verification** (test types from §4), and the **failure condition** (what happens at runtime when the principle's precondition breaks).

### P-01 Determinism of the numeric core

Rule: given identical inputs and identical versions, every deterministic-plane computation produces identical outputs. All randomness is seeded and the seed recorded.
Enforcement: no wall-clock, network, or global-state access inside strategy, indicator, regime, or risk code — time and data arrive only via injected event context and MarketView (DOC-03 §6); random sources must be injected `SeededRng` instances.
Verification: T-UNIT, T-PROP, T-REPLAY.
Failure condition: a replay mismatch is a Sev-1 defect; the affected strategy is auto-disabled pending investigation.

### P-02 No look-ahead

Rule: no computation feeding a decision may access data with `available_time > evaluation_time`. Closed candles only; partial candles are a distinct type unusable in closed-candle logic.
Enforcement: framework-controlled MarketView is the *only* data access path for strategy/indicator code (import rules, §P-09, forbid direct store access); MarketView is constructed by the pipeline with a hard upper time bound.
Verification: T-LOOKAHEAD (CI re-runs sampled decisions with future data physically deleted and asserts identical output), T-UNIT boundary cases at candle-close instants.
Failure condition: any T-LOOKAHEAD diff fails the build; a live-detected violation halts the pipeline (fail-closed, DOC-01 §6).

### P-03 Backtest/live parity

Rule: backtest, shadow, and live run the same strategy, regime, and risk code, differing only in event source (simulated vs real clock) and execution model.
Enforcement: dual-clock event bus (DOC-03 §5); strategy code cannot detect mode except via a logged, read-only flag; separate "live rewrites" of strategy logic are prohibited by module structure — there is exactly one implementation per strategy version.
Verification: T-PARITY (replay a recorded live window through the backtester; decisions must match), T-REPLAY.
Failure condition: parity divergence disables live publication for the affected strategy until root-caused.

### P-04 Numeric authority is deterministic code only

Rule — **LLMs must never directly determine**: signal eligibility, entry, stop, target, position size, exposure, risk approval, strategy activation, or execution.
Rule — **LLMs may**: explain deterministic outputs; create structured objections from predefined categories; summarise news; classify mistakes using fixed schemas; propose research hypotheses (as documents entering the human-gated pipeline); communicate with users.
Enforcement: the AI Agent Plane writes through schemas that accept only free text plus enumerated classification fields — no numeric field in any AI-writable schema flows into the decision path (DOC-03 §7). `ai_gateway` cannot be imported by `risk`, `strategies`, `pipeline` decision steps, or `signals` (§P-09). There is no API through which an agent can activate a strategy or approve risk.
Verification: T-SCHEMA (contract tests reject numeric/decision fields in AI-writable schemas), T-IMPORT, T-VETO.
Failure condition: schema violation at runtime is rejected at the gateway boundary and logged as a security event.

### P-05 Structural Risk Engine veto

Rule: every candidate signal passes the deterministic Risk Engine last; a veto is final. No override path exists for AI agents, the UI, or chat-level instructions. Rule changes happen only through versioned risk-profile configuration deployed through change control.
Enforcement: Signal Publisher's write path requires a risk-approval record whose hash covers the candidate's exact parameters; the audit schema enforces the foreign key. Absence of the record makes publication impossible, not just forbidden.
Verification: T-VETO — an adversarial suite that attempts every prohibited path (oversize, stop-widening, martingale sequences, blackout-window entries, publication without approval record). The suite is a release gate.
Failure condition: any attempted publication without a valid approval record is blocked, alarmed, and recorded as a Sev-1 incident.

### P-06 Immutability of versions and records

Rule: strategy versions, configuration versions, and risk-profile versions are immutable once referenced by any recorded decision. Decision, signal, and audit records are append-only. Corrections create new versions/records referencing what they supersede — history is never rewritten (data-layer detail: DOC-04 §8).
Enforcement: registry tables are insert-only; DB roles for decision/audit schemas have no UPDATE/DELETE grants; "modify" operations in the API create successor versions.
Verification: T-SCHEMA (grant audits), T-LINEAGE.
Failure condition: an attempted mutation raises a DB-level permission error and an alert.

### P-07 Replayability

Rule: every decision (signal, veto, or No Trade) records a reproducibility fingerprint (field list in DOC-04 §9) sufficient to re-execute the decision offline and obtain an identical result.
Enforcement: the pipeline cannot mark a run complete without persisting the fingerprint; replay is a maintained first-class operation, exercised on schedule, not an aspiration.
Verification: T-REPLAY (weekly scheduled replays of sampled live decisions; CI replays on fixtures).
Failure condition: replay mismatch → P-01 failure handling.

### P-08 Fail-closed

Rule: uncertainty about data quality, feed liveness, spread, risk-state integrity, or audit writability halts signal production. A missed signal is acceptable; a wrong signal is not.
Enforcement: pipeline entry gate checks deterministic health predicates before any strategy evaluation; halt states clear only on deterministic conditions.
Verification: T-FAIL (injected gaps, stale feeds, spike data, dead Redis, unwritable audit log must each produce a halt + alert, never a signal).
Failure condition: this principle *is* the failure condition handler; its own failure (halt not triggered) is Sev-1.

### P-09 Explicit module boundaries and import rules

Rule: modules interact only through declared interfaces; the import-rule matrix in DOC-03 §4 is normative. Key prohibitions: `strategies`/`risk` never import `ai_gateway` or storage clients; `ai_gateway` never imports decision internals.
Enforcement: import-linter configuration in CI mirrors the matrix; violating PRs cannot merge.
Verification: T-IMPORT.
Failure condition: CI failure; no runtime aspect.

### P-10 Per-module database ownership

Rule: each module owns exactly one schema; no module reads or writes another module's tables. Cross-module data access goes through the owning module's interface.
Enforcement: per-schema DB roles; connection factories hand each module credentials scoped to its own schema (plus explicit read grants where an interface is backed by a view).
Verification: T-SCHEMA (automated grant/ownership audit against the declared ownership table in DOC-03 §3).
Failure condition: permission error + alert.

### P-11 No fabricated market data

Rule: no generated, interpolated, or synthetic market data is ever presented as real. Synthetic fixtures are permitted only in tests and stress scenarios, and are tagged `synthetic` at the storage layer so they can never enter `verified` datasets (DOC-04 §7).
Enforcement: dataset lineage records source vendor for every point; the integrity service refuses `verified` status to any record without vendor lineage.
Verification: T-LINEAGE.
Failure condition: unverifiable data → `suspect` → pipeline halt (P-08).

### P-12 No Trade is a valid output; decisions ≠ outcomes

Rule: *No Trade* is recorded with reason codes and is expected to be the most frequent output. Losing trades are not automatically mistakes; every closed trade receives an independent decision-quality and outcome-quality classification (2×2). Deterministic checks (rule conformance, data quality at decision time) establish decision quality; AI narrative is attached as clearly-labelled interpretation.
Enforcement: outcome tracker schema requires both axes; UI renders them separately.
Verification: T-INT (pipeline runs on fixtures must persist No Trade records; classification records must be complete for closed trades).
Failure condition: unclassifiable trades queue for operator review; they never silently default to "mistake" or "fine".

### P-13 Auditability end-to-end

Rule: every pipeline run carries a correlation ID from data event to publication/halt; every manual action records operator identity; every AI contribution records model ID and prompt version.
Enforcement: correlation ID is a required field on every **pipeline-run-scoped** event and record — the run's own journey from its triggering data event through its terminal outcome (published, vetoed, or no-trade). Source/context events that causally precede a run's opening, and system-wide operational events not tied to one run, are identified per DOC-03 §5.4 instead (e.g. `candle_id`, `window_id`, `halt_id`, `signal_id`) — never a pipeline correlation ID (ADR-0006). The audit module refuses pipeline-run-scoped records lacking their correlation ID.
Verification: T-INT (audit completeness assertions on full-pipeline fixture runs), T-LINEAGE.
Failure condition: unwritable audit log halts the pipeline (P-08).

### P-14 Honest reporting

Rule: no component — code, UI, docs, AI prompts — may claim, project, or imply guaranteed or expected profit. Performance is reported as distributions with trade counts and drawdowns. AI user-communication prompts include this constraint verbatim.
Enforcement: UI copy review checklist; prompt templates versioned and reviewed.
Verification: human review rubric (not CI-assertable); prompt-template tests assert the constraint text is present.
Failure condition: violating copy is a release blocker.

## 2. Explicit Non-Goals of These Principles

- They do not define strategy content (blocked by B-07) or risk thresholds beyond provisional defaults (PD-12, blocked by B-05).
- They do not prescribe code style beyond what CI enforces (lint/type configuration lives in the repo, not here).
- They do not attempt to make AI *outputs* deterministic — only to make AI outputs incapable of affecting numbers.
- P-01…P-14 are not aspirational values; each exists only with an enforcement mechanism. A proposed principle without one is rejected.

## 3. Amendment Process

Principles change only by ADR with explicit migration notes for affected tests. An amendment weakening P-02, P-04, P-05, or P-06 additionally requires a written risk assessment.

## 4. Test Taxonomy (normative for all documents)

| ID | Test type | Purpose | Primary principles |
|---|---|---|---|
| T-UNIT | Unit tests | Pure-function correctness; no network/DB/clock | P-01, P-02 |
| T-PROP | Property-based tests | Candle building, session/DST boundaries, sizing arithmetic, invariants under generated inputs | P-01 |
| T-INT | Integration tests | Full pipeline on dockerized stack + fixtures; audit completeness; No Trade persistence | P-12, P-13 |
| T-REPLAY | Deterministic replay tests | Same inputs+versions ⇒ identical decisions; scheduled live-sample replays | P-01, P-07 |
| T-LOOKAHEAD | Look-ahead bias tests | Future data physically removed; outputs must not change | P-02 |
| T-LINEAGE | Data-lineage tests | Every derived record traces to raw vendor records; synthetic data cannot reach `verified` | P-06, P-11 |
| T-VETO | Risk-veto tests | Adversarial attempts to bypass, oversize, or override the Risk Engine all fail | P-05, P-04 |
| T-PARITY | Backtest/live parity tests | Recorded live windows replayed through backtester produce matching decisions | P-03 |
| T-SCHEMA | Schema-ownership & contract tests | DB grants match ownership table; AI-writable schemas contain no decision-path numerics | P-04, P-06, P-10 |
| T-IMPORT | Import boundary tests | import-linter matrix enforced in CI | P-09, P-04 |
| T-FAIL | Failure & recovery tests | Injected faults produce halts, alerts, and clean recovery; never a signal | P-08 |

Roadmap phases (DOC-05) state which test types each phase introduces; a phase cannot exit without its listed test types running in CI.

## 5. Acceptance Criteria for This Document

- [ ] AC-02-1: Every principle has all four parts (rule, enforcement, verification, failure condition) — no enforcement-free principles.
- [ ] AC-02-2: Every test type in §4 is referenced by at least one principle and at least one roadmap phase.
- [ ] AC-02-3: The P-04 "never" and "may" lists match DOC-01 goals G-01/G-06 and contain all nine prohibited determinations verbatim.
- [ ] AC-02-4: The import prohibitions in P-09 are consistent with the matrix in DOC-03 §4 (single source: DOC-03; P-09 summarises).
- [ ] AC-02-5: PR template includes a "principles affected" section referencing P-xx IDs.

## 6. Unresolved Decisions Affecting Principles

- B-05 / B-04: final risk arithmetic cannot be property-tested (T-PROP) until account/sizing model and contract specs exist.
- B-09: T-PARITY tolerance definition (exact match vs documented execution-model deltas) depends on the fill model.
- B-11: promotion gates referenced by P-03/P-07 verification cadence are unset.
- Severity/incident process (Sev-1 handling referenced above) needs a one-page operational definition — assigned to the observability/runbooks document (DOC-05 §8 checklist).

---
*End of DOC-02.*
