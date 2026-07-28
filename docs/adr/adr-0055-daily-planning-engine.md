# ADR-0055 — Daily Planning Engine (Milestone 53)

| Field | Value |
|---|---|
| ADR ID | ADR-0055 |
| Status | **Approved** |
| Date | 2026-07-27 |
| Amends | `docs/03-system-architecture.md` §2/§3 (new `operator` schema/role row); `docs/41-self-improving-research-operating-system.md` §11 (M53 marked built) |
| Creates | `docs/71-daily-planning-engine.md`; `aurum_core.operator.daily_planning` (new subpackage under the existing `aurum_core.operator` top-level package, ADR-0054); schema `operator`, role `aurum_operator`, migration `0054` (the first schema/role/migration this top-level package has ever needed) |
| Concerns | Milestone 53, exactly the scope the instruction approved — no research generation, no research validation, no trade activation, read-only over already-approved outputs |

## Context

**The Daily Planning Engine transforms validated evidence into a clear, operator-ready daily plan — it does not generate research, does not validate research, and does not activate trades.** The instruction's own five framing questions ("What should I focus on today? Which opportunities deserve attention? Which markets should be ignored? What events matter today? What could invalidate today's plan?") are the load-bearing constraint behind every decision below: this milestone consumes already-governed facts from Research, Validation Science, Risk, Portfolio, Decision Authorisation, and Operator Intelligence, and presents them as a single source of truth, never forming a new opinion.

