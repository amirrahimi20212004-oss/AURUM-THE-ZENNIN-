# ADR-0018 — Deterministic Edge Evidence Pipeline

| Field | Value |
|---|---|
| ADR ID | ADR-0018 |
| Status | **Approved** |
| Date | 2026-07-16 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §4 (Import Dependency Rules); `docs/31-edge-intelligence-and-probability-calibration.md` §3, §7 (new §8, §9) |
| Concerns | `aurum_core.edge` import boundary widening, new `edge.ingestion`/`edge.evidence` submodules, migration `0022`; Milestone 17 |

## Context

ADR-0017 (Milestone 16) built `aurum_core.edge` as a genuine leaf module: every `EdgeObservation` is recorded by an explicit, caller-supplied call to `record_edge_observation`, and that module's own docstring named, as a deliberate, disclosed follow-up decision, that nothing in this platform actually calls it automatically when a trade completes. Milestone 17's task brief asks for exactly that follow-up: "build the deterministic evidence pipeline that automatically feeds the Edge Engine from completed trade outcomes" — while explicitly prohibiting any change to trading strategy, risk decisions, execution behaviour, fills, probabilities, entry/exit logic, or regime classification. `edge`'s only responsibility remains collecting high-quality deterministic evidence.

**The central design tension**: "automatically feed the Edge Engine" versus "must not change execution behaviour." The two `execution` engines a completed trade can come from — `research.execution.ExecutionSimulator` and `paper.broker.PaperBroker` — are both foundational, heavily-tested, already-shipped components. The task brief's own instruction not to "silently change existing architecture" rules out editing either one to call out to `edge` on every trade close (a **push**): that would add a new side effect to two components this platform depends on for its own correctness guarantees, for the sake of a module that exists purely to observe.

**Resolution**: `edge` reaches *into* `research`/`paper`'s already-persisted, already-terminal records instead (a **pull**). `edge.ingestion.ingest_completed_research_trade`/`ingest_completed_paper_position` accept an already-constructed `TradeResult`/`ExperimentRecord` or `PaperClosedPosition`/`PaperSession` object and convert it into an `EdgeObservation`. Neither `research.execution.ExecutionSimulator` nor `paper.broker.PaperBroker` gains a single new line of code. A caller (a future scheduled job, a CLI command, a research script — not scoped by this ADR) is responsible for invoking `ingest_*` after a trade closes; wiring that invocation into the live trade-completion path itself remains the next, still-deferred decision.

**Shadow, checked directly, not assumed**: the task brief allows ingestion "only [from] observational records where architecturally appropriate." `shadow.events`/`shadow.runner` were read in full before writing any code. `shadow` never simulates a fill — ADR-0013's own core guarantee — and its only R-multiple-shaped field, `record_research_approval`'s `approved_r_multiple`, is a *planned* value recorded at decision time, never a *realised* outcome. There is no terminal trade state in `shadow` to observe. This ADR does not invent a partial or synthetic observation type to force a fit; `shadow` is excluded from ingestion, and `edge` does not gain an import path to it.

## Decision

Widen `aurum_core.edge`'s import permissions and add two new submodules, without touching `research.execution`, `paper.broker`, or any other module's own logic.

