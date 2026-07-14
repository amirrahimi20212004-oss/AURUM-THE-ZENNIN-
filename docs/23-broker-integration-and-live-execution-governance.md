# /docs/23-broker-integration-and-live-execution-governance.md

# Project Aurum — Broker Integration and Live Execution Governance

| Field | Value |
|---|---|
| Document ID | DOC-23 |
| Status | APPROVED-DRAFT — **B-14 further informed, not resolved** (this document defines the *governance framework* — selection criteria, prerequisites, deployment stages, prohibitions, go/no-go checklist — that a future broker choice and live-execution activation must satisfy; it does not itself select a broker, does not activate live execution, and confirms no new fact about any real broker) |
| Version | 0.1.0 |
| Resolves | Neither B-14 (`docs/01` §7: "Broker integration choice (future execution phase)") nor B-04/B-05 (unchanged from `docs/08`/`docs/09` — see §2 below). Fulfils `docs/05` §8 checklist item 18, renamed from the reserved title `docs/23-broker-integration-decision.md` to `docs/23-broker-integration-and-live-execution-governance.md` because the actual content required (selection *criteria* plus prerequisites/stages/prohibitions/checklist, not a *decision*) is broader than "decision" implies — `docs/05` §8 updated to match (§10 below) |
| Written | Milestone 15, Part E, per direct instruction: must not choose a broker based on assumptions; must clearly identify unverified facts |
| Scope discipline | This document owns **process and governance**: what must be true, verified, and signed off before any broker is chosen or any live order is placed. It does not own account/instrument data modelling (`docs/08`), risk sizing/veto arithmetic (`docs/09`), market-data vendor research (`docs/06`/`docs/28` — a *data-feed* decision, not a *broker/execution* decision, even where a candidate happens to be the same company), or observability mechanics (`docs/19`). It cross-references each rather than duplicating them. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), NG-xx (DOC-01 §5), ADR-0003 (numeric determinism), ADR-0010 (`DecimalValue`).

---

## 1. Purpose and Honesty Statement

No broker has been contacted, contracted, or connected to this platform. No live order has ever been placed by any code in this repository (NG-01: "No order execution or broker order routing... execution exists only inside the backtest simulator", `apps/core/src/aurum_core/paper` — Milestone 13 — remains an *internal* simulated brokerage with no real broker or real money, `docs/29` §1). B-04 (broker contract specifications), B-05 (account and sizing model), and B-14 (broker integration choice) are all open (`docs/01` §7). This document cannot and does not change any of that.

What it *can* do, honestly: define the **process** a real broker choice and a real live-execution activation must go through — criteria a candidate broker must be evaluated against (§3), the facts about any candidate that are explicitly not yet known (§4), the technical and organisational prerequisites live execution requires beyond what `docs/08`/`docs/09` already specify (§5), the sequential deployment stages between "research only" and "live capital at risk" (§6), the things that may never happen regardless of stage (§7), and a concrete go/no-go checklist with human sign-off fields (§8) that a future milestone or operator actually completes when the time comes. Every criterion and prerequisite below is a **question to be answered during actual broker selection**, never an answer this document supplies in advance.

## 2. Relationship to Existing Documents (no duplication)

