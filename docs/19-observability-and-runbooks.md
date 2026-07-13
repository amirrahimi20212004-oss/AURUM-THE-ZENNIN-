# /docs/19-observability-and-runbooks.md

# Project Aurum — Observability and Runbooks

| Field | Value |
|---|---|
| Document ID | DOC-19 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Written | Milestone 12, per `docs/05` §8 item 14 ("metrics, alerts, dashboards, Sev definitions, halt/recovery and restore runbooks") and Phase 6's stated dependency ("Depends on: P5; alert-delivery and auth docs; observability/runbooks doc") |
| Scope discipline | This document does not restate `docs/03` §10's failure-condition table or `docs/01` §6's failure posture — it operationalizes both into a concrete Sev scale, alert catalogue, dashboard data-structure catalogue, and runbook framework, all implemented by `aurum_core.shadow` (ADR-0013). |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), Sev-1/2/3 (this document's own scale, §2).

---

## 1. Purpose and Honesty Statement — Two Different "Shadow"s

`docs/15` §7 defines a **Shadow** validation stage: "Does it survive the present? Full pipeline, no publication, duration per `docs/27`" — a pre-promotion gate that requires a genuinely live-ready risk evaluator working against a real broker/account (B-04/B-05), run for the `docs/27` VG-12 minimum duration (4 weeks) before a strategy may become a promotion candidate.

**This document, and the `shadow` module it specifies, do not implement that stage.** Milestone 12's "shadow trading" is a narrower, safer concept: **observation-only** pipeline execution against live (or live-representative) market data — no money, no orders, no live positions, no publication, exactly as the milestone's own scope states. It exists to prove the deterministic pipeline (market data → features → regime → strategies → ranking → risk → research approval) behaves correctly end-to-end against real-time data, and to give operators real monitoring/alerting infrastructure to watch it with. It does **not** count toward `docs/27` VG-12's shadow-duration gate, does **not** upgrade `risk.DeterministicRiskEvaluator`'s own readiness status (`docs/09` §8: still research-ready only), and does **not** resolve B-04/B-05. A future milestone that builds the genuine `docs/15` §7 Shadow stage will need real broker/account facts this one still does not have.

## 2. Severity Scale

Three tiers, derived directly from `docs/03` §10's existing response categories (halt / degrade+alert / informational) — this document names and fixes the scale that table's own "Sev-1" reference (§10, replay mismatch row) already assumed but never defined.

| Sev | Meaning | System response | Examples (from `docs/03` §10) |
|---|---|---|---|
| **Sev-1** | The pipeline cannot be trusted to continue | Immediate halt (`SystemHalted`) or auto-disable of the affected strategy | Audit log unwritable, registry unreachable, replay mismatch, unexpected pipeline exception |
| **Sev-2** | A real capability is degraded but the system is not unsafe | Alert raised, affected capability degrades (e.g. WS updates, one provider), pipeline continues on remaining capability | Redis down (cache only, Postgres remains authoritative), a single data provider offline while another is healthy, feed stale/gap |
| **Sev-3** | Informational — expected or non-blocking | Logged/recorded, no alert escalation | LLM unavailable (proceed without advisory), market closed, a provider running slow but within tolerance |

Sev classification is always a **deterministic function of already-observed facts** (P-04/P-01) — never an AI judgement, never a human guess at incident time. `shadow.alerts` (§4) implements each mapping below as a pure function.

## 3. Metrics Catalogue (`shadow.monitoring`, `shadow.metrics`)

**Operational monitoring** (Part D — tracked per shadow session, reusing existing computation wherever it exists rather than reimplementing):

| Metric | Source |
|---|---|
| Provider uptime / connection state | `marketdata.providers.health.evaluate_heartbeat` (Milestone 7, reused directly) |
| Provider latency (p50/p95/p99) | `marketdata.providers.latency.summarize_latency` (Milestone 7, reused directly) |
| Stream connection state | `marketdata.providers.streaming.evaluate_stream_state` (Milestone 7, reused directly) |
| Missing candles / late candles | New: `shadow.monitoring` compares expected candle cadence (from the session's declared timeframe) against `CandleClosed` arrival times |
| Feature / regime / strategy / ranking / risk / validation failures | New: `shadow.monitoring` records one event per stage exception, never silently swallowed |
| Shadow approvals / shadow vetoes | Derived from the shadow decision log (`shadow.events`, §5 of `docs/19`'s companion module) |
| System health | `shadow.health.compute_system_health` (§5) — a pure reduction over the above |

**Research metrics** (Part H — daily aggregates, computed from the shadow decision log, never a separate tracked counter that could drift from the log itself):

daily shadow opportunities, daily approvals, daily vetoes, approval percentage, strategy usage counts, regime usage counts, provider usage counts, risk-veto-reason usage counts, validation-stage usage counts.

## 4. Alert Catalogue (`shadow.alerts`)

**Events only — no notification channel** (`docs/01` B-12, alert delivery, remains open and out of this milestone's scope; task instruction: "These are events only. No notifications."). Every alert is a deterministic function of already-observed state, persisted as a `shadow.events` row (`kind="alert"`) and, where it corresponds to an existing `docs/03` §5.2 event, also written to `audit` via the module that already owns that event (`marketdata.providers.health`/`.streaming` already call `audit.record_event` on transition — `shadow` does not duplicate those calls, only reads their results).

| Alert | Sev | Trigger (deterministic condition) |
|---|---|---|
| `ProviderOffline` | Sev-1 if no configured provider is `connected`/`degraded`; Sev-2 if at least one other provider remains healthy | `ProviderHealth.state == "disconnected"` (`marketdata.providers.health`) |
| `ProviderSlow` | Sev-3 | `ProviderLatencyStatistics.p95_ms` exceeds the session's declared latency tolerance |
| `FeatureFailure` | Sev-2 | Feature Engine evaluation raises or returns a required feature not `OK` |
| `RiskEngineFailure` | Sev-1 | The risk evaluator itself raises (distinct from a normal `RiskVeto` — a veto is the system working correctly; an exception is the gate breaking) |
| `ValidationFailure` | Sev-2 | `research.validation` stage raises during a shadow-triggered validation pass |
| `UnexpectedPipelineException` | Sev-1 | Any unhandled exception during `shadow.runner`'s cycle — always halts that session (§7) |
| `MarketClosed` | Sev-3 | Session's declared session/hours predicate reports closed (informational, expected daily) |
| `NoData` | Sev-2 | No `CandleClosed` received within the session's expected cadence tolerance (matches `docs/03` §10's "feed stale/gap") |
| `EmergencyHalt` | Sev-1 | Operator-triggered or `docs/01` §6 system-level halt condition observed during a shadow session |

## 5. Dashboard Data-Structure Catalogue (`shadow.health`)

Deterministic, JSON-serialisable data structures only — **no frontend is built this milestone** (explicit exclusion). Each is a pure reduction over already-persisted `shadow` schema state, safe to compute on demand:

`CurrentRegimeStatus`, `ProviderStatus` (per configured provider), `StrategiesEnabledStatus`, `CurrentCandidateStatus`, `CurrentWinnerStatus`, `RiskStatus`, `ValidationStatus`, `PromotionStatus`, `SystemHealthSnapshot` (the top-level reduction of all of the above plus every open Sev-1/Sev-2 alert).

## 6. Historical Comparison (`shadow.comparison`)

Reuses `research.similarity.find_similar_samples`/`SimilarityResult` directly (Milestone 5 infrastructure, already forbidden from producing a probability or edge claim by its own design — `docs/15`/Milestone 5's "Do NOT fabricate probabilities or claim predictive edge"). `shadow.comparison` supplies the `pool: Sequence[HistoricalSample]` from `research`'s own persisted trade/experiment history and persists the resulting `SimilarityResult` (counts, distances, dataset/snapshot references only) as a `shadow.events` row (`kind="historical_comparison"`) linked to the shadow decision it was computed for. No new similarity algorithm, no probability, no fabricated edge — a reference lookup only, exactly as instructed.

## 7. Halt and Recovery Runbook Framework

For every Sev-1 condition (§2/§4), the same three-part shape:

1. **Detection**: the deterministic function/exception that fires (§4's Trigger column).
2. **Automatic response**: the affected shadow session transitions to `halted` (`shadow.session`); no further `CandleClosed` events are processed for that session; the `EmergencyHalt` or condition-specific alert is recorded.
3. **Operator recovery** (manual — this document specifies the steps, it does not automate them; automating operator judgement is explicitly out of scope, P-04): confirm the underlying condition has cleared (provider reconnected, exception root-caused and fixed, registry/audit reachable again); start a **new** shadow session (sessions are never resumed in place — matches `docs/03` §10's "run marked `aborted`, never resumed into publication" convention, applied to shadow sessions) referencing the halted session in its own metadata for continuity of the audit trail.

This is the full extent of "runbooks" this milestone provides: a documented, structured procedure. No paging/notification system exists (B-12 open) and none is built here.

## 8. B-11/B-12/Phase 6 Resolution Status

**Nothing here resolves an open blocker.** This document specifies infrastructure (§2–§7) that `shadow` (ADR-0013) implements; it does not itself close B-12 (alert delivery channel — still no notification path exists) or any part of Phase 6 beyond the shadow-mode slice this milestone builds. `docs/15` §7's Shadow validation stage remains blocked on B-04/B-05 exactly as `docs/09` §8 already states.

## 9. Acceptance Criteria for This Document

- [x] AC-19-1: A concrete Sev-1/2/3 scale exists, derived from `docs/03` §10's existing response categories, not invented independently of them.
- [x] AC-19-2: Every Part D/G alert/metric named in the Milestone 12 task has a stated source and (for alerts) a Sev mapping and deterministic trigger.
- [x] AC-19-3: The dashboard data-structure catalogue names data structures only — no frontend commitment.
- [x] AC-19-4: Historical comparison is stated to reuse `research.similarity` without adding a new probability/edge claim.
- [x] AC-19-5: The runbook framework is actionable (detection → automatic response → operator recovery) without automating operator judgement.
- [x] AC-19-6: This milestone's "shadow" is explicitly distinguished from `docs/15` §7's Shadow validation stage, with neither conflated nor silently resolved.

---
*End of DOC-19.*
