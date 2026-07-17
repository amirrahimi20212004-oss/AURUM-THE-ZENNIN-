relationship_discovery — the Relationship Discovery Engine foundation: discovers, validates, monitors, and scores statistically significant relationships between financial instruments (Milestone 27; ADR-0029; `docs/45`). Owns schema `relationship_discovery`. **Not a trading signal generator, not execution logic, not AI/ML.** It imports nothing beyond `common` — the same strictest-leaf import contract `feature_mining`/`research_scheduler` already have.

## Status (Milestone 27 — Relationship Discovery Engine foundation)

`relationship_discovery` is new this milestone.

- **`lifecycle.py`**: seven relationship types (`correlation`, `rolling_correlation`, `cointegration`, `lead_lag`, `relative_strength`, `spread`, `distance`); six statuses with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError`, mirroring `challenger.lifecycle`/`discovery.lifecycle`/`research_scheduler.vocabulary`. Deliberately one-directional — no `weakening`/`decayed` recovery path.
- **`models.py`, `db.py`**: `RelationshipRow` (insert-only) + `RelationshipEventRow` (append-only, `kind`-discriminated) + engine/session, mirrors every other module's shape.
- **`events.py`**: the low-level `record_event`/`list_events_for_relationship` primitives, plus the six named domain-event dataclasses the brief asked for (`RelationshipDiscovered`/`Validated`/`Activated`/`Weakened`/`Decayed`/`Retired`) as real, importable types.
- **`statistics.py`**: real, `Decimal`-only `pearson_correlation`/`spearman_correlation`/`rolling_correlation`/`lagged_correlation`/`zscore`/`zscore_series`/`spread_statistics`. `CointegrationTest`/`HalfLifeEstimator` are named **interfaces only** (zero concrete implementations), per the instruction's own "Interface" wording.
- **`scoring.py`**: `compute_strength_score`/`compute_stability_score`/`compute_confidence_score` — closed-form, relationship-type-agnostic. No ML, no AI, no randomness.
- **`validation.py`**: `validate_relationship_candidate` — one universal gate (minimum sample size RD-01, minimum `abs(metric_value)` RD-02), identical for every `RelationshipType`.
- **`repository.py`**: `Relationship` — the assembled read model (immutable row + every derived field resolved fresh from the event log at read time), mirroring `research_scheduler.ResearchJob`/`discovery.ResearchUnit`'s identical assembly pattern. Query functions: `list_by_asset`, `list_by_relationship_type`, `list_active_relationships`, `list_weakening_relationships`.
- **`discovery.py`**: `discover_relationship` — validate → score → register. If validation fails, nothing is persisted.
- **`monitoring.py`**: `revalidate_relationship` (repeat confirmation), `activate_relationship` (human/programmatic-identity-gated, mirrors `challenger.promote_challenger`), `evaluate_stability` (threshold-crossing weakening/decay), `retire_relationship`, `summarize_monitoring` (read-only snapshot: stability, drift, validation/failure counts).

**Future integration** (`docs/45` §7): a future Statistical Arbitrage Lab supplies real `CointegrationTest`/`HalfLifeEstimator` implementations and consumes `active` relationships as pairs-trading candidates; the Behavioural Finance Engine, Hypothesis Engine, Portfolio Intelligence (M24), and Research Scheduler (M26) are each named future consumers — none of this is wired up yet.

See the Milestone 27 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_RELATIONSHIP_DISCOVERY_DATABASE_URL` (defaults to the `aurum_relationship_discovery` role). `statistics.py`/`scoring.py`/`validation.py` are pure, in-memory functions — no database connection needed to use them directly.
