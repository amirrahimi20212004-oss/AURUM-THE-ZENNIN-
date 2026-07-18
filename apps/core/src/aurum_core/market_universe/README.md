market_universe — the Market Universe & Cross-Market Intelligence foundation: the authoritative source of market metadata and cross-market relationships used by future research modules (Milestone 32; ADR-0034; `docs/50`). Owns schema `market_universe`. **Not a correlation/cointegration engine, not statistical modelling, not strategy generation, not trading logic, not AI.** It imports nothing beyond `common` — the same strictest-leaf import contract `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance` already have.

## Status (Milestone 32 — Market Universe & Cross-Market Intelligence foundation)

`market_universe` is new this milestone.

- **Two entities, one bounded context**: `Market` (a metadata registry) and `Relationship` (a catalog anchored to two markets), mirrors `monte_carlo_scenario_engine`'s own two-entity split.
- **`Relationship` is a deliberately separate entity from `relationship_discovery.Relationship`**: same six-state decay lifecycle shape, but this module performs no correlation/cointegration calculation and no strength/sample-size gate — every score (`confidence_score`, `stability_score`, `half_life`) is an opaque, caller-supplied `Decimal`. See ADR-0034 Context for the full disclosure, including why this is also not a duplicate of `marketdata.instrument_registry` (a separate, data-import-facing metadata registry).
- **`lifecycle.py`**: `RelationshipStatus` (6 values, closed `Literal`) with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError`, mirrors `relationship_discovery.lifecycle` exactly (`discovered`→`validated`→`active`→`weakening`→`decayed`→`retired`, one-directional, no recovery path). `MarketStatus` (4 values, closed) has no transition operation this milestone — set once at registration, event-sourced for forward compatibility only.
- **`relationship_type` and evidence `kind` are both open, unvalidated `str`s** — a disclosed divergence from `relationship_discovery`'s closed seven-value type vocabulary and `behavioural_finance`'s closed six-kind evidence vocabulary respectively, each justified by this instruction's own wording ("including...", "Future modules").
- **`validation.py`**: pure range-check guards (`validate_confidence_score`, `validate_stability_score`, `validate_half_life`) — not statistical models, just input-domain validation.
- **`models.py`, `db.py`**: `MarketRow`/`MarketEventRow` + `RelationshipRow`/`RelationshipEventRow` (all insert-only/append-only) + engine/session, mirrors every other module's shape.
- **`events.py`**: low-level `record_market_event`/`record_relationship_event` primitives, plus the nine named domain-event dataclasses the instruction asked for — zero additive kinds needed (a second consecutive milestone after `behavioural_finance`).
- **`evidence.py`**: `attach_evidence` — appends `EvidenceReference` pointers (open `kind` + `reference_id` + optional description) to a Relationship's event log. Store references only, never evaluate.
- **`repository.py`**: `Market`/`Relationship` — the assembled read models. Query functions: `list_markets_by_asset_class`, `list_markets_by_exchange`, `list_markets_by_currency`, `list_by_market`, `list_by_relationship_type`, `list_by_status`, `list_by_min_confidence`, `list_relationships_by_asset_class`, `list_nearing_decay`, `list_recently_validated`.
- **`markets.py`**: `register_market` (reaches the only Market state that exists — always registers, no gate; duplicate protection covers both `market_id` and `symbol`).
- **`discovery.py`**: `discover_relationship` (reaches only `discovered`; validates both markets exist against this module's own repository — safe, intra-context referential integrity, not a cross-module dereference; no strength/sample-size gate).
- **`monitoring.py`**: `validate_relationship`, `review_relationship` (repeatable check-in), `activate_relationship` (identity-gated), `weaken_relationship`/`decay_relationship` (caller-driven, no threshold logic), `retire_relationship`, `summarize_monitoring`.

**Future integration** (`docs/50` §8): Relationship Discovery Engine (M27, real statistical validation), Alpha Discovery (future), Hypothesis Engine (M28), Validation & Evidence Engine (M29), Monte Carlo & Scenario Engine (M30), Behavioural Finance Engine (M31), and a possible future reconciliation with `marketdata.instrument_registry` (M23) are each named future consumers — none of this is wired up yet.

See the Milestone 32 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_MARKET_UNIVERSE_DATABASE_URL` (defaults to the `aurum_market_universe` role). `lifecycle.py`/`validation.py` are pure, in-memory — no database connection needed to use either directly.
