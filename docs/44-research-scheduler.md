# /docs/44-research-scheduler.md

# Project Aurum — Research Scheduler & Orchestrator Foundation (Milestone 26)

| Field | Value |
|---|---|
| Document ID | DOC-44 |
| Status | APPROVED-DRAFT (new, Milestone 26; ADR-0028) |
| Module home | `aurum_core.research_scheduler`; owns schema `research_scheduler`, role `aurum_research_scheduler` |
| Amends | `docs/03` §2/§3/§4 (`research_scheduler` added, implemented); `docs/41` §11 (numbering note) |

---

## 1. Purpose and Honesty Statement

The Research Scheduler & Orchestrator (RSO) decides **when** and **in what order** research work runs — it never decides **what** research is worth doing. It generates no hypotheses, proposes no strategies, and makes no market-specific assumption anywhere in its own code. It is the orchestration seam future research engines (§7) plug into, exactly as a job queue is infrastructure for whatever jobs are later submitted to it, not the work itself.

## 2. Scope and Non-Goals

**In scope**: a deterministic job/queue/priority/lifecycle model across five research domains; a single-tick scheduler (`run_once()`) with admission control; an executor `Protocol` future engines implement; append-only persistence and domain events.

**Explicitly out of scope**: AI, ML, randomness, hypothesis generation, strategy logic, market-specific assumptions, a continuous worker/daemon loop (this milestone builds the tick, not the loop — see `docs/41` §11), external services, message brokers.

## 3. Research Domains (closed vocabulary)

`intraday_research`, `systematic_macro_research`, `statistical_arbitrage_research`, `behavioural_finance_research`, `relationship_discovery` — new vocabulary this milestone, disclosed as an extension (ADR-0028 Context), not part of ADR-0025/`docs/41`'s original language.

## 4. Data Model

### 4.1 `research_jobs` (insert-only)

