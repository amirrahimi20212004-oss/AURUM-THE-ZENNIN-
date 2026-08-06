# Mermaid Examples — `aurum_core.decision_graph`

**Milestone 63.** Four worked examples, one per `visualization.py`
renderer. Every diagram shown below is real, unedited output from
`visualization.py` — not hand-written.

## 1. The static workflow graph

*Requires no execution to have happened — built purely from an
`ExecutionPlan` and `TransitionTable`.*

```python
from aurum_core.decision_graph import render_static_graph

print(render_static_graph(plan, transitions))
```

Output (a two-state plan, `fetch` → `final_recommendation` →
Complete):

```mermaid
flowchart TD
    fetch["fetch"]
    final_recommendation["final_recommendation"]
    graph_complete(["Complete"])
    fetch -->|"success"| final_recommendation
    final_recommendation -->|"success"| graph_complete
```

Solid arrows (`-->`) are success transitions; dashed arrows (`-.->`)
are failure transitions. `Complete` is a synthetic terminal node —
`decision_graph`'s own reserved `COMPLETE_SENTINEL`, never a real
`StateDefinition`.

A `TransitionRule` may legally target `"recover"`/`"escalate"`/
`"abort"` without either ever being a real state in the plan — they
are engine-native (`docs/81` §3/§7). `render_static_graph` declares a
synthetic node for any such reference too, so a plan using the
milestone's own worked example ("Validation failed → Recover")
directly renders correctly:

```mermaid
flowchart TD
    a["a"]
    b["b"]
    graph_complete(["Complete"])
    recover["recover"]
    a -.->|"failure"| recover
    a -->|"success"| b
    b -->|"success"| graph_complete
```

## 2. The actual execution path

*Requires a completed `ExecutionTrace` — shows what really happened,
including a retry.*

```python
from aurum_core.decision_graph import render_execution_path

print(render_execution_path(trace))
```

Output (the same run as `REPLAY_GUIDE.md`'s worked example — `fetch`
fails once, retries, then succeeds):

```mermaid
flowchart TD
    fetch["fetch"]
    recover["recover"]
    final_recommendation["final_recommendation"]
    graph_complete(["Complete"])
    fetch -->|"1: failure"| recover
    fetch -->|"2: success"| final_recommendation
    final_recommendation -->|"3: success"| graph_complete
```

Edge labels are numbered by step, in the order `trace.decision_trace`
recorded them — `"1: failure"` is the fetch failure that routed to
`recover`; `"2: success"` is fetch's own second attempt, which
succeeded. An empty run (no states executed at all — e.g. cancelled
immediately) still renders a valid, minimal diagram:

```mermaid
flowchart TD
    empty_run["(no states executed)"]
```

## 3. The recovery path

*Only the recovery-ladder steps that actually fired.*

```python
from aurum_core.decision_graph import render_recovery_path

print(render_recovery_path(trace))
```

Output, for the single retry above:

```mermaid
flowchart TD
    fetch["fetch"]
    fetch -->|"attempt 1: retry"| fetch
```

A retry is a self-loop — the ladder retries the *same* state. A run
with no recovery attempts at all renders a minimal, valid diagram
rather than an empty string:

```mermaid
flowchart TD
    no_recovery["(no recovery attempts occurred)"]
```

A longer ladder (retry → alternative strategy → escalate) shows every
step, with the final `"escalate"` step routing into a dedicated
`Escalated` terminal node instead of looping:

```mermaid
flowchart TD
    always_fails["always_fails"]
    graph_escalated(["Escalated"])
    always_fails -->|"attempt 1: retry"| always_fails
    always_fails -->|"attempt 2: alternative_strategy"| always_fails
    always_fails -.->|"attempt 3: escalate"| graph_escalated
```

## 4. The escalation path

*The transitions actually taken up to and including an escalation.*

```python
from aurum_core.decision_graph import render_escalation_path

print(render_escalation_path(trace))
```

Output, for a run whose ladder exhausted and escalated:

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

A run that never escalated renders a minimal, valid diagram instead:

```mermaid
flowchart TD
    no_escalation["(no escalation occurred)"]
```

## 5. Determinism and validity

Every renderer is a pure function of its input — calling it twice on
the identical `ExecutionPlan`/`TransitionTable`/`ExecutionTrace`
produces byte-identical output, proven by `test_static_graph_is_
deterministic` and equivalent tests for the other three. Every
rendered diagram is proven structurally valid Mermaid syntax by
`test_decision_graph_visualization.py`'s own
`_assert_valid_mermaid_flowchart` — it starts with `flowchart TD`,
every line is a recognizable node or edge declaration, and every edge
references only a node that was actually declared (never a dangling
reference).

See `DEBUGGING_GUIDE.md` for using these diagrams alongside replay and
explainability to diagnose a real failed run.
