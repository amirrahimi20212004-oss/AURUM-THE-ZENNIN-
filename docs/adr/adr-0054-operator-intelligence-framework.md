# ADR-0054 — Operator Intelligence Framework (Milestone 52)

| Field | Value |
|---|---|
| ADR ID | ADR-0054 |
| Status | **Approved** |
| Date | 2026-07-26 |
| Amends | `docs/03-system-architecture.md` §2/§3 (new `operator` package row); `docs/41-self-improving-research-operating-system.md` §11 (M52 marked built) |
| Creates | `docs/70-operator-intelligence-framework.md`; `aurum_core.operator.operator_intelligence` (new top-level package, **no new Postgres schema, role, or migration** — schema-less, no new bounded context in the persistence sense) |
| Concerns | Milestone 52, exactly the scope the instruction approved — no execution, no broker connectivity, no order placement, no autonomous trading, no new bounded context |

## Context

**Operator Intelligence never creates market opinions.** The instruction's own Core Principle is the load-bearing constraint behind every decision below: this milestone aggregates, explains, prioritises, and monitors opinions that have *already* passed Research, Portfolio, Validation, Risk, and Decision Authorization — it never generates a trade idea, never overrides any of those five layers' own verdicts. It may only consume already-published outputs and present them in operator-ready form.

**"Must NOT introduce ... a new bounded context," despite genuinely being a brand-new top-level package.** Every prior brand-new top-level module in this arc (`research_scheduler`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/`research_registry`/`strategy_evolution`/`alpha_discovery`/`research_orchestrator`/`portfolio_intelligence`/`decision_engine`) gained its own dedicated Postgres schema, role, and migration — in this project's own established vocabulary, each of those *was* a new bounded context, just one the instruction never forbade. This milestone's own instruction is the first to explicitly prohibit that for a genuinely new top-level package. Resolved by making `operator.operator_intelligence` schema-less — mirroring `probability`/`execution_analysis`/`feature_mining`'s own "analytical layer with no table of its own" precedent, extended here across five consumed sources at once (the closest structural analogue is `knowledge_graph`'s own multi-source read-only sync, minus its own persisted graph tables). Every "entity" the instruction names (`OperatorSession`, `OperatorSnapshot`, `OperatorSummary`, ...) is a computed, frozen, reproducible dataclass, never a persisted row.

