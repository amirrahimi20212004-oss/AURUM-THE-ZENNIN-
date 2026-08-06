# Debugging Guide — `aurum_core.decision_graph`

**Milestone 63.** A practical walkthrough of diagnosing a real,
escalated run using replay, explainability, provenance, and reports
together — none of which re-executes anything.

## 1. The scenario

A state named `always_fails` fails every time its handler runs.
`RecoveryPolicy(max_attempts=2)` permits two real attempts before the
third failure escalates. The run itself:

```python
trace = run_graph(
    plan=plan, registry=registry, transitions=transitions,
    recovery_policy=RecoveryPolicy(max_attempts=2),
    initial_context=build_execution_context({}),
    run_id="guide-run-2", graph_version="v2",
)
print(trace.final_run_state)
```

```
escalated
```

You have `trace` (and, if you saved it, `plan`). Nothing else. Here is
how to find out what actually went wrong.

## 2. Step 1 — the report, for the numbers

Start with `build_execution_report` for the headline facts: did it
succeed, how many retries, how many escalations.

```python
from aurum_core.decision_graph import build_execution_report

report = build_execution_report(trace, workflow_id="wf-1")
print(report.success, report.retry_count, report.recovery_count, report.escalation_count)
```

```
False 1 3 1
```

One retry, three total recovery events (retry → alternative_strategy →
escalate), one escalation. This tells you *that* it escalated and
*how much* recovery was attempted, but not *why* the underlying state
kept failing.

## 3. Step 2 — explainability, for the narrative

```python
from aurum_core.decision_graph import explain_execution

explanation = explain_execution(trace)
print(explanation.summary)
for entry in explanation.entries_of("state_execution"):
    print(f"  {entry.reason}")
```

```
Run guide-run-2 reached final state 'escalated' after 3 state invocation(s). 3 recovery attempt(s) occurred (1 retry/retries, 1 escalation(s)).
  'always_fails' executed and failed
  'always_fails' executed and failed
  'always_fails' executed and failed
```

Three invocations, all failures — no output was ever produced. The
`state_execution` reason string only mentions inputs/outputs when a
call had them; a state that fails before producing anything (or that
was never given real inputs) shows that starkly. Check `entries_of
("escalation")` next to see exactly when the ladder gave up:

```python
for entry in explanation.entries_of("escalation"):
    print(entry.reason)
```

```
'always_fails' escalated because the recovery ladder was exhausted at attempt 3
```

## 4. Step 3 — provenance, for the real inputs/outputs and error text

The explanation tells you *that* it failed three times; provenance
gives you the real recorded facts to find out *what the error actually
said*.

```python
from aurum_core.decision_graph import build_decision_provenance

provenance = build_decision_provenance(plan=plan, trace=trace)
for record in provenance.execution_records:
    print(record.state_name, record.inputs, record.success)

for error in trace.errors:
    print(error.state_name, error.message)
```

```
always_fails {} False
always_fails {} False
always_fails {} False
always_fails permanent vendor outage
always_fails permanent vendor outage
always_fails permanent vendor outage
```

Now you have the real error message (`"permanent vendor outage"`) and
can see the state received no real inputs at all (`{}`) — if the
handler expected something from an upstream state that never ran or
never wrote it, this is where that shows up.

## 5. Step 4 — replay, for the exact timeline

If you need the precise sequence (useful when several states are
involved and you need to know exactly which one failed at which
point):

```python
from aurum_core.decision_graph import replay_trace

result = replay_trace(trace)
for event in result.events:
    print(f"[{event.kind}] {event.detail}")
```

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

## 6. Step 5 — visualize, for a shareable artifact

When explaining a failure to someone else (or filing it), the
escalation-path diagram is often the fastest way to communicate what
happened:

```python
from aurum_core.decision_graph import render_escalation_path

print(render_escalation_path(trace))
```

```mermaid
flowchart TD
    always_fails["always_fails"]
    recover["recover"]
    graph_escalated(["Escalated"])
    always_fails -->|"1: failure"| recover
    always_fails -->|"2: failure"| recover
    always_fails -->|"3: failure"| recover
    always_fails -.->|"escalate (attempt 3)"| graph_escalated
```

## 7. Putting it together — a debugging checklist

1. **`build_execution_report`** — did it succeed? how many
   retries/recoveries/escalations? (the numbers)
2. **`explain_execution`** — which category of thing went wrong
   (`state_execution`/`transition`/`retry`/`recovery`/`escalation`)?
   (the narrative)
3. **`build_decision_provenance`** / **`trace.errors`** — what were
   the real inputs, and what did the error actually say? (the facts)
4. **`replay_trace`** — what was the exact chronological sequence, if
   step 2/3 weren't enough? (the timeline)
5. **`render_escalation_path`** / **`render_recovery_path`** — a
   diagram to share. (the artifact)

None of these five steps re-runs the graph, invokes a handler, or
reads the clock — every one operates purely on the `trace` (and, for
provenance and the static-graph renderer, `plan`) you already have.

## 8. Common debugging mistakes

**Confusing `report.retry_count` with `report.recovery_count`.**
`retry_count` counts only `"retry"`-kind attempts; `recovery_count`
counts the whole ladder (retry + alternative_strategy + fallback_
provider + escalate). A ladder that goes retry → escalate has
`retry_count=1`, `recovery_count=2`.

**Assuming a `"final_recommendation"` explanation entry always
exists.** It only appears if a state literally named `final_
recommendation` or `complete` actually succeeded — an escalated run,
by definition, never reaches one, so `explanation.entries_of("final_
recommendation")` is correctly `()`.

**Forgetting `max_attempts=N` permits N real attempts, not N-1.** A
`RecoveryPolicy(max_attempts=2)` run that fails three times in a row
produces exactly the sequence above (retry, alternative_strategy,
escalate) — the third failure is what triggers escalation, not the
second.

See `REPLAY_GUIDE.md`, `EXPLAINABILITY_GUIDE.md`, and
`MERMAID_EXAMPLES.md` for the full reference on each individual
capability.
