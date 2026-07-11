risk — Risk Engine: `RiskEvaluator` protocol, hash-bound approval/veto records, risk-state ledger. Final veto authority; no override path may ever be added (P-05). Owns schema: risk. Sizing arithmetic blocked by B-04/B-05.

## Status (Milestone 4 — Deterministic Backtesting, Research Validation, and Experiment Infrastructure)

Implemented and real: `RiskEvaluator` protocol (`evaluate(candidate, evaluation_time) -> RiskApproval | RiskVeto`), `compute_candidate_params_hash` (P-05's "hash covers the candidate's exact parameters"), append-only persistence (`risk_decisions`, idempotent on `(candidate_params_hash, risk_profile_version)`), and `AlwaysVetoRiskEvaluator` — the one production evaluator this milestone ships.

`AlwaysVetoRiskEvaluator` vetoes every candidate, unconditionally. This is not a stub: B-04/B-05 (account/sizing model) and DOC-09 (risk-rules document) are both open, so there is no approved arithmetic by which a real evaluator could compute a position size (direct task instruction: "Do not implement production account sizing or live risk rules unless DOC-09 is approved"). Mirrors `intelligence.RegimeEngine`'s always-`"uncertain"` behaviour from Milestone 3.

`risk.types.CandidateLike` is a structural `Protocol` (not an import of `strategies.framework.SetupCandidate`) — `risk` may not import `strategies` (docs/03 §4); the real `SetupCandidate` satisfies this Protocol without either module depending on the other.

A test-only evaluator that can *approve* (`AlwaysApproveRiskEvaluator`, `tests/support/fixture_risk.py`) exists purely to exercise `research.execution.ExecutionSimulator`'s code path — never importable from production.