- **`docs/08` (Broker and Account Model)** already defines the typed `AccountState`/`InstrumentMetadata`/`PortfolioState`/`CostAssumptions` shapes the risk engine consumes, populated today with disclosed synthetic values, and already states B-04/B-05's acceptance steps (`docs/08` §7): confirm a broker and its real contract specs, decide the account model and real currency/size, replace every synthetic value with confirmed real figures, only then reconsider `live_eligible` status. **This document does not restate those steps** — §5 below adds *execution-specific* prerequisites on top of them, and treats `docs/08` §7's steps as a precondition to even starting §6's deployment stages.
- **`docs/09` (Risk Rules)** already states its evaluator is "research-ready, not live-ready" (`docs/09` §8) and that neither B-04 nor B-05 is resolved (`docs/09` §9). `risk.DeterministicRiskEvaluator` is not wired into any live path today, and `AlwaysVetoRiskEvaluator` remains `pipeline.coordinator`'s only default (`docs/09` §7) — this document does not change that default either; only a future, separately-scoped milestone may, and only after every gate in this document is satisfied.
- **`docs/06`/`docs/28` (Market Data Vendor Decision / Provider Comparison)** are **data-feed** decisions, not broker/execution decisions, even though one researched data candidate — OANDA — happens to also be a regulated retail broker (`docs/28` §3). §3.9 below treats this as a *disclosed, unverified observation worth evaluating first*, never a selection, and never conflates "recommended as a data source" with "chosen as an execution broker."
- **`docs/19` (Observability and Runbooks)** already defines the Sev-1/2/3 scale, halt/recovery runbook shape, and `SystemHalted`/`SystemResumed` events this document's kill-switch prerequisite (§5) and emergency-halt prohibition (§7) both depend on, without redefining them here.
- **`docs/29` (Paper Trading)** is the platform's own internal, no-real-broker simulated brokerage (`docs/29` §1) — the sanctioned rehearsal environment for every strategy before any live capital is ever considered. §6's deployment stages build on top of it, distinguishing it explicitly from a *broker's own* demo/practice account (§6 Stage 2; §7's demo-vs-live prohibition).
- **`docs/30` (Champion-Challenger Research Laboratory)** governs *research* promotion (a challenger becoming a new champion) with its own human-gated `promote_challenger` step — orthogonal to and never a substitute for this document's live-execution go/no-go (§7 makes this explicit).
- **`docs/01` §7 / `docs/05` §6, §8** register B-14 and gate Phase 9 ("Broker integration + production hardening") on it; §10 below records the filename correction this document makes to `docs/05` §8 item 18.

## 3. Broker Selection Criteria (structural — not a decision)

No candidate broker has been evaluated against these criteria yet. Each is phrased as a question a future selection process must answer and record, with a cited, verifiable source — never a guess, never an assumption carried over from the *market-data* research in `docs/06`/`docs/28` (which asked a different question: "can we read prices from this vendor," not "can we place and manage live orders through this vendor").

