# ADR-0039 — Portfolio Intelligence Foundation (Milestone 37)

| Field | Value |
|---|---|
| ADR ID | ADR-0039 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`portfolio_intelligence` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M37 marked built) |
| Creates | `docs/55-portfolio-intelligence.md`; `aurum_core.portfolio_intelligence` (new schema `portfolio_intelligence`, new role `aurum_portfolio_intelligence`) |
| Concerns | Milestone 37, exactly the scope the instruction approved — no portfolio optimisation, no mean-variance optimisation, no Kelly Criterion, no risk calculations, no statistical analysis, no AI, no trading execution |

## Context

**Why this is not a duplicate of `aurum_core.portfolio` (Milestone 24), despite the near-identical name.** `portfolio` already owns real, computed portfolio analytics: `allocation.py` (correlation-aware inverse-volatility allocation — a genuine algorithm), `budgeting.py`, `exposure.py`, `correlation.py`, `concentration.py`, `health.py`, `stress.py`, `performance.py`, and a `registry.py` that answers one specific question — *which strategies are admitted to the single, implicit, whole-of-platform research portfolio*. That registry has no `portfolio_id`; it is a strategy-admission ledger for one portfolio the entire codebase already means when it says "the portfolio."

`portfolio_intelligence` answers a different question: it manages *multiple, independently named* `Portfolio` entities (each with its own UUID, base currency, and position/recommendation history) and, more importantly, introduces a genuinely new concept neither `portfolio` nor any prior milestone has: a `PortfolioRecommendation` — a human-reviewable record tying an approved alpha candidate or promoted strategy to a specific portfolio's decision to act on it (or not). `PortfolioPosition.allocation_percentage` is a caller-supplied fact, never computed by any formula; `portfolio.allocation`'s real inverse-volatility algorithm is not imported and does not feed it. Neither module imports the other.

**Why portfolio management is separate from alpha discovery.** `alpha_discovery` tracks whether a signal is real and evidenced — a judgment independent of any specific portfolio's current composition, capacity, or existing correlated exposure. `portfolio_intelligence` tracks the separate, downstream, portfolio-specific decision of whether *this* portfolio should act on an already-approved signal — a decision that may differ across multiple portfolios referencing the identical `alpha_candidate_id` (one portfolio might accept a recommendation the same signal produces for another portfolio it rejects, because of that portfolio's own existing holdings). Keeping the two separate lets one alpha candidate or strategy inform many portfolios' recommendations without alpha discovery ever needing to know a portfolio exists.

**Why recommendations are immutable historical records.** `PortfolioRecommendationRow` is inserted once and never updated (docs/02 P-06) — the schema-owning role has no UPDATE/DELETE grant, so a rejected recommendation cannot be scrubbed from history. This extends the same "permanent institutional memory" reasoning `research_registry` (ADR-0035), `strategy_evolution` (ADR-0036), and `alpha_discovery` (ADR-0037) already established: a future reviewer can see a recommendation was already considered and declined (`list_recommendations_by_status("rejected")`) rather than re-litigating it.

**Why optimisation is excluded from this milestone, and future ownership of optimisation and capital allocation.** Unlike every prior "future ownership" disclosure in this arc (which named a system not yet built), the future owner here already exists: `aurum_core.portfolio` (Milestone 24) already implements real correlation-aware allocation, capital budgeting, and risk-profile integration (`with_assigned_capital_budget`). This milestone deliberately does not import or wire into it — `allocation_percentage`, `confidence`, and `priority` are all opaque, caller-supplied values here, never computed. A future milestone would need to explicitly scope the bridge between this module's recommendation-tracking and `portfolio`'s own real allocation computation; that bridge is not built now.

