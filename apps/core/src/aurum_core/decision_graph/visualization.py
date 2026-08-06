"""Mermaid diagram generation (Milestone 63, `docs/82` "Visualization")
-- four deterministic renderers: the static workflow graph (from an
`ExecutionPlan`/`TransitionTable` alone, no execution needed), the
actual execution path, the recovery path, and the escalation path
(both from an already-produced `ExecutionTrace`). Every renderer is a
pure string-building function over already-known/already-recorded
data -- no randomness, no UUID4, no dict-iteration-order dependence
(every node/edge list is built by explicit chronological or
declaration-order appends, never a bare `for x in some_dict`).
"""

from aurum_core.decision_graph.plan import ExecutionPlan
from aurum_core.decision_graph.trace import ExecutionTrace
from aurum_core.decision_graph.transitions import TransitionTable

_COMPLETE_SENTINEL = "__complete__"
"""Mirrors `engine.COMPLETE_SENTINEL`'s own value exactly -- duplicated
here rather than importing `engine` (this package's own top-level,
executing entry point) into a purely declarative, non-executing
rendering module. `test_decision_graph_visualization.py` asserts this
constant equals the public `aurum_core.decision_graph.COMPLETE_
SENTINEL` re-export, guarding against drift."""

_COMPLETE_NODE_ID = "graph_complete"
_COMPLETE_NODE_LABEL = "Complete"
_ESCALATED_NODE_ID = "graph_escalated"
_ESCALATED_NODE_LABEL = "Escalated"


def _mermaid_id(name: str) -> str:
    """A Mermaid-safe node id -- every character that is not
    alphanumeric or `_` becomes `_`, so any real state name (this
    platform's own naming convention is already `snake_case`) round-
    trips unchanged."""
    return "".join(char if char.isalnum() or char == "_" else "_" for char in name)


def render_static_graph(plan: ExecutionPlan, transitions: TransitionTable) -> str:
    """The declared graph shape alone -- every state in `plan.states`
    (in the plan's own declared order) plus every rule in
    `transitions.rules` (already canonically sorted by `transitions.
    build_transition_table`). Requires no execution to have happened.

    A `TransitionRule` may legally target `"recover"`/`"escalate"`/
    `"abort"` without any of the three ever appearing in `plan.states`
    at all -- they are engine-native (`docs/81` §3/§7) and need no
    declared `StateDefinition` to be legal targets. Any such reference
    gets a synthetic node declared for it too, so every edge always
    resolves to a real, declared node -- never a dangling reference."""
    declared = {state.name for state in plan.states}
    lines = ["flowchart TD"]
    for state in plan.states:
        lines.append(f'    {_mermaid_id(state.name)}["{state.name}"]')

    reaches_complete = any(
        rule.next_state == _COMPLETE_SENTINEL for rule in transitions.rules
    )
    if reaches_complete:
        lines.append(f'    {_COMPLETE_NODE_ID}(["{_COMPLETE_NODE_LABEL}"])')

    extra_targets = sorted(
        {
            rule.next_state
            for rule in transitions.rules
            if rule.next_state != _COMPLETE_SENTINEL and rule.next_state not in declared
        }
    )
    for name in extra_targets:
        lines.append(f'    {_mermaid_id(name)}["{name}"]')

    for rule in transitions.rules:
        source_id = _mermaid_id(rule.state)
        target_id = (
            _COMPLETE_NODE_ID
            if rule.next_state == _COMPLETE_SENTINEL
            else _mermaid_id(rule.next_state)
        )
        arrow = "-->" if rule.kind == "success" else "-.->"
        lines.append(f'    {source_id} {arrow}|"{rule.kind}"| {target_id}')
    return "\n".join(lines)


