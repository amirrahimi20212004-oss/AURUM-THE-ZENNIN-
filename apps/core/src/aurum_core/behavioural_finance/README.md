behavioural_finance — the Behavioural Finance Engine foundation: identifies, records, and manages evidence of behavioural market phenomena as structured input for the Hypothesis Engine (Milestone 31; ADR-0033; `docs/49`). Owns schema `behavioural_finance`. **Not a trading signal generator, not execution logic, not AI/ML/LLM.** It imports nothing beyond `common` — the same strictest-leaf import contract `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine` already have.

## Status (Milestone 31 — Behavioural Finance Engine foundation)

`behavioural_finance` is new this milestone.

- **Naming note**: no existing module is named `behavioural_finance` or similar, so the bare name is kept — unlike `hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`, which each had to keep "Engine" in the name to avoid confusion with a genuinely pre-existing, conceptually-adjacent system. See ADR-0033 Context.
- **`lifecycle.py`**: `ObservationStatus` (5 values) is a closed `Literal`, with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError`, mirroring every prior module's lifecycle discipline. Review is required before a verdict — `observed` cannot reach `accepted`/`rejected` directly, mirroring `validation_evidence_engine`'s own `pending`→`running`→{`passed`,`failed`} shape. **A first for this arc**: no additive creation event was needed — `OBSERVED` is itself the instruction's own first named event.
- **`classification.py`**: `observation_type` (the behavioural category) is a deliberately **open** `str`, not a closed `Literal` — twelve known categories are published as `KNOWN_BEHAVIOURAL_CATEGORIES` for documentation only, never a validation gate. `market_regime` is likewise open, for a second, independent reason: `intelligence.RegimeEngine` already owns a real, closed regime vocabulary this common-only module has no import path to.
- **`models.py`, `db.py`**: `ObservationRow` (insert-only) + `ObservationEventRow` (append-only, `kind`-discriminated) + engine/session, mirrors every other module's shape.
- **`events.py`**: the low-level `record_event`/`list_events_for_observation` primitives, plus the five named domain-event dataclasses the brief asked for (`BehaviourObserved`/`Reviewed`/`Accepted`/`Rejected`/`Archived`) as real, importable types.
- **`evidence.py`**: `associate_evidence` — appends `EvidenceReference` pointers (kind + reference_id + optional description) to the event log. Six evidence kinds (extends `hypothesis_engine`'s five with `validation_record`). Store references only, never evaluate.
- **`repository.py`**: `Observation` — the assembled read model (immutable row + every derived field resolved fresh from the event log at read time), mirroring every prior module's identical assembly pattern. Query functions: `list_by_category`, `list_by_asset`, `list_by_status`, `list_by_market_regime`, `list_by_hypothesis`.
- **`observations.py`**: `register_observation` (reaches only `observed` — always registers, no gate).
- **`monitoring.py`**: `review_observation`, `accept_observation` (human/programmatic-identity-gated, mirrors `challenger.promote_challenger`), `reject_observation`, `archive_observation`, `summarize_monitoring`.

**Future integration** (`docs/49` §9): Relationship Discovery Engine (M27), Hypothesis Engine (M28, the primary consumer), Validation & Evidence Engine (M29), Knowledge Graph (M25), Research Scheduler (M26), and a future Decision Engine are each named future consumers — none of this is wired up yet.

See the Milestone 31 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_BEHAVIOURAL_FINANCE_DATABASE_URL` (defaults to the `aurum_behavioural_finance` role). `classification.py` is pure, in-memory — no database connection needed to use it directly.