**A genuine new import-linter contract was still unavoidable, and is not itself a "new bounded context."** A brand-new top-level package needs *some* declared import boundary to be governed at all — `"operator may not directly import anything beyond common/research/portfolio"` (mirroring `knowledge_graph`'s own multi-source contract shape, `allow_indirect_imports = "True"` for the identical structural reason). This is additive governance, not a new schema/role/migration, and is consistent with "remain within existing architecture and contracts" — no existing contract's own allowed/forbidden lists were altered.

**`gather_operator_facts(as_of=...)` is the single fact-gathering entry point for both a live session and historical `OperatorTimeline` reconstruction** — the identical function serves both, always filtering to entities whose own immutable `created_at` is `<= as_of`, which makes "live" and "historical" the same code path rather than two divergent implementations.

**A real, proactively-discovered variant of the Milestone 47 performance lesson, found while running this milestone's own DB-dependent tests.** `capital_allocation.AllocationSet` is a **global singleton** (ADR-0050 Context) with no per-target scoping key — its own `list_all_allocation_sets()` returns the platform's *entire* allocation-set history, unbounded, now numbering well over one million rows after 52 milestones' worth of accumulated test runs against the shared, never-reset database. An initial `_allocation_set_as_of` implementation fell back to this full-scan-then-filter whenever a requested `as_of` was older than the current live allocation set — a single test file's own historical-query tests took over five minutes to complete, the identical class of cost `get_latest_ranking_for_opportunity`'s own pre-Milestone-47 implementation once produced. **Fixed by removing the fallback entirely**: since no cheap point-in-time query exists anywhere in `capital_allocation`'s own public interface (and adding one would mean modifying an already-shipped, already-tested sibling milestone, out of scope here), `_allocation_set_as_of` now honestly reports "insufficient evidence" (`None`) once its own O(1) fast path (`get_current_allocation_set()`) is exhausted, rather than paying an unbounded scan. `RiskReview`/`Decision` history, by contrast, are genuinely scoped per `allocation_set_id` (bounded, typically one to a handful of rows), so their own fallback scans remain safe and unchanged. See `[[aurum-test-isolation-pattern]]` for the full addendum.

**The Operator Readiness Engine is a fixed, priority-ordered decision tree over six named inputs, never a weighted score.** "No subjective scoring" is enforced structurally: combining five dimension-level readiness views (Research, Validation, Risk, Portfolio, Market) plus Decision publication status into one overall `READY`/`READY_WITH_WARNINGS`/`LIMITED`/`NOT_READY` verdict always takes the single worst dimension (`_worse`, a fixed severity ordering), never an average or weighted composite — deliberately distinct from `decision_authorization.scoring`'s/`risk_governance.scoring`'s own weighted-sum precedent one layer down, since this engine sits *above* those, judging whether their own already-computed verdicts are present and current, not re-scoring them.

**`MarketReadinessView` cannot import `marketdata` (Core Principle), so it is genuinely limited to what already-governed research facts disclose.** The one real signal available is the most recently governed `regime_context` recorded on any allocated opportunity/edge — the platform's own last-recorded understanding of the market regime, not a live feed check. Real market-data-feed freshness is a disclosed, caller-supplied attestation (`OperatorEvidenceInput.market_data_freshness_minutes`), mirroring `validation_science.facts.ValidationEvidenceInput`'s own "caller-supplied, never fetched" precedent for a fact genuinely unavailable at this abstraction level.

**The Operator Explanation Layer answers four fixed questions (Why? Why not? What changed? What would invalidate this?) via deterministic Python f-string templates over already-computed facts, never a language model.** `evidence_ids` always names the concrete rows (`allocation_id`, `opportunity_ranking_id`, `validation_study_id`, `risk_review_id`, `decision_id`) an explanation is built from — every claim traces back to a real, reproducible provenance record, satisfying "Evidence before explanation" and "Recommendation falsifiability" structurally rather than by convention. "What changed" reuses each sibling module's own already-persisted history entities (`AllocationHistory`, `DecisionHistory`) directly, never a bespoke diff.

**`OperatorTimeline`'s own historical reconstruction is honestly bounded by the Context item above, not a full historical replay.** Every immutable, fixed-at-creation fact (`outcome`, `reasoning`, `overall_*_score`, `created_at`) on a reconstructed snapshot is genuinely historically exact, since none of the five consumed modules ever mutate those columns after insert. `status` fields that can change after creation (supersession, publication, archival, expiry) reflect each entity's own *current* lifecycle position, not a full historical event-log replay bounded to `as_of` — disclosed here rather than silently presented as more precise than it is, the same "disclosed, not fabricated" discipline `validation_science.overfitting`'s own Probability of Backtest Overfitting/Deflated Sharpe Ratio functions already established for a different, analogous platform-arithmetic gap.

**A second, distinct cost was hiding behind the first fix, discovered when the same test file's runtime barely improved after the `AllocationSet` fallback was removed.** `research.opportunity_ranking.rank_opportunities(*, at)` scans every opportunity currently evaluated or ranked platform-wide, by its own docstring — and the shared `build_real_governance_chain()` test helper (used by every DB-dependent test file here) calls it once per invocation. The initial DB-dependent test files called this helper once per test function (following no particular discipline), reproducing the identical "expensive fixture built too many times" mistake Milestones 48-51 had already established the fix for ("build the expensive fixture exactly once per file"). **Fixed by consolidating each DB-dependent test file down to the minimum number of `build_real_governance_chain()` calls** — one "full chain" and, where relevant, one "minimal chain" comprehensive test function per file, with every related assertion merged into the single test that builds the chain, rather than spread across many small tests that each pay the cost separately.

**Consolidating chain builds surfaced a third, correctness-level bug: `AllocationSet` is a global singleton, so a module-level chain-build fixture is unsafe across test files, not just within one** — the exact `[[aurum-test-isolation-pattern]]` Milestone 50 addendum ("a global-singleton entity's 'already-published' module-level fixture is unsafe across test files since pytest collects every file's own top-level code first"), now confirmed to extend across this milestone's own five DB-dependent test files. An early consolidation attempt used a module-level `_CHAIN` constant per file; since pytest collects every file's own module-level code before any test function runs anywhere, a later-collected file's own `build_real_governance_chain()` call would silently supersede an earlier file's own `_CHAIN` (a global-singleton `AllocationSet` update), causing "as_of matches this file's own chain" assertions to fail unpredictably depending on collection order. **Fixed by building every governance chain fresh, inline, within the one test function that checks it immediately afterward, never as a module-level fixture, in every DB-dependent test file here.**

**Seven entities named under "Lifecycle" plus eight named "Read Models" are not fifteen persisted tables — they are fifteen computed value-object types, composed from a single `OperatorFacts` bundle built once per point in time.** `OperatorSession` (the top-level entry point) wraps one `OperatorSnapshot` (the full frozen bundle) plus per-opportunity and per-decision `OperatorExplanation`s; `OperatorSnapshot` itself wraps `OperatorReadinessAssessment`, `DailyOperatorPlan`, `OperatorDigest` (which wraps `OperatorSummary` and every `OperatorAlert`), and `OperatorState` (the current operating posture, distinct from the readiness verdict alone). `OperatorTimeline` is a tuple of `OperatorSnapshot`s across a date range, capped at 400 snapshots per request (a fixed, disclosed limit protecting against an accidentally enormous query, comfortably covering a year of daily snapshots) — never silently truncated.

## Decision

### Module and import contract (new top-level package, schema-less)

`aurum_core.operator.operator_intelligence` — a new top-level package with exactly one subpackage. **No Postgres schema, no role, no migration.** New import-linter contract: `"operator may not directly import anything beyond common/research/portfolio"` (`allow_indirect_imports = "True"`), mirroring `knowledge_graph`'s own multi-source contract shape.

### Consumed sources (read-only, through each one's own public interface only)

- Research: `research.edge_lifecycle`, `research.opportunity_ranking`.
- Validation: `research.validation_science`.
- Portfolio: `portfolio.capital_allocation`.
- Risk: `portfolio.risk_governance`.
- Decision Authorization: `portfolio.decision_authorization`.

### Module split

- `facts.py` — `OperatorEvidenceInput`, `OperatorFacts`, `gather_operator_facts(as_of, evidence=None)`.
- `readiness.py` — `ResearchReadinessView`, `ValidationReadinessView`, `RiskReadinessView`, `PortfolioReadinessView`, `MarketReadinessView`, `OperatorReadinessAssessment`, `compute_operator_readiness`.
- `opportunities.py` — `PublishedOpportunityView`, `OpportunityOverview`.
- `alerts.py` — `OperatorAlert`, `detect_operator_alerts`.
- `explanation.py` — `OperatorExplanation`, `explain_opportunity`, `explain_decision`.
- `plan.py` — `DailyOperatorPlan`, `build_daily_operator_plan`.
- `summary.py` — `OperatorSummary`, `OperatorDigest`.
- `state.py` — `OperatorState`.
- `snapshot.py` — `OperatorSnapshot`, `build_operator_snapshot`.
- `session.py` — `OperatorSession`, `open_operator_session`.
- `timeline.py` — `OperatorTimeline`, `reconstruct_operator_snapshot_for_date`, `reconstruct_operator_timeline`.

### Explicitly out of scope (restated from the instruction, binding)

Execution, broker connectivity, order placement, autonomous trading. `operator_intelligence` never generates a trade idea and never overrides a risk/validation/allocation/decision-authorization outcome — it only consumes published outputs and presents them in operator-ready form.

## Consequences

1. **No new Postgres schema, role, or migration** — the first genuinely new top-level package in this arc to be schema-less by explicit instruction, rather than by the module's own scope happening to need no persistence.
2. **One new import-linter contract is still required** for any new top-level package to be governed at all — additive, not a modification of any existing contract, consistent with "remain within existing architecture and contracts."
3. **The Operator Readiness Engine is a fixed decision tree, never a weighted score** — "No subjective scoring" enforced structurally via a fixed severity ordering (`_worse`), not by convention.
4. **A newly-discovered, more severe variant of the Milestone 47 performance lesson** — `AllocationSet`'s own global-singleton, unbounded history made a naive historical-fallback scan take minutes; fixed by honestly reporting insufficient evidence rather than paying that cost, since no cheap point-in-time query exists in the consumed module's own public interface. A second, distinct cost (`rank_opportunities`'s own platform-wide scan, paid once per `build_real_governance_chain()` call) was fixed by consolidating each DB-dependent test file down to the minimum number of chain builds. A third, correctness-level bug (a global-singleton entity's module-level test fixture is unsafe *across* files, not just within one) was fixed by building every chain fresh and inline within the one test function that checks it.
5. **`OperatorTimeline`'s historical reconstruction is disclosed as bounded, not a full historical replay** — immutable facts (`outcome`/`reasoning`/scores) are exact for any date; `status` reflects each entity's current lifecycle position.
6. **`MarketReadinessView` never imports `marketdata`** — real feed freshness is a disclosed caller attestation; the one real signal is the platform's own last-recorded regime context.
7. **Every `OperatorExplanation` references concrete evidence ids and reuses each sibling's own already-persisted history entities** — no bespoke diff logic, no fabricated reasoning.
8. **Zero changes to any existing module**, including every consumed sibling (`capital_allocation`, `risk_governance`, `decision_authorization`, `edge_lifecycle`, `opportunity_ranking`, `validation_science`) and every existing import-linter contract.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 52 completion report. No commit is made until the user requests one.