def render_execution_path(trace: ExecutionTrace) -> str:
    """The actual sequence of transitions one run took, from `trace.
    decision_trace` (already in chronological order) -- never a re-
    derivation of the static graph, only what genuinely happened.
    Produces a valid, minimal diagram even for an empty run (no states
    executed at all)."""
    lines = ["flowchart TD"]
    node_order: list[str] = []
    seen: set[str] = set()

    def _ensure_node(name: str) -> None:
        if name not in seen:
            seen.add(name)
            node_order.append(name)

    edges: list[tuple[str, str, str]] = []
    reaches_complete = False
    for step, entry in enumerate(trace.decision_trace, start=1):
        _ensure_node(entry.state_name)
        if entry.next_state_name == _COMPLETE_SENTINEL:
            reaches_complete = True
            target_id = _COMPLETE_NODE_ID
        else:
            _ensure_node(entry.next_state_name)
            target_id = _mermaid_id(entry.next_state_name)
        edges.append(
            (
                _mermaid_id(entry.state_name),
                f"{step}: {entry.outcome_kind}",
                target_id,
            )
        )

    for name in node_order:
        lines.append(f'    {_mermaid_id(name)}["{name}"]')
    if reaches_complete:
        lines.append(f'    {_COMPLETE_NODE_ID}(["{_COMPLETE_NODE_LABEL}"])')

    for source_id, label, target_id in edges:
        lines.append(f'    {source_id} -->|"{label}"| {target_id}')

    if not trace.decision_trace:
        lines.append('    empty_run["(no states executed)"]')

    return "\n".join(lines)


def render_recovery_path(trace: ExecutionTrace) -> str:
    """Only the recovery-ladder steps that actually fired -- one
    self-loop edge per non-escalate recovery attempt (the ladder
    retries the *same* state), one edge into the `Escalated` terminal
    node per `"escalate"` attempt. A run with no recovery attempts at
    all produces a valid, minimal diagram, never an empty string."""
    lines = ["flowchart TD"]
    if not trace.recovery_attempts:
        lines.append('    no_recovery["(no recovery attempts occurred)"]')
        return "\n".join(lines)

    node_order: list[str] = []
    seen: set[str] = set()
    for attempt in trace.recovery_attempts:
        if attempt.state_name not in seen:
            seen.add(attempt.state_name)
            node_order.append(attempt.state_name)

    for name in node_order:
        lines.append(f'    {_mermaid_id(name)}["{name}"]')
    if any(attempt.kind == "escalate" for attempt in trace.recovery_attempts):
        lines.append(f'    {_ESCALATED_NODE_ID}(["{_ESCALATED_NODE_LABEL}"])')

    for attempt in trace.recovery_attempts:
        source_id = _mermaid_id(attempt.state_name)
        label = f"attempt {attempt.attempt_number}: {attempt.kind}"
        if attempt.kind == "escalate":
            lines.append(f'    {source_id} -.->|"{label}"| {_ESCALATED_NODE_ID}')
        else:
            lines.append(f'    {source_id} -->|"{label}"| {source_id}')
    return "\n".join(lines)


def render_escalation_path(trace: ExecutionTrace) -> str:
    """The transitions actually taken up to and including an
    escalation -- empty (a minimal valid diagram) when the run never
    escalated at all."""
    lines = ["flowchart TD"]
    escalations = [
        attempt for attempt in trace.recovery_attempts if attempt.kind == "escalate"
    ]
    if not escalations:
        lines.append('    no_escalation["(no escalation occurred)"]')
        return "\n".join(lines)

    node_order: list[str] = []
    seen: set[str] = set()

    def _ensure_node(name: str) -> None:
        if name not in seen:
            seen.add(name)
            node_order.append(name)

    edges: list[tuple[str, str, str]] = []
    for step, entry in enumerate(trace.decision_trace, start=1):
        if entry.next_state_name == _COMPLETE_SENTINEL:
            continue
        _ensure_node(entry.state_name)
        _ensure_node(entry.next_state_name)
        edges.append(
            (entry.state_name, f"{step}: {entry.outcome_kind}", entry.next_state_name)
        )

    for name in node_order:
        lines.append(f'    {_mermaid_id(name)}["{name}"]')
    lines.append(f'    {_ESCALATED_NODE_ID}(["{_ESCALATED_NODE_LABEL}"])')

    for source, label, target in edges:
        lines.append(f'    {_mermaid_id(source)} -->|"{label}"| {_mermaid_id(target)}')
    for attempt in escalations:
        label = f"escalate (attempt {attempt.attempt_number})"
        lines.append(
            f'    {_mermaid_id(attempt.state_name)} -.->|"{label}"| {_ESCALATED_NODE_ID}'
        )

    return "\n".join(lines)
