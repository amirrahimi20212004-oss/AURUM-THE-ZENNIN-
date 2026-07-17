research_scheduler — the Research Scheduler & Orchestrator foundation: decides *when* and *in what order* research work runs across five research domains (Milestone 26; ADR-0028; `docs/44`). Owns schema `research_scheduler`. **Not a hypothesis engine, not AI, not strategy logic.** It generates no hypotheses, proposes no strategies, and makes no market-specific assumption anywhere in its own code — it imports nothing beyond `common`, the same strictest-leaf import contract `feature_mining` already has.

## Status (Milestone 26 — Research Scheduler & Orchestrator foundation)

`research_scheduler` is new this milestone. **Note on path**: the originating instruction named `src/aurum/research_scheduler/`; this repository has no such tree — every module lives inside the one deployable `aurum_core` (`docs/03` §1), so this module is built at its correct location, `apps/core/src/aurum_core/research_scheduler/` (see ADR-0028 Context for the full correction rationale).

- **`vocabulary.py`**: five research domains (`intraday_research`, `systematic_macro_research`, `statistical_arbitrage_research`, `behavioural_finance_research`, `relationship_discovery` — new vocabulary this milestone, disclosed as an extension, not part of ADR-0025/`docs/41`'s original language); six job statuses with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError`, mirroring `challenger.lifecycle`/`discovery.lifecycle` exactly.
- **`models.py`, `db.py`**: `ResearchJobRow` (insert-only) + `ResearchSchedulerEventRow` (append-only, `kind`-discriminated) + engine/session, mirrors every other module's shape.
- **`events.py`**: the low-level `record_event`/`list_events_for_job` primitives, plus the five named domain-event dataclasses the brief asked for (`ResearchJobScheduled`/`Started`/`Completed`/`Failed`/`Cancelled`) as real, importable types.
- **`repository.py`**: `ResearchJob` — the assembled read model (immutable row + every derived field resolved fresh from the event log at read time), mirroring `discovery.ResearchUnit`'s identical assembly pattern.
- **`priorities.py`**: `compute_effective_priority` — a closed-form weighted sum (manual priority, research freshness, staleness, edge-decay bonus, regime-change bonus). No ML, no AI, no randomness. `edge_decay_detected`/`regime_changed` are optional, caller-supplied booleans, never fetched from `edge`/`portfolio`/`intelligence` — this package has no import path to either.
- **`queue.py`**: `enqueue`/`schedule`/`dequeue`/`cancel`/`reprioritise`/`retry`/`inspect_queue` — FIFO within equal effective priority; `dequeue` admits only a `scheduled`, due, dependency-satisfied job whose domain has a registered executor, under `SchedulerConfig.max_concurrent_jobs`.
- **`executor.py`**: `ResearchJobExecutor` — a `Protocol` (mirrors `risk.protocol.RiskEvaluator`'s "inject an evaluator, never hardcode one" shape) future engines implement; `run_job` orchestrates one dequeued job's execute → complete/fail transition, timed via an injected `common.clock.Clock` (never a direct wall-clock call), including a **soft, post-hoc** timeout check (not preemptive cancellation). Zero concrete executors are implemented this milestone.
- **`scheduler.py`**: `SchedulerConfig` + `ResearchScheduler.run_once()` — the deterministic single *tick* a future continuous-worker loop would call repeatedly. This module never loops itself; there is no continuous worker/daemon this milestone.

**Future-engine integration** (`docs/44` §7): the Hypothesis Engine, Behavioural Finance Engine, Relationship Discovery Engine, and Monte Carlo Engine each implement `ResearchJobExecutor` for their own domain(s); a future Research AI Governor reads `inspect_queue()`/`ResearchJob` fields to prioritise what to `enqueue`, never executing anything itself — "AI proposes, statistics validate, humans approve" (`docs/41` §8) is unaffected.

See the Milestone 26 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_RESEARCH_SCHEDULER_DATABASE_URL` (defaults to the `aurum_research_scheduler` role). `priorities.py` is a pure, in-memory function — no database connection needed to use it directly.
