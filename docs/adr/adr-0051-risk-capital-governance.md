# ADR-0051 — Risk & Capital Governance Engine (Milestone 49)

| Field | Value |
|---|---|
| ADR ID | ADR-0051 |
| Status | **Approved** |
| Date | 2026-07-23 |
| Amends | `docs/03-system-architecture.md` §2/§3 (`portfolio` extension, no new module row); `docs/41-self-improving-research-operating-system.md` §11 (M49 marked built) |
| Creates | `docs/67-risk-capital-governance-engine.md`; `aurum_core.portfolio.risk_governance` (new subpackage, same schema `portfolio`, same role `aurum_portfolio` — **no new bounded context**) |
| Concerns | Milestone 49, exactly the scope the instruction approved — no trade execution, no broker integration, no portfolio optimisation, no machine learning, no analytics, no signal generation |

## Context

**Governance Philosophy, restated as the load-bearing design constraint it is.** The instruction's own words: "Research proposes. Allocation recommends. Risk governs. Risk decisions are independent. No downstream component may bypass a rejected Risk Review. Capital preservation always overrides expected return." Every structural decision below traces back to one of these four sentences.

**Why Risk Governance belongs after Allocation, and why it extends `portfolio` rather than inventing a new bounded context.** By Milestone 48 the platform can convert a ranked opportunity into a recommended capital weight — but nothing yet independently checks whether that recommendation is *safe* before it could be acted on. That check is a portfolio-risk-policy question, not a research or allocation question, so it belongs in `aurum_core.portfolio` alongside `capital_allocation` (Milestone 48) and the pre-existing flat `portfolio` submodules (Milestone 24), reading `capital_allocation`'s already-governed facts exactly as `capital_allocation` itself reads `research.opportunity_ranking`'s/`research.explainability`'s.

**"Risk decisions are independent" is enforced structurally, not just by convention.** `risk_governance` never imports a mutator from `capital_allocation` — only `assemble_*`/`get_*`/`list_*` — and it never writes to any `capital_allocation` table. A `RiskReview` is a wholly separate, read-only, second opinion over an already-final `AllocationSet`, not a second capping pass that reshapes it (contrast `capital_allocation.constraints`, which genuinely *reshapes* weights). `test_capital_allocation_does_not_import_risk_governance` proves the dependency is one-directional: Allocation has never heard of Risk.

**"No downstream component may bypass a rejected Risk Review" is why `register_risk_review` is a single atomic call carrying a review all the way from `draft` to its final `approved`/`approved_with_warnings`/`rejected` status, unlike Milestones 47/48's own "reach a second status, then a separate, optional `publish_*` step" shape.** A governance decision that required a later, separate, skippable act to take effect would itself be exactly the bypassable gap the instruction warns against. There is deliberately no `approve_risk_review`/`reject_risk_review` operation — the decision is a pure, deterministic function of the evaluation, rendered the instant evaluation completes.

**"Capital preservation always overrides expected return" is enforced as an unconditional short-circuit, not a heavily-weighted scoring input.** `determine_governance_decision` checks for any `critical`-severity violation *first*, before ever consulting `overall_governance_score` — a portfolio with a 0.99 governance score and one critical breach is still rejected. A purely score-weighted design (where a catastrophic single breach could theoretically be "outvoted" by eight compliant dimensions) would not honor this sentence; the unconditional short-circuit does.

**A naming collision in the plain-English and near-identifier sense — not the first this arc has produced, but the sharpest.** `aurum_core.risk` (Milestone 10) already exists as a wholly unrelated top-level bounded context: account state and margin/exposure bookkeeping (`risk.account`, `risk.OpenExposure`), read by `capital_allocation` itself for existing-position exposure headroom. This milestone's own brief is named "Risk & Capital Governance" — resolved by placing the new subpackage at `aurum_core.portfolio.risk_governance`, distinct at both the filesystem and the import-path level from `aurum_core.risk`, disclosed here rather than left as an unexplained naming choice. No import path exists between the two in either direction (`test_no_risk_governance_file_imports_top_level_risk_module` / `test_top_level_risk_module_does_not_import_risk_governance` prove both directions; `risk_governance` does read `capital_allocation`'s own re-export of `risk.OpenExposure`-derived facts only transitively, never `aurum_core.risk` directly).

