# ADR-0053 — Validation Science Framework (Milestone 51)

| Field | Value |
|---|---|
| ADR ID | ADR-0053 |
| Status | **Approved** |
| Date | 2026-07-25 |
| Amends | `docs/03-system-architecture.md` §2/§3 (`research` extension, no new module row); `docs/41-self-improving-research-operating-system.md` §11 (M51 marked built) |
| Creates | `docs/69-validation-science-framework.md`; `aurum_core.research.validation_science` (new subpackage, same schema `research`, same role `aurum_research` — **no new bounded context**) |
| Concerns | Milestone 51, exactly the scope the instruction approved — no machine learning, no strategy generation, no trade execution, no broker integration, no portfolio allocation, no risk calculations |

## Context

**"It validates evidence."** The instruction's own Purpose statement draws a sharp line: this milestone determines whether a research hypothesis, trading edge, or portfolio recommendation is *scientifically credible* before any downstream lifecycle management (edge health, opportunity ranking, capital allocation, risk governance, decision authorization) relies on it — a validation layer that sits conceptually *underneath* all five prior `research`/`portfolio` governance milestones, not alongside them. It never generates strategies, never allocates, never executes, never computes risk — it only judges evidence that already exists.

**Why this belongs in `aurum_core.research`, and why as a new subpackage.** Validation science is a research-quality question, not a portfolio-governance question — it extends `aurum_core.research` a fifth time, alongside `edge_lifecycle` (Milestone 44), `opportunity_ranking` (Milestone 45), `autonomous_orchestrator` (Milestone 46), and `explainability` (Milestone 47), reading `edge_lifecycle`/`opportunity_ranking` facts through their own public interfaces exactly as those modules already established for each other.

**A deeper-than-usual naming collision — not merely lexical, a genuine shape overlap with a pre-existing quartet of flat modules.** `research.validation` (Milestone 4/11) already implements a `Verdict`/`StageResult`/`bonferroni_adjusted_confidence_level` pipeline tightly coupled to the live research pipeline's own `experiments`/`gates`/`holdout_unlock` state machine over real `TradeResult`/`ExperimentRecord` objects. `research.walkforward`/`research.robustness`/`research.metrics` already implement walk-forward windows, bootstrap confidence intervals, Monte Carlo trade-order reshuffling, parameter perturbation, and Sharpe/drawdown metrics — genuinely generic over `Sequence[Decimal]`, not `TradeResult`-coupled. Separately, `aurum_core.validation_evidence_engine` (Milestone 29) is a wholly unrelated, top-level, `common`-only bounded context governing the *evidentiary process itself* (citations, corroboration, provenance) — not statistical validation at all. Resolved with a subpackage name distinct from *both*: `validation_science`, chosen to reflect the instruction's own title precisely while avoiding either collision, proven untouched in every direction (`test_research_validation_science_no_circular_import.py`).

**"Reuse, don't duplicate," applied at the function level, not just the module level.** Four of fourteen named metrics (`sharpe_ratio`, `maximum_drawdown` — plus `sortino_ratio`/`calmar_ratio`/`recovery_factor` deriving from the same reused `max_drawdown` figure) and four of nine named scientific tests (Walk-Forward Optimisation, Monte Carlo Equity Simulation, Bootstrap Resampling, Parameter Perturbation) directly reuse `research.metrics`/`research.walkforward`/`research.robustness`'s own already-generic functions — never recomputed. `research.validation.bonferroni_adjusted_confidence_level` is reused directly for the Multiple Testing bias check. The remaining computations are independently implemented over this module's own `ValidationEvidenceInput` shape (a bare, caller-supplied return sequence, not a `TradeResult` sequence) — mirroring the established `discovery.metrics`/`edge.metrics`/`paper.metrics` "different input shape, independent reimplementation" precedent.

**`Expired` is deliberately not a fourth `ValidationOutcome` value — the sharpest lifecycle-modeling decision this milestone made.** The instruction's own Decision Outcomes section lists four: Validated, Conditionally Validated, Rejected, Expired. But `decision_authorization`'s own precedent (ADR-0052 Decision) established "outcome fixed at creation, status event-sourced" — `outcome` is the permanent scientific verdict, never rewritten. Expiry is fundamentally different in kind from the other three: it reflects *temporal staleness* of the evidence window, not a fresh governance judgement at validation time. Resolved by making `ValidationOutcome` a three-valued `Literal` (`validated`/`conditionally_validated`/`rejected`, fixed forever), while `expired` is a `ValidationStatus` a study transitions *into* later via a dedicated `expire_validation_study` lifecycle operation — a study that scientifically `rejected` two years ago is still, historically, `"rejected"`, never retroactively relabelled `"expired"` merely because its evidence window has gone stale.

