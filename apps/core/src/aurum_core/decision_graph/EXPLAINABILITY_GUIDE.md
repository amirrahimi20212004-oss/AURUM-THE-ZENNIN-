# Explainability Guide — `aurum_core.decision_graph`

**Milestone 63.** How to get a structured, human-readable explanation
of why a graph run did what it did — never re-running anything.

## 1. What explainability is

`explain_execution(trace: ExecutionTrace) -> GraphExplanation` answers
six questions, purely from an already-produced `ExecutionTrace`:

- Why each state executed
- Why transitions occurred
- Why retries happened
- Why recovery was triggered
- Why escalation occurred
- Why the final recommendation was produced

Like `replay_trace`, it takes exactly one parameter — there is no path
by which it could invoke a `StateHandler`. Every `reason` string is
built from real, already-recorded fields (state names, outcome kinds,
recovery-attempt kinds, and real input/output values) — never a
template filled with a guess, and never an LLM.

## 2. Basic usage

```python
from aurum_core.decision_graph import explain_execution

explanation = explain_execution(trace)

explanation.summary                          # one human-readable paragraph
explanation.entries                          # every ExplanationEntry, ordered
explanation.entries_of("escalation")          # filtered to one category
```

## 3. The six categories

| `category` | Answers | Real example |
| --- | --- | --- |
| `"state_execution"` | Why each state executed | `"'fetch' executed and failed"` |
| `"transition"` | Why transitions occurred | `"'fetch' transitioned to 'recover' because its own outcome was 'failure'"` |
| `"retry"` | Why retries happened | `"'fetch' was retried (attempt 1) after a failure, per the deterministic recovery ladder"` |
| `"recovery"` | Why recovery (beyond plain retry) was triggered | `"'always_fails' moved to the 'alternative_strategy' step (attempt 2) of the deterministic recovery ladder"` |
| `"escalation"` | Why escalation occurred | `"'always_fails' escalated because the recovery ladder was exhausted at attempt 3"` |
| `"final_recommendation"` | Why the final recommendation was produced | `"the final recommendation was produced by 'final_recommendation' with final confidence 0.82, based on output(s) final_confidence=0.82, recommendation='hold'"` |

## 4. Worked example — a retry that resolves, then a real recommendation

```python
explanation = explain_execution(trace)
print(explanation.summary)
for entry in explanation.entries:
    print(f"  [{entry.category}] {entry.reason}")
```

Real output:

```
Run guide-run-1 reached final state 'completed' after 3 state invocation(s). 1 recovery attempt(s) occurred (1 retry/retries, 0 escalation(s)). Final confidence: 0.82.
  [state_execution] 'fetch' executed and failed
  [state_execution] 'fetch' executed and succeeded, producing output(s) raw_data={'prices': [1, 2, 3]}
  [state_execution] 'final_recommendation' executed and succeeded, given input(s) raw_data={'prices': [1, 2, 3]}, producing output(s) final_confidence=0.82, recommendation='hold'
  [transition] 'fetch' transitioned to 'recover' because its own outcome was 'failure'
  [transition] 'fetch' transitioned to 'final_recommendation' because its own outcome was 'success'
  [transition] 'final_recommendation' transitioned to '__complete__' because its own outcome was 'success'
  [retry] 'fetch' was retried (attempt 1) after a failure, per the deterministic recovery ladder
  [final_recommendation] the final recommendation was produced by 'final_recommendation' with final confidence 0.82, based on output(s) final_confidence=0.82, recommendation='hold'
```

Notice the explanation names the real recommendation (`'hold'`) and
real confidence (`0.82`) — not just the names of the output fields.
This is a deliberate design point: an earlier draft of this module
rendered only output *key names* (`['recommendation']`), which is
technically an explanation but not a useful one. `_format_items`
renders real `key=value` pairs instead.

## 5. Worked example — an escalation, explained

```
Run guide-run-2 reached final state 'escalated' after 3 state invocation(s). 3 recovery attempt(s) occurred (1 retry/retries, 1 escalation(s)).
  [state_execution] 'always_fails' executed and failed
  [state_execution] 'always_fails' executed and failed
  [state_execution] 'always_fails' executed and failed
  [transition] 'always_fails' transitioned to 'recover' because its own outcome was 'failure'
  [transition] 'always_fails' transitioned to 'recover' because its own outcome was 'failure'
  [transition] 'always_fails' transitioned to 'recover' because its own outcome was 'failure'
  [retry] 'always_fails' was retried (attempt 1) after a failure, per the deterministic recovery ladder
  [recovery] 'always_fails' moved to the 'alternative_strategy' step (attempt 2) of the deterministic recovery ladder
  [escalation] 'always_fails' escalated because the recovery ladder was exhausted at attempt 3
```

No `"final_recommendation"` entry appears — the run never reached a
successful `final_recommendation`/`complete` state, so there is
genuinely nothing to explain there; `explain_execution` never
fabricates one.

## 6. Determinism

`explain_execution(trace) == explain_execution(trace)`, always.
`explanation_entry_sort_key` orders entries by `(at, a fixed category
priority, state_name)` — the identical convention `replay_event_sort_
key` uses, for the identical reason (many events legitimately share a
timestamp).

## 7. Common pitfalls

**A `"final_recommendation"` entry only appears if a state literally
named `"final_recommendation"` or `"complete"` succeeded.** A custom
plan using different state names for its own final step gets no such
entry — `explain_execution` never guesses which state was "the final
one" from context.

**`_format_items` renders every input/output key**, even large ones.
If a state produces a very large output value, its own `repr()` shows
up in full in the explanation text — this module does not truncate or
summarize values, since doing so risks hiding the real reason
something happened.

**Explanations are for humans, not machines.** `reason` is a plain
`str`, not a structured payload — if you need machine-readable facts,
use `build_decision_provenance`/`replay_trace` directly instead of
parsing explanation text.

See `DEBUGGING_GUIDE.md` for using explainability alongside replay and
provenance to diagnose a real failed run.