**A second, milder naming-proximity note.** `portfolio.capital_allocation` (Milestone 48) is the new subpackage's most literal neighbour by directory. No collision here — the two subpackages coexist side by side under `portfolio/`, exactly as `capital_allocation` itself coexists beside the pre-existing flat `portfolio.allocation` module. `risk_governance` genuinely imports `capital_allocation` (a real, disclosed dependency, not a coincidental name clash); the reverse import does not exist, proven the same way.

**A genuinely branching lifecycle — the first in this arc.** Every prior milestone's own lifecycle (M40–M48) is a flat, monotonically-deepening chain: each event kind maps to a status strictly "further along" than the last, so a plain `max(fired_event_kinds, key=depth)` walk resolves status correctly. `RiskReview` genuinely forks at `evaluated`: the very next status is *either* `approved` *or* `rejected`, two siblings at the same depth, not a strict total order. `resolve_risk_review_status` therefore uses a priority-ordered lookup (most-terminal-first: `archived` > `superseded` > `rejected` > `approved`-variants > `evaluated`) rather than a depth-ranked walk — documented in `lifecycle.py`'s own module docstring as a deliberate, disclosed departure from the established convention, not an oversight. `rejected` is deliberately excluded from ever transitioning to `superseded` (no such arrow exists in either of the instruction's own two lifecycle diagrams) — a rejected review stays rejected until explicitly archived, mirroring the instruction's own insistence that a rejection is a deliberate governance judgement, never something quietly swept aside by a later, unrelated re-evaluation.

**Thirteen named constraints, several deliberately sharing one underlying observed value — disclosed exactly as `capital_allocation`'s own "two constraints share the identical cash-based formula shape" precedent (ADR-0050 Context) and `research.regime`'s own "five named methods reduce to two genuinely distinct decision procedures" precedent (ADR-0045 Context) already established.** `capital_preservation`, `max_portfolio_drawdown`, and `max_position_size` all observe the single largest allocation's own weight — a genuine, real portfolio-governance practice, since "how much could I lose on one bad bet" is asked from three independently-configurable policy angles (a soft preservation target, a drawdown-scenario ceiling, and a hard per-position limit), not three different underlying facts. `max_sector_exposure`/`max_asset_exposure`/`max_strategy_exposure` are also structurally identical checks (a per-bucket ceiling), differentiated only by which of `AllocationSnapshot`'s three exposure breakdowns each reads.

**`max_correlated_exposure` cannot use a genuine correlation matrix — `aurum_core.analytics` is explicitly out of scope.** Resolved by grouping allocations via their already-governed `Opportunity.regime_context` field (opportunities sharing a regime context are treated as the platform's own honest proxy for "correlated," since no covariance computation is available to this module) — an already-governed fact, never a fabricated correlation calculation.

**`leverage` is structurally, disclosedly trivial.** No margin or leverage capability exists anywhere on this platform — no broker integration, and `docs/08`'s own `AccountState` model carries no margin field. By `capital_allocation`'s own weight-normalization invariant, `total_allocated_weight` can never exceed `1.0`. The honest, disclosed result is a constant `1.0` score for the `leverage` assessment dimension and a `max_leverage` constraint that is structurally always compliant at any ceiling `<= 1.0` — mirroring `intelligence.RegimeEngine`'s own Milestone 3-era "always uncertain" precedent for a genuinely unreachable finding, not a fabricated non-trivial one.

**The Governance Decision is itself deterministic reasoning, never natural-language generation.** Every `RiskDecision.reasoning` string is assembled from fixed Python f-string templates over already-computed facts (the score, the violation count, the specific critical constraint names) — no LLM call, no probabilistic phrasing, reproducible byte-for-byte given the same evaluation.

**A proactively-applied Milestone 47 performance lesson, applied from the first draft rather than discovered by testing.** Every "get latest"/"get current" repository function in this module (`get_latest_risk_review`, `get_latest_risk_review_for_allocation_set`, `get_current_risk_review_for_allocation_set`) was written from the start as a direct, bounded query (`ORDER BY ... DESC LIMIT 1`, or a newest-first scan that stops at the first supersedable match) — never `max(list_all_X(), key=...)`. Whole-history monitoring aggregates (`list_most_violated_constraints`, `compute_average_governance_score`, `compute_average_portfolio_volatility`, `compute_average_leverage`, `compute_constraint_distribution`, `compute_violation_distribution`) likewise delegate to a direct SQL `COUNT`/`AVG`/`GROUP BY` rather than an in-Python scan over every review's every constraint/violation.

**A genuine correctness gap found and fixed by testing.** `list_risk_reviews_by_outcome`/`list_approved_risk_reviews`/`list_risk_reviews_by_constraint_type` originally crashed with an unhandled `LookupError` if any `RiskConstraint`/`RiskDecision` row referenced a `risk_review_id` with no matching `RiskReview` row — reachable only via a raw write bypassing `register_risk_review`'s own normal path (exactly the scenario `test_role_can_insert_and_select_risk_decisions`'s own schema-grants proof deliberately exercises). Fixed by skipping such rows rather than crashing the whole platform-wide query, mirroring `opportunity_ranking.ranking_pass.rank_opportunities`'s own identical, already-established "tolerate pre-existing out-of-band data" precedent (`_assemble_risk_reviews_tolerating_orphans`).

## Decision

### Module, schema, and import contract (extends the existing `portfolio` schema/role)

Extend `aurum_core.portfolio` with a new subpackage `aurum_core.portfolio.risk_governance` — **same schema `portfolio`, same role `aurum_portfolio`, same import contract** (`portfolio` already permits `common/registry/risk/edge/challenger/discovery/execution_analysis/research`, which covers everything this subpackage needs — `research.opportunity_ranking`/`research.explainability` and `portfolio.capital_allocation` are all reached via existing allowances). No new migration role, no new import-linter contract.

### Data model (insert-only/append-only throughout, `docs/02` P-06)

- `risk_reviews` — `risk_review_id`, `allocation_set_id`, `version` (sequential, per-allocation-set), `parameters_version`, `overall_governance_score`, `assessments` (JSONB `dict[str, str]`, Decimal-as-string, all nine dimensions), `created_at`. `status` resolved from `risk_review_events` via priority-ordered lookup.
- `risk_review_events` — dedicated, append-only, `kind`-discriminated log scoped to `risk_review_id`.
- `risk_constraints` — `risk_constraint_id`, `risk_review_id`, `constraint_type` (open string, documented via `KNOWN_RISK_CONSTRAINT_TYPES`), `target_reference`, `limit_value`, `observed_value`, `breached`, `created_at`. One row per check performed — including non-breached checks, unlike `RiskViolation`.
- `risk_violations` — `risk_violation_id`, `risk_review_id`, `constraint_type`, `observed_value`, `threshold`, `severity` (`low`/`medium`/`high`/`critical`, closed-form step function of breach ratio), `recommendation` (fixed template), `created_at`. One row per *breached* check only.
- `risk_decisions` — `risk_decision_id`, `risk_review_id` (unique — exactly one decision per review), `outcome` (`approved`/`approved_with_warnings`/`rejected`), `reasoning` (deterministic template string), `created_at`.
- `risk_review_history` — `risk_review_history_id`, `allocation_set_id`, `previous_risk_review_id`, `new_risk_review_id`, `previous_governance_score`, `new_governance_score`, `previous_outcome`, `new_outcome`, `new_version`, `recorded_at`. Written only when a supersedable prior review exists for the same allocation set.

### Lifecycle (the first genuinely branching lifecycle in this arc)

```
draft      -> {evaluated, archived}
evaluated  -> {approved, rejected, superseded, archived}
approved   -> {superseded, archived}
rejected   -> {archived}
superseded -> {archived}
archived   -> {}                                          # terminal
```

`rejected` is never reachable from `superseded`-adjacent transitions, and never itself transitions to `superseded` — matching the instruction's own two lifecycle diagrams exactly, with no undrawn arrow invented. `evaluated -> superseded` is a legal direct skip, mirroring every prior milestone's identical precedent for a review superseded before its own decision is rendered. All seven named events map directly from the instruction's own Events section; `RiskReviewSuperseded`/`RiskReviewArchived` are the two ADR-added lifecycle-completion events, mirroring `AllocationSuperseded`/`AllocationArchived`'s own precedent.

### Generation (`risk_governance/facts.py`, `scoring.py`, `constraints.py`, `decision.py`, `generation.py` — pure `Decimal`, no floats, no seeded randomness, no ML)

- `facts.py` — `gather_allocation_set_facts`: reads `capital_allocation`/`research.opportunity_ranking`/`research.explainability` through their own public interfaces only (`assemble_*`/`get_*`/`list_*`, never a mutator).
- `scoring.py` — `RiskGovernanceParameters` (assessment weights + thirteen independently-configurable ceilings/floors + approval/rejection score floors), `compute_base_assessment_scores` (eight of nine assessment dimensions), `compute_constraint_compliance_score` (the ninth), `compute_overall_governance_score` (the weighted composite, tenth score).
- `constraints.py` — `evaluate_risk_constraints` (all thirteen named checks), `build_violations` (breach-ratio-graded severity + fixed-template recommendation).
- `decision.py` — `determine_governance_decision`: critical-violation short-circuit, then score-floor checks, then warning-vs-clean approval.
- `generation.py` — `register_risk_review(allocation_set_id, at, parameters=None, risk_review_id=None)`: the sole creation entry point, atomic from `draft` through the final decision, with per-allocation-set supersession.
- `lifecycle_ops.py` — `archive_risk_review` (universal escape hatch, any non-terminal `-> archived`, requires a `reason`) — the *only* lifecycle operation beyond `register_risk_review` itself, since the decision is rendered atomically and never requires a separate approval act.

### Module split

`risk_governance/lifecycle.py` (`RiskReviewStatus`, `RiskReviewEventKind`, `RiskGovernanceOutcome`, transition table, priority-ordered status resolution), `risk_governance/models.py` (reuses `portfolio.models.Base`), `risk_governance/events.py`, `risk_governance/repository.py`, `risk_governance/facts.py`, `risk_governance/scoring.py`, `risk_governance/constraints.py`, `risk_governance/decision.py`, `risk_governance/generation.py`, `risk_governance/lifecycle_ops.py`, `risk_governance/monitoring.py`.

### Explicitly out of scope (restated from the instruction, binding)

Trade execution, broker integration, portfolio optimisation, machine learning, analytics, signal generation. `risk_governance` never enforces or reshapes any weight — it only evaluates, records, and decides.

## Consequences

1. **No new bounded context, no new schema, no new role, no new import-linter contract** — purely additive within the existing `portfolio` schema/role/contract, alongside `capital_allocation` and the pre-existing flat `portfolio` submodules.
2. **A sharp naming collision with the pre-existing, unrelated top-level `aurum_core.risk` bounded context, resolved by the `risk_governance` subpackage name and proven untouched in both directions** by a dedicated no-circular-import test.
3. **Risk decisions are structurally independent of Allocation** — `risk_governance` never mutates any `capital_allocation` table, and the dependency is proven one-directional.
4. **`register_risk_review` completes the entire lifecycle atomically, from `draft` through a final `approved`/`approved_with_warnings`/`rejected` decision** — no separate, bypassable "publish" step exists for a governance decision, honoring "no downstream component may bypass a rejected Risk Review."
5. **Capital preservation overrides expected return by unconditional short-circuit, not by score weighting** — any critical-severity violation forces rejection regardless of how high the overall governance score is.
6. **The first genuinely branching lifecycle in this arc** — resolved via a priority-ordered, most-terminal-first event lookup rather than the established flat monotonic-depth walk, disclosed as a deliberate departure.
7. **Several named constraints deliberately share one underlying observed value** (largest allocation weight; per-bucket exposure), differentiated only by independently-configured thresholds — a real portfolio-governance practice, disclosed rather than hidden.
8. **`max_correlated_exposure` uses already-governed regime-context grouping, never a fabricated correlation matrix**; `leverage` is structurally always compliant, disclosed honestly rather than fabricated as a non-trivial finding.
9. **Three repository functions and six monitoring aggregates proactively apply the Milestone 47 performance lesson** — direct bounded queries and SQL-level aggregation from the start.
10. **A genuine correctness gap (crash on an out-of-band-orphaned cross-reference) was found by testing and fixed**, mirroring an already-established platform-wide tolerance precedent.
11. **All mathematically or structurally invalid requests are rejected via `ValueError`/`RiskReviewLifecycleError`/`LookupError`/`DuplicateRiskReviewError` (and sibling duplicate errors) before any row is written** — no spurious partial state from a rejected request.
12. **Zero changes to any existing module**, including every pre-existing `portfolio` submodule's own files, `capital_allocation`, and every `research` sibling this module reads from (one additive, zero-behavior-change interface-completeness fix to `capital_allocation/__init__.py`'s own public re-export list, documented in `docs/67` §12).

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 49 completion report. No commit is made until the user requests one.
