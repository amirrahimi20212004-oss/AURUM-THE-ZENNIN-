# ADR-0028 — Research Scheduler & Orchestrator Foundation (Milestone 26)

| Field | Value |
|---|---|
| ADR ID | ADR-0028 |
| Status | **Approved** — one path correction made against the instruction as literally written (see Context) |
| Date | 2026-07-26 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`research_scheduler` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (numbering note) |
| Creates | `docs/44-research-scheduler.md`; `aurum_core.research_scheduler` (new schema `research_scheduler`, new role `aurum_research_scheduler`) |
| Concerns | Milestone 26, exactly the scope the user's own instruction approved — no AI, no hypothesis generation, no strategy logic, no continuous worker daemon |

## Context

**Path correction.** The instruction named the target location `src/aurum/research_scheduler/`. No such tree exists or has ever existed in this repository — every prior module (`portfolio`, `knowledge_graph`, `risk`, `edge`, ...) lives at `apps/core/src/aurum_core/<module>/`, inside the one deployable `docs/03` §1 declares ("one Python 3.12+/FastAPI deployable (`aurum_core`)"). The same instruction also says "Preserve all import contracts" and "Follow existing architecture and coding standards" — both only make sense if this module is a bounded context *inside* `aurum_core`, subject to the same import-linter `root_packages = ["aurum_core"]` configuration every other module answers to. A separate `src/aurum/` package would not be reachable by that configuration at all, would not be "the existing architecture," and would quietly create a second, ungoverned package tree. Read against the instruction's own other words, this is a slip, not a request for a second package — this ADR builds at `apps/core/src/aurum_core/research_scheduler/` and records the correction here rather than silently building the wrong tree or silently building the right one without saying so.

**Roadmap numbering.** `docs/41` §11 (as amended by ADR-0027) labelled this concept "M27 — Continuous worker and scheduler" (with "M26" reserved for real multi-year dataset acquisition), and ADR-0025 §9 recorded its module home as an explicitly open question. The user has chosen to build the scheduler now, as the project's actual next sequential milestone (Milestone 26 — the number the git history itself is on after Portfolio/M24 and Knowledge Graph/M25). This mirrors exactly the reordering ADR-0027 already recorded once: real-dataset-acquisition is deferred again, not abandoned, and `docs/41` §11 is amended to record what was actually built.

