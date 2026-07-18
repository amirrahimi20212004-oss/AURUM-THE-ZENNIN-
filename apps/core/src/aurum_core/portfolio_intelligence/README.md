portfolio_intelligence — the Portfolio Intelligence foundation: a deterministic `Portfolio` registry, positions, and reviewable recommendation records (Milestone 37; ADR-0039; `docs/55`). Owns schema `portfolio_intelligence`. **Not portfolio optimisation, not mean-variance optimisation, not Kelly Criterion, not risk calculation, not statistical analysis, not AI, not trading execution.** It imports nothing beyond `common` — the same strictest-leaf import contract every module since `research_scheduler` already has.

## Status (Milestone 37 — Portfolio Intelligence foundation)

`portfolio_intelligence` is new this milestone.

- **Not a duplicate of `aurum_core.portfolio`** (Milestone 24, which shares this milestone's own "Portfolio Intelligence foundation" name in `docs/41` §11) — that module manages one implicit, whole-of-platform research portfolio with real computed allocation/budgeting/exposure/correlation/concentration/health/stress/performance analytics. This module manages multiple, independently named `Portfolio` entities holding caller-supplied positions and reviewable recommendation records, computing nothing. See ADR-0039 Context for the full disambiguation.
- **Three entities**: `Portfolio` (lifecycle-bearing, five states) plus `PortfolioPosition` and `PortfolioRecommendation`.
- **`PortfolioPosition` and `PortfolioRecommendation` both derive genuine point-in-time status from the parent portfolio's own shared event log** — the second consecutive milestone with this pattern for a secondary entity, after `research_orchestrator.WorkflowStep` (M36); this milestone extends it to *two* secondary entities at once.
- **A cross-entity extension of `strategy_evolution.REVISED`'s dual-role event pattern** resolves two genuine gaps in the Portfolio lifecycle without any additive event kind: `RecommendationGenerated` advances the parent portfolio `active` → `under_review` on its first firing while active; `RecommendationAccepted` advances `under_review` → `approved` on its first firing while under review. Both derivations live entirely in `repository.assemble_portfolio` — no explicit portfolio-transition assertion is made in `recommendations.py`/`monitoring.py` for either.
- **`PortfolioArchived` sweeps every recommendation under that portfolio to `archived`**, regardless of prior status, but never sweeps positions — a disclosed asymmetry: positions are historical facts, recommendations become moot once their portfolio is archived.
- **`lifecycle.py`**: three closed `Literal` vocabularies (`PortfolioStatus`, `PositionStatus`, `RecommendationStatus`) each with an explicit legal-transitions table and a shared `LifecycleError`. `archived` (Portfolio) reachable from every non-terminal status via the same single `archive_portfolio()`.
- **Only `accept_recommendation` is identity-gated** (`accepted_by`) — the sole human-verdict-shaped operation this milestone, restoring the identity-gating precedent `research_orchestrator` (M36) was the first to disclose an absence of.
- **`models.py`, `db.py`**: `PortfolioRow` (insert-only) + `PortfolioEventRow` (append-only, `kind`-discriminated, shared by portfolio-, position-, and recommendation-level events) + `PortfolioPositionRow`/`PortfolioRecommendationRow` (insert-only identity rows) + engine/session.
- **`events.py`**: the low-level `record_event`/`list_events_for_portfolio` primitives, plus the nine named domain-event dataclasses.
- **`repository.py`**: `Portfolio`/`PortfolioPosition`/`PortfolioRecommendation` — the assembled read models. Query functions: `list_by_status`, `list_active_portfolios`, `list_archived_portfolios`, `list_positions_by_portfolio`, `list_recommendations_by_portfolio`, `list_recommendations_by_status`, `list_recommendations_by_strategy`, `list_recommendations_by_alpha_candidate`, `list_outstanding_reviews`.
- **`portfolios.py`**: `create_portfolio` (reaches only `created` — always registers, no gate).
- **`positions.py`**: `add_position` (validates `portfolio_id` exists and `position_direction` is `long`/`short`; legal unless the portfolio is already archived), `remove_position` (`active` → `removed`).
- **`recommendations.py`**: `generate_recommendation` (requires at least one of `alpha_candidate_id`/`strategy_id`; legal only when the portfolio is `active`/`under_review`/`approved`).
- **`monitoring.py`**: `activate_portfolio`, `archive_portfolio` (requires a `reason`), `review_recommendation`, `accept_recommendation` (identity-gated, requires `accepted_by`), `reject_recommendation` (requires a `reason`), `summarize_monitoring`.

**Future integration** (`docs/55` §8): `aurum_core.portfolio` (a possible future bridge feeding accepted recommendations into its real allocation/budgeting machinery), the seven `KNOWN_REFERENCE_KINDS` modules (`alpha_discovery`/`strategy_evolution`/`research_registry`/`market_universe`/`behavioural_finance`/`validation_evidence_engine`/`monte_carlo_scenario_engine`), and a future Decision Engine are each named future consumers/integrations — none of this is wired up yet.

See the Milestone 37 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_PORTFOLIO_INTELLIGENCE_DATABASE_URL` (defaults to the `aurum_portfolio_intelligence` role). `lifecycle.py`/`classification.py` are pure, in-memory — no database connection needed to use either directly.
