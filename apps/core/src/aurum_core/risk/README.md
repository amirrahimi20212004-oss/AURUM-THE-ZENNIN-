risk — Risk Engine: `RiskEvaluator` protocol, hash-bound approval/veto records, risk-state ledger. Final veto authority; no override path may ever be added (P-05). Owns schema: risk. Sizing arithmetic implemented (docs/09, Milestone 10) but research-scoped only — live account/broker facts blocked by B-04/B-05.

## Status (Milestone 10 — Deterministic Risk Engine, Position Sizing, and Account Protection)

`DeterministicRiskEvaluator` is real, deterministic, and fully tested — a **second** evaluator alongside the unchanged `AlwaysVetoRiskEvaluator`, never wired into any live/default code path.

- **`docs/08-broker-and-account-model.md`**/**`docs/09-risk-rules.md`** (new): provider-neutral account/instrument/portfolio/cost data model and the full deterministic rule set — see each document's own §1 honesty statement for exactly what is and isn't confirmed.
- **`risk.account`** (new): `AccountState`, `InstrumentMetadata`, `OpenExposure`, `PortfolioState`, `CostAssumptions` — every type an explicit caller-supplied input, never autonomously fetched (`risk` has no broker connection, and none exists anywhere in this platform).
- **`risk.profile`** (new): `RiskProfile` (every `docs/09` §4 threshold, versioned) and `research_risk_profile()` (registers/reads back RSK-01…RSK-12 via `registry.parameters`, ADR-0012 — never a duplicated code literal).
- **`risk.sizing`** (new): pure `Decimal` arithmetic — `docs/09` §5's exact fixed-fractional, cost-aware, broker-normalized sizing formula. Every rounding step favours the account: sizes floor to `size_increment` (never round up), commission is reserved from the cash-risk budget before sizing, never after.
- **`risk.evaluator`** (new): `DeterministicRiskEvaluator`, satisfying `RiskEvaluator` exactly. Constructor-injected immutable snapshot (risk profile, instrument metadata, account state, portfolio state, cost assumptions, market-open flag) — `evaluate()` never mutates any of them, never fetches anything itself. Every one of the 22 `docs/09` §6 veto reason codes is reachable and independently tested (`risk.reasons`).
- **`risk.decisions`** extended: `RiskApproval` gains 12 new self-contained fields (content-addressed account/instrument/cost references, entry/stop/target, stop distance, risk fraction, cash risk, estimated execution cost, margin requirement, resulting total open risk, calculation fingerprint) so an approval is independently auditable/reproducible without needing the original candidate object. `RiskVeto` gains two optional audit fields, populated only when computable. Migration `0014` (additive-only).
- **`risk.identity`** extended: `compute_account_state_ref`/`compute_instrument_metadata_ref`/`compute_cost_assumptions_ref` (content-addressed references for caller-supplied snapshots with no other persisted identity) and `compute_risk_calculation_fingerprint` (binds an approval to *every* input its arithmetic depended on).

`AlwaysVetoRiskEvaluator` itself is completely unchanged this milestone — still the only evaluator `pipeline.coordinator`'s own construction path uses. `risk.types.CandidateLike` is unchanged (still a structural `Protocol`, not an import of `strategies.framework.SetupCandidate` — docs/03 §4).

**Blocked/partial, by design, not oversight:** every `AccountState`/`InstrumentMetadata` value `docs/08` §3.1/§4.1 supplies is a labelled `[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]` — B-04/B-05 are further resolved (a real engine and real data-model home now exist), not closed. This evaluator is **research-ready, not shadow-ready, not live-ready** (`docs/09` §7/§8).

A test-only evaluator that can *approve* unconditionally (`AlwaysApproveRiskEvaluator`, `tests/support/fixture_risk.py`) still exists purely to exercise `research.execution.ExecutionSimulator`'s code path in tests that don't need real sizing — never importable from production, and now updated to construct the extended `RiskApproval` shape.

See the Milestone 10 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 4 — Deterministic Backtesting, Research Validation, and Experiment Infrastructure)

Implemented and real: `RiskEvaluator` protocol (`evaluate(candidate, evaluation_time) -> RiskApproval | RiskVeto`), `compute_candidate_params_hash` (P-05's "hash covers the candidate's exact parameters"), append-only persistence (`risk_decisions`, idempotent on `(candidate_params_hash, risk_profile_version)`), and `AlwaysVetoRiskEvaluator` — the one production evaluator this milestone ships.

`AlwaysVetoRiskEvaluator` vetoes every candidate, unconditionally. This is not a stub: B-04/B-05 (account/sizing model) and DOC-09 (risk-rules document) were both open at the time, so there was no approved arithmetic by which a real evaluator could compute a position size. Mirrors `intelligence.RegimeEngine`'s always-`"uncertain"` behaviour from Milestone 3. (See Milestone 10 above: DOC-09 now exists, and a real second evaluator has been added — this evaluator itself remains unchanged and is still the only one any live/default code path uses.)

`risk.types.CandidateLike` is a structural `Protocol` (not an import of `strategies.framework.SetupCandidate`) — `risk` may not import `strategies` (docs/03 §4); the real `SetupCandidate` satisfies this Protocol without either module depending on the other.

A test-only evaluator that can *approve* (`AlwaysApproveRiskEvaluator`, `tests/support/fixture_risk.py`) exists purely to exercise `research.execution.ExecutionSimulator`'s code path — never importable from production.
