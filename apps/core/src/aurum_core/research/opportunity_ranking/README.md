research.opportunity_ranking — the Opportunity Ranking Engine: deterministic evaluation, weighted scoring, batch ranking, and immutable ranking-history preservation over already-governed research edges (Milestone 45; ADR-0047; `docs/63`). **Extends** `aurum_core.research` (Milestone 3) — a second subpackage alongside its own sibling `edge_lifecycle` (Milestone 44) — no new bounded context: same schema `research`, same role `aurum_research`, same import contract. **Not edge discovery, not trade execution, not capital allocation, not signal generation, not ML/AI/Bayesian ranking/reinforcement learning/optimisation algorithms.**

## Status (Milestone 45 — Opportunity Ranking Engine)

`research.opportunity_ranking` is new this milestone. `research.edge_lifecycle`'s own pre-existing files are extended by addition only (zero changes) — this module reads `edge_lifecycle`'s already-computed facts through its own public interface only.

- **Not a duplicate of `aurum_core.pipeline.ranking`** (Milestone 5) — the most literal naming collision this arc has produced (the exact phrase "Opportunity Ranking Engine" is that module's own self-description too). That engine is a live, single-cycle, in-memory decision function over trade setups, using an explicitly-unweighted lexicographic tie-break chain and persisting nothing; this module persists every ranking as an immutable snapshot using an explicitly-required deterministic **weighted** composite score. No import path either direction — see ADR-0047 Context.
- **Ranks edges, not analyses** — an `Opportunity` is a single, immutable, point-in-time judgement of one already-governed `Edge`'s (Milestone 44) current worth, referencing exactly one edge. An edge can outlive dozens of opportunities.
- **Four entities**: `Opportunity` (lifecycle-bearing, five states), `OpportunityScore` (immutable, exactly one per opportunity), `OpportunityRanking` (immutable, one row per opportunity per ranking pass it was included in), `OpportunityRankingHistory` (immutable, denormalized rank/score deltas, written from an opportunity's second ranking pass onward).
- **Five-state lifecycle**, `archived` reachable from every non-terminal status via one universal `archive_opportunity()` — mirrors `edge_lifecycle.retire_edge`'s identical precedent. `evaluated → superseded` is a legal direct skip (a still-unranked opportunity is immediately superseded if a newer sibling evaluation for the same edge arrives first).
- **All five event kinds are named directly by the instruction** — `OpportunityCreated`, `OpportunityEvaluated`, `OpportunityRanked`, `OpportunitySuperseded`, `OpportunityArchived` — no ADR invention needed.
- **Six of seven ranking inputs are read directly from `edge_lifecycle`'s own already-computed facts** (`EdgeHealth.health_score`/`.confidence`/`.stability`, plus saturating formulas over `EdgeEvidence` count, validation frequency, and edge age) — a deliberate departure from `edge_lifecycle`'s own "caller-supplied, never computed" convention, justified because this data already exists rather than being newly derived. The seventh, Regime Compatibility, stays caller-supplied (`current_regime_classification`) since no live "current market regime" query exists anywhere in this platform.
- **Every ranking input is stored in an open, JSONB-backed `components`/`weights` map, never fixed columns** — genuinely satisfies "must support future inputs without schema modification": adding an eighth input needs one new weight key plus one `additional_components` value, zero migration.
- **`lifecycle.py`**: `OpportunityStatus` (five-value `Literal`), `OpportunityEventKind` (five-value `Literal`), `_OPPORTUNITY_TRANSITIONS`, `assert_legal_opportunity_transition`.
- **`models.py`** reuses `research.models.Base` directly — `OpportunityRow`/`OpportunityEventRow`/`OpportunityScoreRow`/`OpportunityRankingRow`/`OpportunityRankingHistoryRow`, all insert-only.
- **`events.py`**: `record_event`/`list_events_for_opportunity` (reusing `research.db.session_scope` directly), plus all five event dataclasses.
- **`repository.py`**: `Opportunity`/`OpportunityScore`/`OpportunityRanking`/`OpportunityRankingHistory`/`OpportunityLifecycleEvent` assembly (same monotonic status-index technique as Milestone 40-44), plus queries by edge/regime/confidence, ranking snapshots, and ranking history.
- **`scoring.py`**: `OpportunityRankingParameters` (open, JSONB-shaped `weights` dict) plus the four independently-owned saturating/compatibility formulas.
- **`opportunities.py`**: `register_opportunity` — the sole creation entry point, reaching only `pending`.
- **`evaluation.py`**: `evaluate_opportunity` — the sole scoring write operation, integrating `edge_lifecycle`, computing the weighted composite score, and handling per-edge supersession.
- **`ranking_pass.py`**: `archive_opportunity` (universal escape hatch) plus `rank_opportunities` — the sole batch ranking write operation.
- **`monitoring.py`**: highest/lowest ranked, largest score changes, average score, opportunity/confidence/regime distributions, ranking stability.

See ADR-0047 and `docs/63-opportunity-ranking-engine.md` for the full design record.

### Local setup

No new environment variable — reuses `AURUM_RESEARCH_DATABASE_URL` (Milestone 3) directly, since this is the same schema/role as its own sibling `edge_lifecycle`.