**New research-domain and future-engine vocabulary.** "Intraday / Systematic Macro / Statistical Arbitrage / Behavioural Finance / Relationship Discovery Research" and "Hypothesis Engine / Behavioural Finance Engine / Relationship Discovery Engine / Monte Carlo Engine" do not appear anywhere in ADR-0025/`docs/41`. This is a genuine, disclosed extension of the research vocabulary (the user's prerogative as architect), not a silent reinterpretation of anything already decided — `docs/44` records it as new.

## Decision

### Module, schema, and import contract

Add `aurum_core.research_scheduler` — new schema `research_scheduler`, new least-privilege role `aurum_research_scheduler` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract `feature_mining` already has. No other module is named as an integration point by the instruction (contrast `portfolio`'s six and `knowledge_graph`'s eight named modules); market-facing signals this module's priority formula could plausibly want (edge decay, regime change) are modelled as **explicit, optional, caller-supplied booleans**, never fetched autonomously from `edge`/`portfolio`/`intelligence` — the same "explicit input, never autonomously fetched" discipline `risk.AccountState`, `execution_analysis.TradeExecutionRecord`, and `knowledge_graph.SyncScope` already established. This keeps the contract at zero cross-module risk and satisfies "no market-specific assumptions" literally: this module has no import path to any market-facing module at all.

### Data model (append-only throughout, docs/02 P-06)

- `research_jobs` — one immutable row per job: `job_id`, `research_domain`, `manual_priority` (stored as `String`, mirrors `research.trades.TradeRow`'s own `Decimal`-as-`String` column precedent), `created_at`, `dependencies` (JSONB array of `job_id`s). Never updated.
- `research_scheduler_events` — a generic, append-only, `kind`-discriminated log (mirrors `discovery_events`/`challenger_events`/`portfolio_events` exactly): `JOB_CREATED`, `SCHEDULED`, `STARTED`, `COMPLETED`, `FAILED`, `CANCELLED`, `RETRIED`, `REPRIORITIZED`. A job's current `status`, `retry_count`, `scheduled_execution_time`, `execution_duration`, `result_summary`, and `failure_reason` are always resolved fresh from this log at read time — never mutable columns, the same "current = latest event" discipline every prior append-only module already uses.

### State machine

```
pending -> {scheduled, cancelled}
scheduled -> {running, cancelled}
running -> {completed, failed, cancelled}
failed -> {scheduled, cancelled}      # retry re-enters "scheduled"; giving up cancels it
completed -> {}                        # terminal
cancelled -> {}                        # terminal
```

Enforced by an explicit `_LEGAL_TRANSITIONS` table and a `LifecycleError` on any skipped/illegal jump — the identical mechanism `challenger.lifecycle`/`discovery.lifecycle` already use.

### Priority (deterministic, closed-form, no ML/AI/randomness)

```
effective_priority = manual_weight            * manual_priority
                    + freshness_weight         * research_freshness_days
                    + staleness_weight         * time_since_last_execution_days   (0 if never executed)
                    + edge_decay_bonus         (flat, if edge_decay_detected)
                    + regime_change_bonus      (flat, if regime_changed)
```

`research_freshness_days` (days since this domain last had *any* job created) and `time_since_last_execution_days` (days since this domain last *completed* a job) are derived internally from the scheduler's own job history — no external input needed, since both are facts about the scheduler's own past behaviour. `edge_decay_detected`/`regime_changed` are optional, caller-supplied booleans (default `False`), per the import-contract decision above. All five weights are disclosed, reasoned, unvalidated round-number defaults (`docs/44` §5) — the identical disclosure class `docs/09`'s RSK-08/09 and `docs/10`'s RP-xx already use for their own research-default thresholds.

Priority is **recomputed on demand**, never cached — a stored number would go silently stale as `time_since_last_execution_days` keeps advancing; recomputing at every `inspect_queue()`/`dequeue()` call keeps the score honestly current. "Reprioritise" changes only the stored `manual_priority` component (a `REPRIORITIZED` event), never the derived components.

### Queue and admission control

FIFO within equal effective priority (`ORDER BY effective_priority DESC, created_at ASC`). `dequeue()` only returns a job that is (a) in `scheduled` status, (b) whose `scheduled_execution_time` has arrived per the injected `Clock`, (c) whose `dependencies` are all `completed`, and (d) admits under `SchedulerConfig.max_concurrent_jobs` (a cap on how many jobs may simultaneously hold `running` status — admission control, not real parallel execution; see Consequences).

### Executor: the plug-in seam for future engines

`ResearchJobExecutor` is a `Protocol` (`def execute(self, job: ResearchJob) -> ResearchJobOutcome`) — the exact "inject an evaluator, never hardcode one" shape `risk.protocol.RiskEvaluator` already established. `run_job()` orchestrates one dequeued job: calls the injected executor, times it via an injected `common.clock.Clock` (never a direct `datetime.now()` call inside scheduling logic — the same time-injection discipline `docs/03` §5.1 already mandates for decision-plane code, applied here even though this module sits outside that plane, because it is the same correct answer to "how do you keep timing-dependent logic testable and deterministic"), and transitions the job to `completed` or `failed` (including a post-hoc, soft timeout check against `SchedulerConfig.execution_timeout_seconds` — not preemptive cancellation, see Consequences). This milestone implements **zero concrete executors** — no Hypothesis Engine, no Behavioural Finance Engine, nothing that generates a hypothesis or touches strategy logic. `docs/44` §7 states exactly how each future engine named in the instruction will implement this one Protocol.

### Explicitly out of scope (restated from the instruction, binding)

AI, hypothesis generation, strategy logic, market-specific assumptions, a continuous worker/daemon loop (this milestone builds the deterministic *tick* — `ResearchScheduler.run_once()` — that a future scheduler daemon would call repeatedly; it does not build the loop itself, consistent with `docs/41` §11's own "continuous worker" remaining a separate, later milestone), external services, message brokers.

## Consequences

1. **`max_concurrent_jobs` is admission control, not real concurrency.** This milestone's `run_once()` executes dequeued jobs synchronously, one at a time, in-process — there is no thread pool, no async runtime, no worker fleet. The cap governs how many jobs may hold `running` status at once (ready for a future async/worker executor to respect); it does not itself parallelise anything.
2. **Execution timeout is a soft, post-hoc check**, not preemptive cancellation — `run_job()` cannot forcibly interrupt a running `execute()` call (that would need threads/signals/async cancellation, out of scope for a synchronous foundation). A timeout is detected and recorded as a failure only after the (synchronous) call returns.
3. **`docs/41` §11 gains a numbering note**: this milestone is the actual Milestone 26; the roadmap's own prior "M26 real-dataset-acquisition" is deferred (renumbered), not abandoned.
4. **Zero changes to any existing module.** `research_scheduler` imports only `common`; no existing module imports it back.
5. **New research-domain and future-engine vocabulary is additive**, recorded in `docs/44`, not retrofitted into ADR-0025/`docs/41`'s own original ten-loop-stage or four-subsystem language.

## Verification

Full suite (lint, typecheck, import-linter, tests) is run and reported in the Milestone 26 completion report. No commit is made per instruction.