**A genuine new bounded context this time, unlike Milestone 52.** The instruction explicitly names `Migration 0055` and calls `aurum_core.operator.daily_planning` "a new bounded context" — unlike ADR-0054's own explicit prohibition, this milestone's own domain objects (`DailyPlan`/`DailyPlanVersion`/`WatchlistEntry`/`DailyPlanningEvidence`, a five-state lifecycle, a Comparison Engine that must diff *real* consecutive plans, and Historical Audit Support) genuinely need durable persistence — a live-only, recomputed-every-time design (`operator_intelligence`'s own precedent) cannot support comparing yesterday's plan against today's after the process restarts. Resolved by creating a real schema `operator` and role `aurum_operator` — the *first* persisted subpackage under the `aurum_core.operator` top-level package, shared with (but not reused from) its schema-less sibling `operator_intelligence`.

**Migration numbered `0054`, not the instruction's own `0055`.** Milestone 51 (`0053_validation_science_tables.py`) is the actual most recent migration; Milestone 52 (`operator_intelligence`) was deliberately schema-less by its own explicit instruction and consumed no migration slot, so the real next available number is `0054` — disclosed here rather than silently matching a now-inconsistent instruction number, the same renumbering discipline this project has applied to doc/ADR numbers before (e.g. `docs/33` when `docs/32` was already taken by an unrelated prior renumbering).

**`docs/71`, not the instruction's own `docs/70-project-vision.md`.** No such file exists — `docs/70` is already Milestone 52's own `operator-intelligence-framework.md`. Filed as `docs/71-daily-planning-engine.md` (the next available sequential number), the same disclosed-renumbering precedent as the migration number above.

**No new import-linter contract was needed.** Milestone 52's own `"operator may not directly import anything beyond common/research/portfolio"` contract already has `source_modules = ["aurum_core.operator"]` — this already covers `daily_planning` as a subpackage of the same top-level root, and its own forbidden-modules list already excludes exactly what `daily_planning` needs to stay clear of. Importing its sibling `operator_intelligence` is not "beyond" the contract's own root, so no exception was needed either.

**Schema/role named `operator`, not `daily_planning` — matching the *top-level package*, not the *subpackage*, mirroring `portfolio`'s/`research`'s own established convention.** `capital_allocation`/`risk_governance`/`decision_authorization` all share one `portfolio` schema/role rather than each minting its own; `daily_planning` follows the identical pattern, sharing schema `operator`/role `aurum_operator` with any future `operator.*` subpackage that also needs persistence.

**Reuse, don't duplicate, applied at the widest scope this arc has used it.** Rather than re-deriving Research/Validation/Risk/Portfolio/Decision facts a second time (which `operator_intelligence.gather_operator_facts` already does), `daily_planning.facts.gather_daily_planning_facts` calls `operator_intelligence.build_operator_snapshot(as_of=...)` **once** and reuses the entire `OperatorSnapshot` wholesale — this subpackage never imports `aurum_core.research.*`/`aurum_core.portfolio.*` directly at all, proven by a dedicated structural test. `daily_planning` sits *above* `operator_intelligence` in the consumption stack, exactly as the instruction's own "may consume: Research, Validation Science, Risk, Portfolio, Decision Authorisation, Operator Intelligence" list implies.

**Four persisted entities cover the instruction's own sixteen named "Core Domain Objects."** `DailyPlanVersion` (the one immutable, lifecycle-bearing row per plan generation), `WatchlistEntry` (one row per opportunity per plan version, needed so the Comparison Engine can diff two *real* historical rows, never a freshly-recomputed and potentially-drifted fact), `DailyPlanningEvidence` (the provenance record every explanation and every watchlist claim traces back to), and `DailyPlanEvent` (the generic, `kind`-discriminated audit log). Every other named object (`DailyPlan`, `DailyPlanningSession`/`Snapshot`/`Summary`/`Timeline`, `Watchlist`, `PriorityAssessment`, `ScenarioAssessment`, `MacroAgenda`, `RiskOutlook`, `PortfolioSummary`, `OperatorChecklist`) is a computed, frozen value object assembled fresh at read time, never a fifth table — mirrors `operator_intelligence`'s own "named entity != persisted row" precedent one layer down, now proven to hold even in a genuinely-persisted sibling subpackage.

**`DailyPlan`/`DailyPlanVersion` are the instruction's own literal pair — resolved as a computed-aggregate/persisted-row split.** `DailyPlanVersion` is the immutable persisted row (`repository.py`); `DailyPlan` (`snapshot.py`) is the full computed aggregate bundling that row together with the real, persisted `Watchlist` plus freshly-recomputed `ScenarioAssessment`s/`MacroAgenda`/`RiskOutlook`/`PortfolioSummary`/`OperatorChecklist`/`ExecutiveSummary` — mirrors `capital_allocation`'s own `AllocationSet`(persisted)/`AllocationSnapshot`(computed aggregate) split (ADR-0050 precedent), one layer up.

**The Opportunity Prioritisation Engine is rule-based and reproducible, never weighted scoring — enforced structurally, not by convention.** Every named input (Research quality, Validation outcome, Risk limits, Evidence completeness, Macro relevance, Time sensitivity, Current market regime) is first mapped to a small, fixed ordinal tier, never a continuous score; the final ranking is a plain lexicographic comparison of fixed-length tuples of these tiers (`PrioritySortKey`), exactly `sorted()`'s own stable, deterministic semantics. "Portfolio constraints"/"Decision authorisation" are deliberately *not* tuple components — both are already-published, allocation-set-wide facts (identical for every opportunity in one plan), so they gate the plan's own `overall_readiness`/`portfolio_readiness` fields, never differentiate one opportunity's priority from another's. Deliberately distinct from `decision_authorization.scoring`'s/`risk_governance.scoring`'s own weighted-composite precedent, and a direct extension of `operator_intelligence.readiness`'s own "`_worse`, never averaged" discipline (ADR-0054 Context) into a genuine multi-item *ranking*.

**Genuinely unavailable facts, caller-supplied, never fabricated — mirroring `OperatorEvidenceInput`'s own established precedent, widened.** This platform has no economic-calendar/news-event integration anywhere (`MacroEvent`, all fields caller-supplied), no directional (long/short) field on any `Opportunity`/`Edge` (`opportunity_directions`), and `capital_allocation.OpportunityClassification`'s own `asset_class`/`instrument` fields are per-allocation-cycle caller input, not a persisted platform fact this module can read back — so an opportunity's own "Asset" label and "Trigger Zone" are also caller-supplied, every unset entry defaulting to `"unclassified"`/`None` respectively, never guessed.

**Historical Audit Support is genuinely more complete here than `operator_intelligence.OperatorTimeline`'s own disclosed limitation, since this subpackage persists real events.** `DailyPlanningTimeline` reconstructs every event (`DailyPlanCreated`/`Generated`/`Published`/`Superseded`/`Archived`/`Acknowledged`, plus two informational kinds) from the real, immutable `DailyPlanEvent` log — no disclosed simplification is needed, unlike ADR-0054's own "status reflects current lifecycle position, not a full replay" caveat, because `daily_planning` (unlike `operator_intelligence`) owns its own event-sourced history rather than reading a snapshot of someone else's.

**Operator acknowledgement is deliberately not a sixth lifecycle status.** The instruction lists "Operator acknowledgement" under the Timeline's own audit requirements, not under the five-state Plan Lifecycle diagram (`DRAFT → GENERATED → PUBLISHED → SUPERSEDED → ARCHIVED`, a linear chain with one legal forward skip, `generated → superseded`, never a fork like `RiskReview`'s/`Decision`'s own genuinely-branching precedent) — mirrors `ValidationStudy`'s own "outcome fixed, `expired` is a status but a violation/condition is not" precedent (ADR-0053 Context): acknowledging a plan is a fact an operator recorded, not a governance transition, tracked purely as an event.

**A real, pre-existing, intermittent flake in `capital_allocation.register_allocation_set` was observed twice during this milestone's own verification, in code this milestone never touched.** `NoEligibleOpportunitiesError` fired once in a standalone smoke script and once inside a real pytest run, both times immediately following a fresh `build_real_governance_chain()` call that had never failed before or since — retrying the identical call succeeded both times. Not reproduced a third time across dozens of subsequent chain builds in this milestone's own verification; disclosed here as an observed, rare, apparently-transient timing sensitivity in already-shipped Milestone 45/48 code, not something this milestone modified or attempted to fix (out of scope without being asked, mirroring the established `[[aurum-test-isolation-pattern]]` "known latent instance, not yet fixed" precedent).

**A genuine test-design lesson, extending the `[[aurum-test-isolation-pattern]]` global-singleton discipline to a brand-new entity.** `DailyPlanVersion.version` is a real, ever-growing global-singleton counter against the shared, persistent test database — `generate_daily_plan`'s own auto-assigned `version` can never genuinely be `1` in this environment (many prior versions already exist from other test runs), so a test asserting "no prior plan exists" cannot rely on the real entry point at all. Fixed by constructing a synthetic first plan directly via the low-level repository primitives with an explicit `version=1`, exercising `comparison.compare_daily_plans`'s own "no prior plan" branch reliably without depending on the real version history ever being empty.

## Decision

### Module and import contract (new subpackage, genuinely persisted)

`aurum_core.operator.daily_planning` — a new subpackage under the existing `aurum_core.operator` top-level package. Schema `operator`, role `aurum_operator`, migration `0054` (four tables: `daily_plan_versions`, `daily_plan_events`, `watchlist_entries`, `daily_planning_evidence`). No new import-linter contract — the existing Milestone 52 contract already covers it.

### Consumed sources (read-only, through each one's own public interface only)

- `aurum_core.operator.operator_intelligence` — the sole direct dependency; every Research/Validation/Risk/Portfolio/Decision fact is reached exclusively through its own already-computed `OperatorSnapshot`.

### Module split

- `facts.py` — `DailyPlanningEvidenceInput`, `MacroEvent`, `DailyPlanningFacts`, `gather_daily_planning_facts`.
- `priority.py` — `PriorityAssessment`, `compute_priority_assessments` (the Opportunity Prioritisation Engine).
- `watchlist.py` — `WatchlistEntryDraft`, `Watchlist`, `build_watchlist_entry_drafts`, `build_watchlist`.
- `scenarios.py` — `ScenarioAssessment`, `build_scenario_assessments` (five fixed scenario types).
- `read_models.py` — `MacroAgenda`, `RiskOutlook`, `PortfolioSummary`, `OperatorChecklist`.
- `summary.py` — `ExecutiveSummary`, `DailyPlanningSummary`.
- `lifecycle.py` — `DailyPlanStatus`, `DailyPlanEventKind`, transition legality, status resolution.
- `models.py`/`repository.py`/`events.py` — the four persisted tables and every insert/get/list primitive.
- `generation.py` — `generate_daily_plan`, the sole creation entry point.
- `lifecycle_ops.py` — `publish_daily_plan`/`supersede_daily_plan`/`archive_daily_plan`/`acknowledge_daily_plan`.
- `comparison.py` — `compare_daily_plans`.
- `explanation.py` — `DailyPlanningExplanation` (six fixed questions).
- `snapshot.py` — `DailyPlan`, `build_daily_plan`.
- `session.py` — `DailyPlanningSession`, `open_daily_planning_session`.
- `timeline.py` — `DailyPlanningTimeline`, `reconstruct_daily_planning_timeline`, `list_daily_plan_history_for_date_range`.
- `monitoring.py` — platform-wide aggregate statistics.

### Explicitly out of scope (restated from the instruction, binding)

Research generation, research validation, trade activation. `daily_planning` never generates a trade idea, never overrides a risk/validation/allocation/decision-authorization outcome — it only consumes published outputs (through `operator_intelligence`) and presents them in a daily, operator-ready plan.

## Consequences

1. **A genuine new schema, role, and migration** — the first persisted subpackage this arc's `aurum_core.operator` top-level package has ever needed, deliberately distinct from `operator_intelligence`'s own schema-less design (ADR-0054), because this milestone's own domain (durable comparison across days, a real audit trail) cannot be satisfied by live recomputation alone.
2. **No new import-linter contract required** — the existing Milestone 52 contract's own `source_modules = ["aurum_core.operator"]` already governs this subpackage.
3. **Every upstream fact is reached exclusively through `operator_intelligence.OperatorSnapshot`** — `daily_planning` never imports `aurum_core.research.*`/`aurum_core.portfolio.*` directly, proven by a dedicated structural test, the widest application of "reuse, don't duplicate" this arc has used.
4. **The Opportunity Prioritisation Engine is a fixed lexicographic tuple comparison, never a weighted score** — "rule-based and reproducible" enforced structurally, not by convention.
5. **`DailyPlanningTimeline` is a genuinely complete audit reconstruction, not a disclosed simplification** — unlike `OperatorTimeline`'s own bounded limitation one layer down, since this subpackage owns its own real, persisted event log.
6. **A real, pre-existing, intermittent flake in `capital_allocation.register_allocation_set`** was observed twice and disclosed, not fixed — out of scope for this milestone, mirroring the established "known latent instance" precedent.
7. **A new global-singleton test-isolation lesson**: `DailyPlanVersion.version` can never genuinely be `1` against the shared, persistent test database — the "no prior plan" branch of `compare_daily_plans` is tested via a synthetic low-level insert, not the real entry point.
8. **Zero changes to any existing module**, including `operator_intelligence` itself (Milestone 52) and every module it in turn consumes.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 53 completion report. No commit is made until the user requests one.