**Import permissions** (amends `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `edge` | `common`, `research`, `paper` (direct; `allow_indirect_imports = "True"` since both transitively reach `pipeline`/`intelligence`/`strategies`/`risk`/`registry`/`audit` — the identical structural exception already granted to "research may not directly import marketdata") | everything else, directly — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `registry`, `audit`, `ai_gateway`, `shadow`, `challenger` |

`research`/`paper` are **not** modified to import `edge` — the dependency remains strictly one-directional (a pull), and no module imports `edge` back.

**`edge.ingestion`** (new): `ingest_completed_research_trade(*, experiment, trade, session, setup_type, ...)` and `ingest_completed_paper_position(*, session, position, session_label, setup_type, ...)`.

- **Idempotency**: `source_reference` is deterministically derived from the source trade's own identity (`f"research:{experiment_id}:{correlation_id}"` / `f"paper:{session_id}:{position_id}"`), never random. It is uniquely constrained at the database level (migration `0022`). Every `ingest_*` function checks for an existing observation under that exact `source_reference` first and returns it unchanged if found — reprocessing the same completed trade never creates a duplicate and never raises on a retry.
- **Validation**: fails loudly with `EdgeIngestionError` — before ever writing a row — for a non-terminal outcome, a trade that never filled, mismatched strategy identity between the two objects supplied, an `exit_time` earlier than `entry_time`, a blank lineage field this module needs (feature/regime/dataset versions, per source — `paper` genuinely has no regime-taxonomy/regime-engine/dataset-manifest concept, and that absence is not itself a failure), a blank execution fingerprint, or a duplicate execution fingerprint under a different `source_reference`. Never silently repairs or substitutes a default.
- **Replay fingerprint**: `compute_replay_fingerprint` is a SHA-256 over a canonical, sorted-keys JSON encoding of the source's own version/config tuple — the same content-addressed-reference pattern `paper.session.compute_paper_session_fingerprint`/`challenger.champions.compute_champion_fingerprint`/`intelligence.identity.compute_classification_ref` already use. For `paper`, `PaperSession.fingerprint` is reused directly rather than recomputed a second way.

**`edge.evidence`** (new): `grade_edge_metrics`/`grade_calibration_report` grade every scalar field on `EdgeMetrics`/`CalibrationReport` as `SUPPORTED` / `UNSUPPORTED` / `INSUFFICIENT_SAMPLE`, via `dataclasses.fields()` introspection so no field can be silently missed as the two reports grow. Grading never changes a value.

**`edge.observations`/`edge.models`** gain 16 new optional lineage/reference columns (migration `0022`, additive-only): `strategy_version`, `hypothesis_id`, `experiment_id`, `family_id`, `validation_report_id`, `promotion_state`, `challenger_id`, `feature_engine_version`, `feature_vector_schema_version`, `regime_taxonomy_version`, `regime_engine_version`, `regime_record_ref`, `dataset_manifest_id`, `random_seed`, `replay_fingerprint`, `execution_fingerprint`. `source_reference` gains a unique constraint (was merely indexed); `execution_fingerprint` is added as nullable-unique.

**`edge.reports`** gains `compute_strategy_dependency_report`/`compute_setup_dependency_report`/`compute_orb_type_dependency_report`/`compute_confidence_bucket_dependency_report`/`compute_sample_size_report`, and `EdgeReport` is extended to include them.

## Consequences

- `docs/03` §2's Mermaid module map gains two read-only arrows, `EDGE -.-> RES` and `EDGE -.-> PAPER` — `edge` is no longer a two-way-isolated leaf, but every arrow still points inward toward `edge`'s own record, never outward into any other module's behaviour.
- A new Alembic migration (`0022`) adds columns and two constraints to `edge_observations` only — additive-only, touches no other module's schema, and does not modify any historical observation.
- `import-linter`'s `edge` contract is renamed and widened (`edge is common-only` → `edge may not directly import anything beyond common/research/paper`), gains `allow_indirect_imports = "True"`, and drops `research`/`paper` from its forbidden list; total contract count (18) is unchanged.
- **A genuine pre-existing test-data-quality issue was found and fixed while adding the `source_reference` unique constraint**: ADR-0017's own `test_edge_schema_grants.py`/`test_edge_migration.py` had hardcoded a literal `source_reference='src'`; because the shared test database persists across runs, this had silently accumulated 20 duplicate rows, and the new migration's `alembic upgrade head` failed on first attempt with a real `IntegrityError`. Fixed by truncating the (entirely test-fixture) table and switching both files to uuid-suffixed unique values — the same discipline `observation_id` already used in those files.
- No code path in `research.execution`/`paper.broker` calls `ingest_completed_research_trade`/`ingest_completed_paper_position` automatically on trade completion — that remains a deliberate, disclosed, deferred decision, not something this ADR does quietly.
- `edge` still has no import path to `api`/`ai_gateway`/`signals`/`pipeline`/`shadow`/`challenger`/any live-adjacent module — the widened boundary is strictly `research`/`paper`, read-only, and nothing about entries, exits, fills, risk decisions, or regime classification is read, recomputed, or altered anywhere in `edge`.