**The first genuinely three-way branching fork in this arc.** `risk_governance`/`decision_authorization` each forked their own `evaluated` status two ways (`approved`/`rejected`). This milestone's own `evaluated` forks *three* ways (`validated`/`conditionally_validated`/`rejected`) — the identical priority-ordered, most-terminal-first event-kind lookup those two modules established still resolves it correctly, extended with `ValidationExpired` sitting between the three-way fork and `superseded`/`archived`.

**Seven entities against six differently-shaped named lists (14 metrics, 9 scientific tests, 7 bias types, 5 overfitting metrics, 8 robustness dimensions, 9 pipeline stages) — resolved by treating process structure and finding-shape separately from entity count.** Pipeline stages are process structure, never a persisted entity. Bias-detection checks, overfitting-analysis metrics, and scientific-test outcomes — three named lists, 21 total findings — share one flexible `ValidationEvidence` entity, distinguished by `category`/`evidence_type` (open strings), mirroring `decision_authorization.DecisionReason`'s own "one flexible, independently-recorded finding entity" precedent rather than three separate near-identical tables. `ValidationResult` (fourteen metrics) and `ValidationScore` (eight robustness dimensions, including Overall) map most cleanly onto the instruction's own named lists and keep their own dedicated entities.

**Two of eight `ValidationScore` dimensions (Liquidity, Execution) are genuinely unavailable at this abstraction level — disclosed, direct caller-attestation pass-throughs, never fabricated formulas.** Real market-depth/order-book/fill-rate data is not read anywhere in this subpackage (`facts.py`'s own module docstring: "the statistical evidence a study is actually scored against ... is always caller-supplied, never fetched"). Mirrors `metrics.compute_exposure`/`compute_capacity_estimate`'s identical, already-established precedent for the same category of missing platform fact. The remaining five dimensions (Market, Time, Instrument, Volatility, Regime) are computed for real from the caller's own return evidence — two of them (Regime, Instrument) via direct reuse of one generic label-grouping function (`scientific_tests.run_regime_segmentation`), applied once to `regime_labels` and once to `instrument_labels`.

**Two of five overfitting metrics are disclosed, closed-form *simplifications* of their literature namesakes, never silently presented as the literal textbook formula.** The full Probability of Backtest Overfitting requires the combinatorially-symmetric cross-validation (CSCV) procedure over many independently-generated trial return paths — this module receives exactly one in-sample and one out-of-sample series per study, so it uses a direct, disclosed relative-Sharpe-degradation construction instead. The full Deflated Sharpe Ratio requires the normal quantile function `Φ⁻¹`, unavailable in this platform's `Decimal`-only, float-free arithmetic (ADR-0003/ADR-0010) — this module uses a disclosed variance-inflation-only simplification (division by `sqrt(trial_count)`) instead. White's Reality Check, by contrast, is computed for real via seeded bootstrap over the platform's own established `SeededRng.choices_with_replacement` primitive — no simplification needed there.

**A single caller-supplied `SeededRng` threaded through the entire pipeline in one fixed call order**, mirroring `portfolio.stress.run_portfolio_stress_test`'s identical "one rng, fixed call order" discipline — reproducibility for a given seed depends on `register_validation_study`'s own internal call order never changing, not on each seeded computation drawing from its own independent generator.

**Supersession key is `(target_type, target_id)`, a composite, not a single foreign key** — unlike `decision_authorization.Decision` (which targets exactly one `AllocationSet`), a `ValidationStudy` targets one of four heterogeneous kinds, so `target_id` alone is not guaranteed unique across kinds. `rejected` and `expired` are both excluded from the "current, supersedable" status set — rejection is a deliberate governance judgement (`decision_authorization`'s own precedent), and expiry is already a formal, dedicated retirement via its own lifecycle operation, neither is a stale draft to be quietly swept aside by a routine re-registration.

## Decision

### Module, schema, and import contract (extends the existing `research` schema/role)

Extend `aurum_core.research` with a new subpackage `aurum_core.research.validation_science` — **same schema `research`, same role `aurum_research`, same import contract** (`research` may not reach `api`/`ai_gateway`, may not directly import `marketdata` — both already satisfied; `edge_lifecycle`/`opportunity_ranking`/flat `research.validation`/`research.metrics`/`research.walkforward`/`research.robustness` are intra-`research` imports). No new migration role, no new import-linter contract.

### Data model (insert-only/append-only throughout, `docs/02` P-06)

- `validation_studies` — `validation_study_id`, `target_type`, `target_id`, `version` (sequential, per `(target_type, target_id)`), `parameters_version`, `overall_validation_score`, `assessments` (JSONB, all nine dimensions), `outcome` (`validated`/`conditionally_validated`/`rejected`, fixed at creation), `reasoning` (deterministic template string, fixed at creation), `created_at`. `status` resolved from `validation_events`.
- `validation_events` — dedicated, append-only, `kind`-discriminated log scoped to `validation_study_id`.
- `validation_results` — `validation_result_id`, `validation_study_id`, `metric_type`, `value` (nullable — an undefined metric is honestly `NULL`, never a fabricated zero), `narrative`, `created_at`. Always exactly fourteen rows per study.
- `validation_scores` — `validation_score_id`, `validation_study_id`, `dimension_type`, `value` (non-null), `narrative`, `created_at`. Always exactly eight rows per study (seven named dimensions plus Overall).
- `validation_evidence` — `validation_evidence_id`, `validation_study_id`, `category` (`bias`/`overfitting`/`scientific_test`), `evidence_type`, `value` (nullable), `detected` (nullable boolean), `narrative`, `created_at`. Always exactly twenty-one rows per study (seven bias findings, five overfitting metrics, nine scientific-test outcomes).
- `validation_snapshots` — `validation_snapshot_id`, `validation_study_id` (unique — one per study), `summary`, `statistical_findings`, `bias_findings`, `robustness_findings`, `failure_conditions`, `confidence_assessment`, `recommendation`, `created_at`.
- `validation_history` — `validation_history_id`, `target_type`, `target_id`, `previous_validation_study_id`, `new_validation_study_id`, `previous_score`, `new_score`, `previous_outcome`, `new_outcome`, `new_version`, `recorded_at`. Written only when a supersedable prior study exists for the same target.
- `validation_reports` — `validation_report_id`, `validation_study_id` (unique — one per study), `report_text`, `metrics_summary` (JSONB), `scores_summary` (JSONB), `evidence_summary` (JSONB, numeric counts), `created_at`.

### Lifecycle (first genuinely three-way branching fork in this arc)

```
draft                    -> {evaluated, archived}
evaluated                -> {validated, conditionally_validated, rejected, superseded, archived}
validated                -> {expired, superseded, archived}
conditionally_validated  -> {expired, superseded, archived}
rejected                 -> {archived}
expired                  -> {archived}
superseded                -> {archived}
archived                  -> {}                                          # terminal
```

All eight named events map directly from the instruction's own Events section; `ValidationSuperseded`/`ValidationArchived` are the two ADR-added lifecycle-completion events. `ValidationOutcome` is a three-valued `Literal` (`validated`/`conditionally_validated`/`rejected`) fixed permanently at creation; `expired` is a status only, never rewriting `outcome` (Context, above).

### Generation, scoring, and lifecycle operations (`validation_science/facts.py`, `metrics.py`, `scientific_tests.py`, `bias.py`, `overfitting.py`, `robustness.py`, `scoring.py`, `decision.py`, `generation.py`, `lifecycle_ops.py` — pure `Decimal`, no floats; seeded randomness permitted for Monte Carlo/bootstrap/permutation-style statistical resampling only, never for a decision itself)

- `facts.py` — `ValidationEvidenceInput` (every caller-supplied statistical fact — returns, regime/instrument labels, bias attestations, parameter values, walk-forward structure, health scores), `gather_validation_target_context(target_type, target_id)`: reads `edge_lifecycle`/`opportunity_ranking` through their own public interfaces for governed target kinds; `hypothesis`/`portfolio_recommendation` targets are opaque references, never dereferenced against a sibling module.
- `metrics.py` — all fourteen named deterministic metrics (Sharpe/Sortino/Calmar/Profit Factor/Expectancy/Maximum Drawdown/Recovery Factor/Win Rate/Average R/Tail Risk/Exposure/Holding Time/Turnover/Capacity Estimate).
- `scientific_tests.py` — all nine named scientific tests.
- `bias.py` — all seven named bias detectors.
- `overfitting.py` — all five named overfitting metrics.
- `robustness.py` — all seven named robustness dimensions plus Overall.
- `scoring.py` — `ValidationParameters` (assessment weights + validated/rejection score floors + critical bias types + PBO ceiling), `compute_base_assessment_scores` (all nine assessment dimensions), `compute_overall_validation_score`.
- `decision.py` — `determine_validation_outcome`: critical-bias short-circuit, then PBO-ceiling short-circuit, then score-floor checks, then non-critical-bias-vs-clean validation.
- `generation.py` — `register_validation_study(target_type, target_id, evidence, rng, at, parameters=None, validation_study_id=None)`: the sole creation entry point, atomic from `draft` through the final `validated`/`conditionally_validated`/`rejected` outcome, with per-target supersession.
- `lifecycle_ops.py` — `expire_validation_study` (`validated`/`conditionally_validated -> expired`, never rewrites `outcome`), `archive_validation_study` (universal escape hatch, requires a `reason`).

### Module split

`validation_science/lifecycle.py` (`ValidationStatus`, `ValidationEventKind`, `ValidationOutcome`, transition table, priority-ordered status resolution), `validation_science/models.py` (reuses `research.models.Base`), `validation_science/events.py`, `validation_science/repository.py`, `validation_science/facts.py`, `validation_science/metrics.py`, `validation_science/scientific_tests.py`, `validation_science/bias.py`, `validation_science/overfitting.py`, `validation_science/robustness.py`, `validation_science/scoring.py`, `validation_science/decision.py`, `validation_science/generation.py`, `validation_science/lifecycle_ops.py`, `validation_science/monitoring.py`.

### Explicitly out of scope (restated from the instruction, binding)

Machine learning, strategy generation, trade execution, broker integration, portfolio allocation, risk calculations. `validation_science` never generates a hypothesis, never allocates capital, never routes an order — it only judges evidence that already exists, deterministically.

## Consequences

1. **No new bounded context, no new schema, no new role, no new import-linter contract** — purely additive within the existing `research` schema/role/contract, alongside `edge_lifecycle`/`opportunity_ranking`/`autonomous_orchestrator`/`explainability` and the pre-existing flat `research` submodules.
2. **A deeper-than-usual naming collision (genuine shape overlap with `research.validation`'s own quartet, plus a separate top-level `validation_evidence_engine` collision), resolved by the `validation_science` subpackage name and proven untouched in every direction.**
3. **`Expired` is deliberately not a fourth `ValidationOutcome` value** — `outcome` is fixed forever at creation time; expiry is a status a study transitions into later, via its own dedicated lifecycle operation.
4. **The first genuinely three-way branching fork in this arc** — resolved via the identical priority-ordered, most-terminal-first event lookup `risk_governance`/`decision_authorization` already established, extended one step further.
5. **Function-level reuse, not just module-level**: four of fourteen metrics, four of nine scientific tests, and the Multiple Testing bias check all directly reuse already-generic `research.metrics`/`research.walkforward`/`research.robustness`/`research.validation` functions — never recomputed.
6. **Two overfitting metrics are disclosed, closed-form simplifications of their literature namesakes**, never silently presented as the literal textbook formula — the platform's `Decimal`-only, float-free arithmetic has no normal quantile function, and this module receives one trial's evidence, not many.
7. **Two of eight robustness dimensions (Liquidity, Execution) are disclosed caller-attestation pass-throughs** — real market-microstructure data is genuinely unavailable at this abstraction level.
8. **A single seeded RNG threaded through the entire pipeline in one fixed call order** — reproducibility for a given seed depends on `register_validation_study`'s own call order never changing.
9. **Seven entities cover six differently-shaped named lists** by treating pipeline stages as process structure and consolidating bias/overfitting/scientific-test findings into one flexible `ValidationEvidence` entity, mirroring `DecisionReason`'s own precedent.
10. **All mathematically or structurally invalid requests are rejected via `ValueError`/`ValidationLifecycleError`/`LookupError`/`DuplicateValidationStudyError` (and sibling duplicate errors) before any row is written.**
11. **Zero changes to any existing module**, including every pre-existing `research` submodule's own files, `edge_lifecycle`, `opportunity_ranking`, and the flat `research.validation`/`research.metrics`/`research.walkforward`/`research.robustness` modules this subpackage reads from.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 51 completion report. No commit is made until the user requests one.