**References are the two named opaque fields already on `PortfolioRecommendation`, not a new attachment mechanism.** Unlike `hypothesis_engine` through `alpha_discovery`, this instruction names no dedicated "attach reference" operation, event, or entity — no `ReferenceAttached` event exists in the nine named events, and no separate repository is named for it. `alpha_candidate_id` and `strategy_id` *are* the opaque references this section describes; `KNOWN_REFERENCE_KINDS` (seven values: `alpha_discovery`, `strategy_evolution`, `research_registry`, `market_universe`, `behavioural_finance`, `validation_evidence_engine`, `monte_carlo_scenario_engine` — a curated list, deliberately narrower than `alpha_discovery`'s own eight known evidence kinds, omitting `relationship_discovery`/`hypothesis_engine`) is published for documentation only. No generic multi-kind reference-attachment API is built this milestone — a disclosed, narrower scope than the evidence mechanisms in M28–M35.

**`PortfolioPosition` derives status from the parent portfolio's shared event log — the second consecutive milestone with this pattern.** Extending `research_orchestrator.WorkflowStep` (ADR-0038 Consequences item 2), `PositionAdded`/`PositionRemoved` are recorded on the *portfolio's* own event log (carrying the target `position_id` in their payload); `assemble_position` filters that shared log. `PositionStatus` is a closed, two-value vocabulary (`active`/`removed`) matching the only two position events named — no intermediate states exist.

**A cross-entity dual-role event design resolves two genuine gaps in the Portfolio lifecycle, without any additive event kind.** The instruction's own Portfolio lifecycle diagram (`created → active → under_review → approved → archived`) names no operation or event reaching `under_review` or `approved` — of the nine named events, only `PortfolioCreated`/`PortfolioActivated`/`PortfolioArchived` map directly onto three of the five Portfolio statuses, and the Repositories section's own nine operations (`Create`, `Activate`, `Add position`, `Remove position`, `Generate recommendation`, `Review recommendation`, `Accept recommendation`, `Reject recommendation`, `Archive portfolio`) likewise name no "submit portfolio for review" or "approve portfolio" action. This ADR resolves both gaps the same way `strategy_evolution.REVISED` (ADR-0036) resolved its own single gap, extended here across *two entities* for the first time: `RecommendationGenerated`, when the parent portfolio's current status is `active`, also advances the portfolio to `under_review`; `RecommendationAccepted`, when the parent portfolio's current status is `under_review`, also advances it to `approved`. Both are read-time derivations in `assemble_portfolio`, not separate portfolio-level events — a portfolio only matures once its recommendations do, which is a deliberate, thematically apt reading for a module whose entire purpose is tracking recommendations. No other operation reaches either status, so no shared-target-status ambiguity is introduced (the `research_scheduler.retry()` bug class, ADR-0028).

**`PortfolioRecommendation`'s own terminal `archived` status is reached by the parent portfolio's `PortfolioArchived` event, not a separate per-recommendation archive operation.** The instruction names no "archive recommendation" operation (only "Archive portfolio"), and no event kind is available for one without colliding with the portfolio-scoped `PortfolioArchived` semantically. `assemble_recommendation` treats a `PortfolioArchived` event on the shared log as archiving every recommendation under that portfolio, regardless of each recommendation's own prior status — an unactioned or already-decided recommendation for an archived portfolio is moot. This is a disclosed asymmetry with `PortfolioPosition`, which is *not* swept on archival: a position is a historical fact about what the portfolio held and remains true regardless of the portfolio's own archival, while a recommendation is an actionable item whose relevance ends when its portfolio does.

**Zero additive event kinds were needed — the eighth consecutive milestone with this property**, via the cross-entity dual-role design and the archival-sweep resolution above, extending `strategy_evolution`'s single-entity dual-role precedent (ADR-0036) to a cross-entity one for the first time.

**Only `accept_recommendation` is identity-gated (`accepted_by`)**, mirroring the unbroken "only the positive verdict is identity-gated" precedent (`challenger.promote_challenger` through `research_orchestrator`'s own disclosed absence, restored here since this milestone does have a genuine positive-verdict operation, unlike M36).

## Decision

### Module, schema, and import contract

Add `aurum_core.portfolio_intelligence` — new schema `portfolio_intelligence`, new least-privilege role `aurum_portfolio_intelligence` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract every module since `research_scheduler` already has.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `portfolios` — one immutable row per portfolio: `portfolio_id`, `name`, `base_currency`, `notes` (nullable), `created_at`. Never updated. `status` is not a column — resolved from `portfolio_events`, including the cross-entity derivations above.
- `portfolio_events` — a generic, append-only, `kind`-discriminated log, shared by portfolio-, position-, and recommendation-level events.
- `portfolio_positions` — one immutable identity row per position: `position_id`, `portfolio_id` (validated to exist), `asset_symbol`, `position_direction` (closed `long`/`short`), `allocation_percentage`, `created_at`. `status` is not a column — resolved from `portfolio_events`, filtered by `position_id`.
- `portfolio_recommendations` — one immutable identity row per recommendation: `recommendation_id`, `portfolio_id` (validated to exist), `alpha_candidate_id` (nullable, opaque), `strategy_id` (nullable, opaque), `confidence`, `recommendation_type`, `priority`, `notes` (nullable), `created_at`. `status` is not a column — resolved from `portfolio_events` (own kind-matches plus the portfolio-archival sweep).

### Lifecycle

```
# Portfolio
created       -> {active, archived}
active        -> {under_review, archived}   # under_review reached only via the first RecommendationGenerated while active
under_review  -> {approved, archived}        # approved reached only via the first RecommendationAccepted while under_review
approved      -> {archived}
archived      -> {}                          # terminal

# Position
active   -> {removed}
removed  -> {}                               # terminal

# Recommendation
generated -> {reviewed, archived}            # archived reached only via the parent portfolio's own PortfolioArchived
reviewed  -> {accepted, rejected, archived}
accepted  -> {archived}
rejected  -> {archived}
archived  -> {}                              # terminal
```

`archived` (Portfolio) reachable from every non-terminal status via the same single `archive_portfolio()` — the seventh consecutive milestone reading its own brief's lifecycle diagram as the happy path, not an exhaustive enumeration. Nine event kinds, all named by the instruction itself, zero additive kinds needed.

### Module split (mirrors every prior module in this arc)

`portfolios.py` reaches only the first status (`create_portfolio` → `created`, always registers, no gate). `positions.py` owns `add_position` (reaches `active`; legal any status but `archived`) and `remove_position` (`active` → `removed`). `recommendations.py` owns `generate_recommendation` (reaches `generated`; legal only from `active`/`under_review`/`approved`; requires at least one of `alpha_candidate_id`/`strategy_id`). `monitoring.py` owns every remaining transition (`activate_portfolio`, `archive_portfolio`, `review_recommendation`, `accept_recommendation`, `reject_recommendation`) and read-only summaries.

### Explicitly out of scope (restated from the instruction, binding)

Portfolio optimisation, mean-variance optimisation, Kelly Criterion, risk calculations, statistical analysis, AI, trading execution.

## Consequences

1. **No additive event kind was needed — the eighth consecutive milestone with this property** — via a cross-entity dual-role design (Consequences of `strategy_evolution`'s single-entity precedent, extended across entities for the first time).
2. **Portfolio's `under_review`/`approved` statuses are reached only as a side effect of recommendation-level events**, not by any directly-callable portfolio-level operation — a deliberate reading that a portfolio's own maturity tracks its recommendations' collective progress.
3. **`PortfolioRecommendation`'s `archived` status is reached only via the parent portfolio's own archival**, sweeping every recommendation regardless of prior status; `PortfolioPosition` is deliberately *not* swept, since a position remains a true historical fact independent of the portfolio's own archival.
4. **No generic reference-attachment mechanism was built** — `alpha_candidate_id`/`strategy_id` are the two opaque references this milestone names; `KNOWN_REFERENCE_KINDS` is documentation only.
5. **Only `accept_recommendation` requires a non-empty identity (`accepted_by`)** — `review_recommendation`/`reject_recommendation`/`activate_portfolio`/`archive_portfolio` do not.
6. **`portfolio_id` is validated to exist for both positions and recommendations (intra-context)**; `alpha_candidate_id`/`strategy_id` are never dereferenced (cross-module).
7. **Zero changes to any existing module.** `portfolio_intelligence` imports only `common`; no existing module imports it back — including `aurum_core.portfolio`, despite the naming proximity disclosed above.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 37 completion report. No commit is made until the user requests one.