1. **Regulatory status and jurisdiction.** Which regulator(s) license the broker, in which jurisdiction(s), under what license number(s) — confirmed from the regulator's own public register, not the broker's marketing page alone? Is the jurisdiction one Aurum's operator is legally permitted to trade through?
2. **Instrument and contract availability.** Does the broker offer XAU/USD (PD-01) as a CFD, spot, or futures product? What are its actual contract specifications (`docs/08` §4's fields: contract size, tick size, min/max size, size increment, margin requirement rate) — confirmed from the broker's own contract specification page or account documentation, not inferred from a market-data API description?
3. **API/connectivity quality for order entry** (distinct from the market-data quality `docs/28` already assessed): does the broker publish an order-entry API (REST/FIX/WebSocket)? What order types does it support (market, limit, stop, stop-limit)? What does it guarantee about fill confirmation latency and format? Does its order-entry wire format use exact decimal strings or IEEE-754 floats for prices/sizes (the same ADR-0003-critical question `docs/28` asked of market-data endpoints, asked here of the *order-entry* endpoint specifically — a different endpoint, not necessarily the same answer)?
4. **Account types and capital requirements.** Does it offer a genuine practice/demo account against the *same* API used for live trading (§6 Stage 2 depends on this)? What is the minimum funding to open a live account? What account types exist (retail, professional, institutional) and what protections/leverage limits attach to each?
5. **Execution quality.** What does the broker publish (or what can be independently verified) about typical spread, slippage, and requote behaviour for XAU/USD specifically, including during high-volatility/news windows? What order-rejection conditions exist?
6. **Cost structure.** Commission model (spread-only, commission-plus-raw-spread, or both), financing/swap/rollover rates for overnight positions, inactivity fees, withdrawal fees.
7. **Operational reliability.** Published API uptime/status history, rate limits, maintenance-window policy, and support responsiveness for API-related incidents.
8. **Data/execution vendor overlap.** Does this broker also serve as (or share infrastructure with) a market-data candidate already evaluated in `docs/06`/`docs/28`? A shared vendor is not a decision criterion in itself, but a single reconciliation surface (one vendor's timestamps/precision/outage behaviour to reason about instead of two) is a real, disclosable simplification worth weighing — see §3.9.
9. **Existing overlap with `docs/28`'s recommendation — disclosed, not decided.** `docs/28` §3 researched OANDA as a market-data candidate and recorded it as (in OANDA's own description) "a regulated retail FX/CFD broker." That characterisation was recorded for its *data API's* sake and was never independently verified against a regulator's public register, never checked against OANDA's actual order-entry API, and is not, and must not be read as, a broker selection. If a future selection process evaluates OANDA under criteria 1–8 above and it satisfies them, the fact that it is already the market-data primary recommendation (§3.8) is a legitimate tie-breaker, not a substitute for actually evaluating it.
10. **Exit/termination terms.** Notice period, fund-withdrawal process and timeline, and data-portability of trade history on account closure.

## 4. Explicitly Unverified Facts (mandatory disclosure)

The following are **not known** by this platform today, for any broker, and must not be assumed true of any future candidate without independent, cited verification:

- No broker's actual regulatory license number, jurisdiction, or standing has been checked against a regulator's public register (this includes OANDA — `docs/28` §3's "regulated retail... broker" phrase is the vendor's own description, recorded for market-data purposes, not independently confirmed here).
- No broker's real contract specifications for XAU/USD (contract size, margin rate, tick size, size limits) are known — B-04 remains open exactly as `docs/08` §7 states.
- No broker's real spread, slippage, or execution-quality figures under live trading conditions are known — B-03 remains open (`docs/09` §9 already states this for the risk engine's own sizing inputs; it is equally true for broker selection).
- No broker's order-entry API wire format (decimal-string vs. float, per ADR-0003) has been confirmed for any candidate — `docs/28`'s precision findings (§3 of that document) were checked only against *market-data* endpoints, never an order-entry endpoint.
- No broker's demo/practice account has been confirmed to behave identically to its live account for fill quality, slippage, or latency — this is a widely-discussed characteristic of retail CFD/FX brokers generally, but it has not been independently verified for any specific candidate in this codebase's research to date, and must not be assumed either way.
- No legal or regulatory review of Aurum's own obligations (as the operator of automated trading software, in whatever jurisdiction it is eventually operated from) has been performed. This document has no authority to perform one and does not attempt to.
- No account has been opened, no credential has been provisioned, and no funds have been committed to any broker by this project.

## 5. Live Execution Prerequisites

`docs/08` §7 and `docs/09` §9 already state the account/sizing/risk-arithmetic prerequisites for B-04/B-05 (confirm broker + real contract specs; decide account model, currency, size; replace every synthetic value; only then reconsider `live_eligible`). This section adds the **execution-specific** prerequisites those documents do not cover, all of which must be satisfied in addition to, not instead of, `docs/08` §7's steps:

