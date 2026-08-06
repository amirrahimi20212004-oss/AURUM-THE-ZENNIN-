# Replay Guide — `aurum_core.decision_graph`

**Milestone 63.** How to reconstruct exactly what happened during a
graph run, after the fact, from nothing but its `ExecutionTrace`.

## 1. What replay is (and is not)

`replay_trace` takes one already-produced `ExecutionTrace` and returns
a `ReplayResult` — a deterministic, chronological timeline of every
notable fact `engine.run_graph` already recorded. It is **read-only**:
`inspect.signature(replay_trace)` has exactly one parameter, and there
is no `NodeRegistry`/`StateHandler` anywhere in scope for it to call.
Replay never re-executes a handler, never reads the clock, and never
consults a `TransitionTable` — it only re-presents facts that already
exist.

This means replay is exactly as trustworthy as the `ExecutionTrace`
itself, and no more — if a state's own handler behaved
non-deterministically during the real run, replay reconstructs
*what actually happened that one time*, not what would happen on a
hypothetical re-run.

## 2. Basic usage

```python
from aurum_core.decision_graph import replay_trace

result = replay_trace(trace)

result.final_run_state     # "completed" | "failed" | "escalated" | "cancelled"
result.completion_path      # the real sequence of state names invoked, in order
result.total_duration_seconds
result.events                # every ReplayEvent, chronologically ordered
```

## 3. The seven event kinds

Every `ReplayEvent` has a `kind`, matching the milestone's own named
replay categories:

| `kind` | Source | Example `detail` |
| --- | --- | --- |
| `"transition"` | `trace.state_history` | `"fetch: running -> failed"` |
| `"transition_reason"` | `trace.decision_trace` | `"fetch: outcome='failure', routing to 'recover'"` |
| `"retry"` | a `"retry"`-kind `RecoveryAttempt` | `"fetch: retry (attempt 1), resolved"` |
| `"recovery"` | an `"alternative_strategy"`/`"fallback_provider"` attempt | `"always_fails: alternative_strategy (attempt 2), resolved"` |
| `"escalation"` | an `"escalate"`-kind attempt | `"always_fails: escalate (attempt 3), not resolved"` |
| `"cancellation"` | a `decision_trace` entry with `outcome_kind == "abort"` | `"only: run cancelled"` |
| `"completion"` | present only if the run genuinely completed | `"run completed successfully"` |

Filter to one category with `result.events_of_kind("retry")`.

## 4. Worked example — a retry that resolves

```python
result = replay_trace(trace)
print(result.completion_path)
for event in result.events:
    print(f"  [{event.kind}] {event.detail}")
```

Real output, from a two-state plan (`fetch` fails once then succeeds,
`final_recommendation` succeeds):

```
('fetch', 'fetch', 'final_recommendation')
  [transition] pending -> running
  [transition] fetch: running -> failed
  [transition] fetch: failed -> recovered
  [transition] fetch: recovered -> running
  [transition] fetch: running -> running
  [transition] final_recommendation: running -> running
  [transition] final_recommendation: running -> completed
  [transition_reason] fetch: outcome='failure', routing to 'recover'
  [transition_reason] fetch: outcome='success', routing to 'final_recommendation'
  [transition_reason] final_recommendation: outcome='success', routing to '__complete__'
  [retry] fetch: retry (attempt 1), resolved
  [completion] run completed successfully
```

`completion_path` shows `fetch` twice — the real path, including the
retried invocation — never deduplicated, since that would hide the
very thing replay exists to reveal.

## 5. Worked example — ladder exhaustion, ending in escalation

```
[transition] always_fails: running -> failed
[transition] always_fails: failed -> recovered
[transition] always_fails: recovered -> running
[transition] always_fails: running -> failed
[transition] always_fails: failed -> recovered
[transition] always_fails: recovered -> running
[transition] always_fails: running -> failed
[transition] always_fails: failed -> escalated
[retry] always_fails: retry (attempt 1), resolved
[recovery] always_fails: alternative_strategy (attempt 2), resolved
[escalation] always_fails: escalate (attempt 3), not resolved
```

No `"completion"` event appears — `result.events_of_kind("completion")
== ()` whenever `final_run_state != "completed"`.

## 6. Determinism

`replay_trace(trace) == replay_trace(trace)`, always — `replay_event_
sort_key` orders every event by `(at, a fixed kind priority, state_
name)`. This is a disclosed convention, not a claim of microsecond-
precise causal ordering: many real runs (and essentially every test)
have multiple events sharing the identical timestamp, so a fixed
tie-break is what makes replay reproducible rather than merely usually
stable.

## 7. Common pitfalls

**Replay cannot tell you what *would* have happened differently.** It
reconstructs one real, already-completed run — it is not a simulator
and takes no `NodeRegistry`. If you need to know "what if this state
had a different handler," write and run a new graph, then replay that.

**`completion_path` is not the same as `trace.state_history`.**
`state_history` includes every run-level `TransitionRecord` (including
`pending -> running`, `recovered -> running`, etc.); `completion_path`
is the narrower, higher-level "which states actually ran, in what
order," derived from `trace.execution_records`.

**A cancelled run has neither a `"completion"` event nor a full
`completion_path`.** `is_cancelled()` can fire mid-run — replay
reports exactly what happened up to that point, never fabricating
what the remaining states "would have" done.

See `DEBUGGING_GUIDE.md` for using replay alongside explainability and
provenance to diagnose a real failed run.