`job_id` (PK), `research_domain`, `manual_priority` (`Decimal`, stored as `String` — mirrors `research.trades.TradeRow`'s own precedent), `created_at`, `dependencies` (JSONB array of `job_id`s). Never updated.

### 4.2 `research_scheduler_events` (append-only, `kind`-discriminated)

`id`, `job_id`, `kind`, `payload` (JSONB), `recorded_at`. Kinds: `JOB_CREATED`, `SCHEDULED`, `STARTED`, `COMPLETED`, `FAILED`, `CANCELLED`, `RETRIED`, `REPRIORITIZED`. A job's `status`/`retry_count`/`scheduled_execution_time`/`execution_duration`/`result_summary`/`failure_reason` are always resolved fresh from this log — never mutable columns (P-06).

### 4.3 The assembled `ResearchJob` read model

Mirrors `discovery.ResearchUnit`'s "row + derived fields" assembly exactly: the immutable `research_jobs` row plus whatever the latest matching events resolve to.

## 5. State Machine and Priority

### 5.1 Job states and legal transitions

`pending`, `scheduled`, `running`, `completed`, `failed`, `cancelled`.

```
pending -> {scheduled, cancelled}
scheduled -> {running, cancelled}
running -> {completed, failed, cancelled}
failed -> {scheduled, cancelled}      # retry re-enters "scheduled"
completed -> {}                        # terminal
cancelled -> {}                        # terminal
```

Enforced by an explicit transition table and `LifecycleError`, mirroring `challenger.lifecycle`/`discovery.lifecycle`.

### 5.2 Priority formula (PS register — new parameters, disclosed research defaults)

| ID | Weight | Default | Meaning |
|---|---|---|---|
| PS-01 | `manual_weight` | 1 | Multiplier on caller-supplied `manual_priority` |
| PS-02 | `freshness_weight` | 0.1 / day | Reward for domains not recently *created* |
| PS-03 | `staleness_weight` | 0.05 / day | Reward for domains not recently *completed* |
| PS-04 | `edge_decay_bonus` | 50 (flat) | Applied only if caller supplies `edge_decay_detected=True` |
| PS-05 | `regime_change_bonus` | 30 (flat) | Applied only if caller supplies `regime_changed=True` |

```
effective_priority = manual_weight * manual_priority
                    + freshness_weight * research_freshness_days
                    + staleness_weight * time_since_last_execution_days   (0 if never executed)
                    + edge_decay_bonus     (if edge_decay_detected)
                    + regime_change_bonus  (if regime_changed)
```

`research_freshness_days`/`time_since_last_execution_days` are derived internally from this module's own job history (no external input needed). `edge_decay_detected`/`regime_changed` are optional, caller-supplied booleans (default `False`) — never fetched from `edge`/`portfolio`/`intelligence` (this module imports no market-facing module at all; ADR-0028 Decision). Priority is recomputed on demand, never cached.

## 6. Queue Operations and Admission Control

`enqueue`, `schedule` (assigns `scheduled_execution_time`), `dequeue` (admits a ready, due, capacity-available job into `running`), `cancel`, `reprioritise` (changes only `manual_priority`), `retry` (failed → scheduled, increments `retry_count`), `inspect_queue` (lists every non-terminal job, ordered by effective priority desc, `created_at` asc — FIFO within equal priority).

`dequeue` requires: status `scheduled`; `scheduled_execution_time <= clock.now()`; every dependency `completed`; fewer than `SchedulerConfig.max_concurrent_jobs` jobs currently `running`.

## 7. Executor Protocol and Future-Engine Integration

```python
class ResearchJobExecutor(Protocol):
    def execute(self, job: ResearchJob) -> ResearchJobOutcome: ...
```

`run_job()` calls the injected executor, times it via an injected `common.clock.Clock` (never a direct wall-clock call), and transitions the job to `completed`/`failed` — including a **soft, post-hoc** timeout check (not preemptive cancellation; a synchronous foundation cannot forcibly interrupt a running call). This milestone implements zero concrete executors.

| Future engine | Research domain(s) | Integration |
|---|---|---|
| Hypothesis Engine | intraday, systematic macro, statistical arbitrage | Implements `ResearchJobExecutor.execute()`; returns a `ResearchJobOutcome` referencing whatever it registers in `research`/`discovery` |
| Behavioural Finance Engine | behavioural_finance_research | Same Protocol; own domain |
| Relationship Discovery Engine | relationship_discovery | Same Protocol; own domain — a natural future consumer of the Knowledge Graph's (M25) `strategies_sharing_feature`-style queries |
| Monte Carlo Engine | any (cross-cutting) | Same Protocol; likely invoked as a sub-step by another engine's own `execute()`, not a domain of its own |
| Research AI (future Governor, M30) | prioritises which jobs to `enqueue`, never executes one itself | Reads `inspect_queue()`/`ResearchJob` fields to prioritise; every execution still runs through the same human-uninvolved, deterministic `ResearchJobExecutor` Protocol — "AI proposes, statistics validate, humans approve" (`docs/41` §8) is unaffected: nothing here lets AI implement an executor that bypasses that gate |

None of this is implemented; the table exists so a future milestone knows exactly which one seam to implement against, per the instruction's own request.

## 8. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future\ncontinuous worker, M27] -->|enqueue, schedule,\ncancel, reprioritise| QUEUE[queue.py]
    QUEUE --> REPO[repository.py]
    REPO --> DB[(research_scheduler schema)]
    SCHEDULER[scheduler.py\nResearchScheduler.run_once] --> QUEUE
    SCHEDULER --> EXEC[executor.py\nrun_job]
    EXEC -->|Protocol call| ENGINE[Future: Hypothesis Engine /\nBehavioural Finance Engine /\nRelationship Discovery Engine /\nMonte Carlo Engine]
    EXEC --> REPO
    QUEUE --> PRIO[priorities.py]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
```

## 9. Sequence Diagram — one scheduler tick

```mermaid
sequenceDiagram
    participant C as Caller
    participant S as ResearchScheduler
    participant Q as queue.py
    participant E as executor.py
    participant X as ResearchJobExecutor (future engine)

    C->>S: run_once(executor_by_domain)
    S->>Q: dequeue(clock)
    alt a ready, due, admitted job exists
        Q-->>S: ResearchJob (now "running")
        S->>E: run_job(job, executor, clock, config)
        E->>X: execute(job)
        alt success within timeout
            X-->>E: ResearchJobOutcome
            E->>Q: complete(job_id, result_summary, duration)
        else raises or exceeds timeout
            E->>Q: fail(job_id, failure_reason)
        end
    else nothing ready
        Q-->>S: None
    end
```

## 10. Import Contract

`research_scheduler` may import (direct): `common` only — the same strictest-leaf contract `feature_mining` already has. Forbidden: everything else, directly. No module imports `research_scheduler` back.

## 11. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition), FIFO-within-priority ordering, dependency-readiness admission, `max_concurrent_jobs` admission control, retry/cancel/reprioritise, priority-formula arithmetic (each weight independently), executor success/failure/timeout via a deterministic `SimulatedClock` and a stub executor, event emission (all eight kinds), schema/role grants, migration idempotency, and a structural no-circular-import proof.

## 12. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0028` | T-SCHEMA (grants), migration idempotency |
| §5 State machine/priority | New PS-xx register (this doc) | Legality + arithmetic unit tests |
| §7 Executor | — | Stub-executor integration tests (success/failure/timeout) |

---
*End of DOC-44.*