1. A broker satisfying §3's criteria has actually been selected and contracted (this document does not select one).
2. Credentials are provisioned through a secret-safe mechanism — never committed to git, never printed or logged in plaintext (§7; see the credential-presence-without-value-exposure pattern `docs/23`'s companion activation-readiness work, Milestone 15 Part F, establishes for market-data adapters, applied identically here).
3. An order-routing code path exists. **None exists today** — `research.execution.ExecutionSimulator` and `aurum_core.paper` both simulate fills entirely in-process; building a real order-routing adapter is out of scope for this document and for Milestone 15 (see this milestone's own Out of Scope list).
4. A reconciliation mechanism exists between the broker's own reported fills/positions and the platform's risk/signal records — so a real fill can be traced back to the approval record that authorised it (mirrors the audit-trail discipline `docs/03` §8 and `docs/30` §10 already require for research decisions, extended to real fills).
5. The kill-switch/emergency-halt path (`docs/19`'s `SystemHalted`/`SystemResumed`, Sev-1 response) is wired to actually stop new order submission, not merely to stop new *signal* generation, and has been tested against a real or realistic broker-API failure mode (timeout, rejection, disconnect).
6. Monitoring/alerting is wired for execution-specific failure modes `docs/19`'s existing catalogue does not yet cover: order rejected, partial fill, broker API unreachable, reconciliation mismatch.
7. A funded account exists, sized appropriately for the smallest viable position under the approved risk profile (`docs/09`), with the operator's own written acknowledgement of the capital placed at risk.
8. Legal/compliance review appropriate to the operator's jurisdiction has been performed by someone qualified to perform it (§4 — this document cannot and does not substitute for that review).

## 6. Mandatory Deployment Stages

Each stage requires the **previous** stage's own go/no-go sign-off (§8) before advancing. No stage may be skipped.

| Stage | Description | Real capital at risk | Depends on |
|---|---|---|---|
| **0 — Research/backtest** | `research.execution.ExecutionSimulator` against historical data. Current state for every strategy. | None | — |
| **1 — Shadow trading** | Observation-only pipeline execution against live/live-representative market data — no orders, no positions, no publication (`docs/19`/`aurum_core.shadow`, Milestone 12). Already exists; does not itself advance readiness for Stage 2. | None | Stage 0 complete |
| **2 — Broker demo/practice execution** | Real order-entry/fill-reporting round trips against the **selected broker's own** demo/practice API (§3.4) — distinct from `docs/29`'s internal simulated brokerage, which never touches a real broker API at all. Proves the real order-routing adapter (§5.3) actually works against the real wire protocol. | None (demo account) | Stage 1 complete; broker selected (§3); order-routing adapter built and tested |
| **3 — Live trial** | Minimum viable capital, hard per-trade/per-day loss circuit breakers set *below* the risk engine's own configured limits (extra safety margin), continuous human monitoring, explicit pre-declared trial duration and expected-vs-actual tolerance. | Minimum viable, explicitly bounded | Stage 2 complete; every §5 prerequisite satisfied; §8 checklist signed off |
| **4 — Scaled live execution** | Position sizing scaled up only after Stage 3's trial demonstrates expected (risk-engine-approved) vs. actual (broker-reported) outcomes agree within the pre-declared Stage 3 tolerance. | Scaled, per the then-current risk profile | Stage 3 trial period complete and reviewed; §8 checklist re-signed for this stage |

## 7. Absolute Prohibitions

These hold regardless of stage, regardless of urgency, and regardless of who is asking:

1. **No live order may ever be placed without human sign-off for the stage it occurs in.** There is no fully-autonomous go-live — extending P-08's "AI Agent Plane has no execution authority" all the way to the execution boundary itself: no AI Agent Plane component may select a broker, approve a stage transition, or place/modify/cancel any live order (P-04, P-05, P-08).
2. **No broker credential may be committed to version control, logged in plaintext, or exposed in an error message or report.**
3. **No stage in §6 may be skipped**, "to save time" or for any other reason, and no stage's own §8 sign-off may be back-dated or reused for a later stage.
4. **No live execution may begin while B-04 or B-05 remains open.** This document's existence does not resolve either blocker — only completing `docs/08` §7's and `docs/09` §9's stated acceptance steps does.
5. **Champion-Challenger promotion (`docs/30`) is never a substitute for this document's go/no-go.** A promoted challenger becomes a new *research* champion; it does not authorise a single live order. The two governance processes are orthogonal and both must independently pass.
6. **A broker's demo/practice account behaviour is never treated as proof of its live-account behaviour.** Fill quality, slippage, and latency are industry-documented to potentially differ between demo and live accounts for retail CFD/FX brokers generally (§4) — Stage 2 (§6) proves the *integration* works, not that live economics will match it.
7. **No stage-4 capital scaling may exceed what the Stage 3 trial's own pre-declared tolerance was actually measured against.** Scaling based on a shorter or differently-configured trial than the one actually run is not permitted.

## 8. Go/No-Go Checklist

To be completed in full, per stage transition (§6), before that transition occurs. A blank or "not verified" row blocks the transition.

| # | Item | Verification method | Verified (Y/N) | Verified by | Date | Notes |
|---|---|---|---|---|---|---|
| 1 | Broker selected against every §3 criterion, with cited sources | Written selection record | | | | |
| 2 | Every §4 previously-unverified fact now confirmed or explicitly still open | Written record, one line per fact | | | | |
| 3 | `docs/08` §7 acceptance steps complete (real contract specs, real account model) | Updated `docs/08` §3.1/§4.1 or successor record | | | | |
| 4 | `docs/09` §9 acceptance steps complete (risk arithmetic validated against real data where required) | Updated `docs/09` §9 or successor record | | | | |
| 5 | Every §5 execution prerequisite satisfied | Per-item written confirmation | | | | |
| 6 | Order-routing adapter built and tested against broker demo/practice API (Stage 2) | Test results / logs | | | | |
| 7 | Kill-switch tested against a real or realistic broker-API failure | Test results / logs | | | | |
| 8 | Reconciliation mechanism verified (a known fill traces to its approval record) | Worked example / audit trail excerpt | | | | |
| 9 | Legal/compliance review performed and its outcome recorded | Reviewer's own written sign-off | | | | |
| 10 | Trial capital amount and hard circuit-breaker levels documented and below risk-engine limits (Stage 3) | Written record | | | | |
| 11 | Pre-declared trial duration and expected-vs-actual tolerance documented (Stage 3) | Written record | | | | |
| 12 | Stage 3 trial outcome reviewed against its own pre-declared tolerance before any Stage 4 scaling | Written review | | | | |

**Human sign-off (required, one block per stage transition):**

- Reviewer name: _______________________
- Role/authority: _______________________
- Stage transition approved (0→1 / 1→2 / 2→3 / 3→4): _______________________
- Date: _______________________
- Attestation: "I have personally verified every checked item above and accept responsibility for this stage transition." Signature: _______________________
- Next scheduled review date: _______________________

## 9. Out of Scope for This Document

Selecting an actual broker; building an order-routing adapter; activating `risk.DeterministicRiskEvaluator` (or any evaluator) on any live path; changing `pipeline.coordinator`'s `AlwaysVetoRiskEvaluator` default; performing the legal/compliance review §5 item 8 and §8 item 9 require; opening any account or provisioning any real credential. All remain for a future, separately-scoped milestone, gated on this document's own checklist (§8) and on B-04/B-05/B-14 all resolving.

## 10. Correction to `docs/05` §8 Checklist Item 18

`docs/05` §8 originally reserved item 18 as `docs/23-broker-integration-decision.md`. This document is written instead as `docs/23-broker-integration-and-live-execution-governance.md`, because the content actually required — selection criteria, unverified-facts disclosure, execution prerequisites, deployment stages, prohibitions, and a go/no-go checklist — is a governance *framework*, not a single decision record; a genuine "decision" document (recording which broker was actually chosen) would be a future ADR, written only once §8's checklist is actually completed for a real candidate. `docs/05` §8's table is updated to reference this filename (see that document).

## 11. Acceptance Criteria for This Document

- [x] AC-23-1: No broker is selected, named as chosen, or assumed — every reference to a specific company (OANDA) is explicitly flagged as unverified and non-binding (§3.9, §4).
- [x] AC-23-2: Every fact not independently confirmed is explicitly listed as unverified, not silently assumed (§4).
- [x] AC-23-3: This document does not duplicate `docs/08`/`docs/09`'s existing account/risk prerequisites — it cross-references them and adds only execution-specific content (§2, §5).
- [x] AC-23-4: The go/no-go checklist (§8) has explicit human sign-off fields and blocks a stage transition on any unverified item.
- [x] AC-23-5: Absolute prohibitions (§7) extend P-04/P-05/P-08's AI-has-no-execution-authority principle explicitly to the live-order boundary.
- [x] AC-23-6: B-04/B-05/B-14 resolution status is stated precisely — none resolved by this document (header, §1, §7 item 4).

---
*End of DOC-23.*
