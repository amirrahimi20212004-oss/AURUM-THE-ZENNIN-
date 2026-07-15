# Project Aurum — Documentation Index

Status snapshot: 2026-07-13

| File | Title | Status |
|---|---|---|
| `01-vision-and-scope.md` | Vision and Scope (goals G-xx, provisional decisions PD-xx, non-goals NG-xx, blocker register B-01…B-14) | APPROVED-DRAFT |
| `02-engineering-principles.md` | Engineering Principles (P-01…P-14, test taxonomy T-xx) | APPROVED-DRAFT (P-13 Enforcement clause narrowed — ADR-0006) |
| `03-system-architecture.md` | System Architecture (modules, import matrix, events, MarketView, AI plane, Risk Engine veto) | APPROVED-DRAFT (§5.4 canonical event metadata matrix added — ADR-0006, ADR-0007) |
| `04-data-and-reproducibility.md` | Data and Reproducibility (L0–L3 layers, lineage, snapshot manifests, fingerprint) | APPROVED-DRAFT |
| `05-development-roadmap.md` | Development Roadmap (Phases 0–9, Documentation Completion Checklist) | APPROVED-DRAFT (renumbering amendment adopted — ADR-0001) |
| `06-market-data-vendor-decision.md` | Market Data Vendor Decision Record | APPROVED-DRAFT (B-01 partially resolved — Milestone 3) |
| `07-sessions-and-time.md` | Sessions and Time (session/DST/weekend-closure definitions) | APPROVED-DRAFT (B-08 partially resolved — Milestone 3; Opening Drive still open) |
| `08-broker-and-account-model.md` | Broker and Account Model (`AccountState`/`InstrumentMetadata`/`PortfolioState`/`CostAssumptions`) | APPROVED-DRAFT (B-04/B-05 further resolved — real data model + synthetic research-default values, Milestone 10; no real broker/account exists — see §7) |
| `09-risk-rules.md` | Risk Rules and Deterministic Sizing (PD-12-sourced + RSK-01…12 thresholds, sizing formula, veto reason codes) | APPROVED-DRAFT (B-04/B-05 further resolved — real rule set/arithmetic activated, Milestone 10; not live-ready — see §9) |
| `10-regime-definitions.md` | Regime Definitions (Tier-A/B regimes, RP-06/07/08/12/16-22 v1 values, hysteresis) | APPROVED-DRAFT (B-06 further resolved — real classifier activated, Milestone 9; thresholds are research defaults, not validated — see §9) |
| `11-backtest-execution-model.md` | Deterministic Backtest Execution Model (fill rules, cost model, ambiguity policy) | APPROVED-DRAFT (B-09 partially resolved — Milestone 4; numeric spread/slippage magnitudes and parity tolerance still open) |
| `14-strategy-trend-pullback.md` | Trend Pullback Strategy Spec | **PROPOSED — UNAPPROVED** (B-07 open; §16 approval checklist unsigned) |
| `15-research-framework.md` | Research Framework (hypothesis lifecycle, anti-overfitting, promotion governance) | APPROVED-DRAFT (thresholds pending B-11) |
| `16-gold-market-behaviour.md` | Gold Market Behaviour knowledge base (epistemic tiers, claim register GM-xx) | RESEARCH KNOWLEDGE BASE (staleness review 2027-01) |
| `17-market-regime-engine.md` | Market Regime Engine Spec (10-regime taxonomy, RP-01…21) | IMPLEMENTATION-READY STRUCTURE (taxonomy adopted — ADR-0002; RP-xx thresholds unset, owned by `docs/10`, not yet written; **§8's `correlation_id` field conflicts with ADR-0006 — flagged, unresolved, see below**) |
| `18-feature-engine.md` | Feature Engine Spec (registry, vector, FP register) | IMPLEMENTATION-READY STRUCTURE (parameters unset; fingerprint tuple adopted — ADR-0004; numeric-determinism for exact prices adopted — ADR-0003, scoped to raw prices only, computed-feature representation remains open for Phase 3; parameter-registry unification recorded as ADR-0005 candidate) |
| `19-observability-and-runbooks.md` | Observability and Runbooks (Sev-1/2/3 scale, metrics/alert/dashboard catalogues, halt/recovery runbook shape, Shadow Trading's observation-only scope) | APPROVED-DRAFT (new, Milestone 12; B-12 further informed, not resolved — alert **events** only, no delivery channel — see §4) |
| `23-broker-integration-and-live-execution-governance.md` | Broker Integration and Live Execution Governance (selection criteria, unverified-facts disclosure, live-execution prerequisites, deployment stages, absolute prohibitions, go/no-go checklist with human sign-off) | APPROVED-DRAFT (new, Milestone 15; B-14 further informed, not resolved — no broker selected, no live execution authorized — see §1; filename corrected from the `docs/05` §8-reserved `docs/23-broker-integration-decision.md` — see §10) |
| `24-strategy-failed-breakout.md` | Failed Breakout Strategy Spec | **PROPOSED — UNAPPROVED** (B-07 open; §16 approval checklist unsigned; Milestone 6) |
| `25-strategy-opening-drive.md` | Opening Drive Strategy Spec | **PROPOSED — UNAPPROVED** (B-07 open; §16 approval checklist unsigned; further informs but does not resolve B-08's research half; Milestone 8) |
| `27-validation-and-promotion-gates.md` | Validation and Promotion Gates (VG-01…10 thresholds, Bonferroni multiplicity method, walk-forward schemes, four-outcome promotion recommendation) | APPROVED-DRAFT (B-11 further resolved — real gates activated, Milestone 11; thresholds are research defaults, not validated against real trade data — see §9) |
| `28-market-data-provider-comparison.md` | Market Data Provider Research and Comparison Record (7 new candidates vs. `docs/06`'s London Strategic Edge; OANDA/Twelve Data recommended primary/failover) | APPROVED-DRAFT (B-01 further informed, not resolved — Milestone 7) |
| `29-paper-trading-and-simulated-brokerage.md` | Paper Trading Engine, Simulated Brokerage, and Portfolio Ledger (order/position/ledger rules, margin/P&L formulas, reused DOC-11 fill mechanics) | APPROVED-DRAFT (new, Milestone 13; **not** a `docs/05` §8 checklist item — see §1; resolves no blocker — see §9) |
| `30-champion-challenger-research.md` | Champion-Challenger Research Laboratory (single-variable Scientific Method rule, experiment lifecycle, validation-pipeline orchestration, comparison reports, binary promotion recommendation) | APPROVED-DRAFT (new, Milestone 14; **not** a `docs/05` §8 checklist item — see §1; resolves no blocker — see §13) |
| `31-edge-intelligence-and-probability-calibration.md` | Edge Intelligence and Probability Calibration Engine (trade-observation schema, probability calibration formulas, edge/robustness metrics, recommendation-free reports, ORB research vocabulary), extended by the deterministic evidence pipeline (§8–§9) that pulls completed `research`/`paper` trades into observations idempotently | APPROVED-DRAFT (new, Milestone 16; amended Milestone 17, ADR-0018; **not** a `docs/05` §8 checklist item — see §1; resolves no blocker — see §2) |
| `32-probability-engine.md` | Probability Decision Engine (deterministic Beta-Binomial Bayesian win-probability model, confidence intervals, conditional-probability/ranking reports over `edge`'s already-persisted observations) | APPROVED-DRAFT (new, Milestone 18; **not** a `docs/05` §8 checklist item — see §1; resolves no blocker — see §2) |
| `33-execution-attribution-and-edge-decomposition.md` | Execution Attribution and Realised Edge Decomposition (per-trade cost attribution, six-step waterfall decomposition, execution-quality metrics, conditional/ranking reports over an explicitly caller-assembled `TradeExecutionRecord`) | APPROVED-DRAFT (new, Milestone 19; filed as `docs/33` — the task brief's own requested `docs/32` slot was already taken by `docs/32-probability-engine.md`, see this document's own header note; **not** a `docs/05` §8 checklist item — see §1; resolves no blocker — see §2) |

Companion file: `00-architecture-foundation.md` — the original 20-section architectural foundation from which docs 01–05 were derived. It is historical/companion, not independently versioned going forward; where it conflicts with 01–05 or 14–18, the later, living document governs.

## Renumbering amendment (adopted — ADR-0001)

DOC-05 §8 originally reserved 14–18 as: 14 trend-pullback, 15 failed-breakout, 16 opening-drive, 17 range-reversion, 18 validation-and-promotion-gates. Slots 15–18 were assigned instead to the research framework, market-behaviour knowledge base, regime engine, and feature engine. Per ADR-0001, the displaced documents are renumbered to:

- `docs/24-strategy-failed-breakout.md` — **written, Milestone 6** (PROPOSED/UNAPPROVED, see index above)
- `docs/25-strategy-opening-drive.md` — **written, Milestone 8** (PROPOSED/UNAPPROVED, see index above)
- `docs/26-strategy-range-reversion.md`
- `docs/27-validation-and-promotion-gates.md` — **written, Milestone 11** (owns B-11; all references to "DOC-18 (B-11)" in docs 14–15 now resolve here; see index above)

`docs/05` §8 has been updated to use these canonical filenames directly. `docs/26` does not exist yet — its filename is reserved, not authored (out of scope until its own milestone).

## DOC-10 vs DOC-17 (regime engine) — scope split

`docs/10-regime-definitions.md` (**written, Milestone 9**) and `docs/17-market-regime-engine.md` (written) are both required and are not duplicates. DOC-17 owns engine architecture: interfaces, state machine, hysteresis mechanism, failure behaviour, testing requirements. DOC-10 owns: the approved regime taxonomy *configuration* (activating ADR-0002's taxonomy), RP parameter values (labelled research-default, not yet validated — B-01 blocks real validation data), regime reason codes, and per-regime activation status (Tier A active / Tier B disabled). DOC-10 does not restate DOC-17's architecture.

## Event metadata semantics (ADR-0006, ADR-0007)

Every one of the 12 named v1 events (`docs/03` §5.2) now has a decided correlation/identifier requirement and timestamp field, consolidated in `docs/03` §5.4. Source/context events (`TickReceived`, `CandleClosed`, `DataQualityChanged`, `RegimeUpdated`, `CalendarWindowChanged`) never carry a pipeline correlation ID; pipeline-run events (`RunCompleted`, `SignalPublished`, `SignalVetoed`, `NoTradeRecorded`) require one; `SignalStateChanged` and `SystemHalted`/`SystemResumed` use new purpose-built identifiers (`signal_id`, `halt_id`) instead of overloading pipeline correlation semantics. **Unresolved:** `docs/17` §8's Regime Record still has its own `correlation_id` field, which conflicts with this resolution; `docs/17` was outside ADR-0006's amendment authority (`docs/02`/`docs/03`/`docs/04` only) and needs a dedicated follow-up.

## Reading order for a new engineer

01 → 02 → 03 → 04 → 05, then 16 (market knowledge), 17 → 18 (intelligence engines), 15 (research governance), 14 (first strategy proposal). See also `docs/adr/README.md` for approved and open architecture decisions.

## Open blockers

See `01-vision-and-scope.md` §7 (B-01…B-14). ADR-0002 has settled the regime *taxonomy structure* referenced by B-06; `docs/10` (Milestone 9) further resolves B-06 by activating a real, deterministic v1 classifier with research-default (unvalidated) thresholds — full resolution still needs the DOC-17 §12 validation campaign against real data, blocked on B-01. `docs/06` (Milestone 3) and `docs/07` (Milestone 3) partially resolve B-01 and B-08 respectively; `docs/11` (Milestone 4) partially resolves B-09; `docs/08`/`docs/09` (Milestone 10) further resolve B-04/B-05 by activating a real, deterministic sizing/veto engine (`risk.DeterministicRiskEvaluator`) against a synthetic account/instrument data model — full resolution still needs a real broker/account decision, and the evaluator remains research-scoped only, never live-wired; `docs/27` (Milestone 11) further resolves B-11 by fixing every numeric validation/promotion gate `docs/15` deferred to it, activating genuine `proceed`/`revise`/`reject` verdicts in `research.validation` — full resolution still needs those gates checked against real trade data, blocked on B-01; `docs/25` (Milestone 8) further informs B-08's research half (a concrete, testable session-selection proposal) without resolving it — resolution still needs the DOC-15 validation campaign against real data; `docs/28` (Milestone 7) further informs B-01 with a widened, ranked candidate set (OANDA/Twelve Data recommended) without resolving it; `docs/19` (Milestone 12) further informs B-12 by defining the full alert-event catalogue and severity scale — no delivery channel exists, so B-12 itself remains open; `docs/23` (Milestone 15) further informs B-14 with a broker selection/live-execution governance framework — no broker is selected and no live execution is authorized, so B-14 itself remains open. No blocker is fully resolved yet. No strategy implementation may begin (DOC-05 §8 gate).
