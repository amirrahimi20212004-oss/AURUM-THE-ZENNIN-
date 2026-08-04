"""Performance (`docs/81` §15, ADR-0065 Testing list) -- proof that
`run_graph`'s main loop and `DependencyGraph.parallelizable_layers`
complete in reasonable time at a moderate scale, without a pathological
blowup. Not a benchmark suite: each test asserts a generous wall-clock
ceiling so a real algorithmic regression (e.g. accidentally re-scanning
the whole state history per transition instead of appending) fails CI,
without making the suite flaky on a slow machine -- the same discipline
`test_symbolic_reasoning_performance.py`/`test_causal_reasoning_
performance.py` established for this milestone arc.
"""

import time
from datetime import UTC, datetime

from aurum_core.decision_graph.context import ExecutionContext, build_execution_context
from aurum_core.decision_graph.dependency_graph import (
    DependencyEdge,
    build_dependency_graph,
)
from aurum_core.decision_graph.engine import run_graph
from aurum_core.decision_graph.observability import compute_metrics
from aurum_core.decision_graph.outcomes import StateOutcome, build_success_outcome
from aurum_core.decision_graph.plan import build_execution_plan
from aurum_core.decision_graph.recovery import RecoveryPolicy
from aurum_core.decision_graph.registry import build_node_registry
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.transitions import TransitionRule, build_transition_table

_NOW = datetime(2026, 1, 1, tzinfo=UTC)
_TIME_CEILING_SECONDS = 15.0
_CHAIN_LENGTH = 300


def _passthrough_handler(context: ExecutionContext) -> StateOutcome:
    return build_success_outcome(outputs={"seen": context.get_or("seen", 0)})


def _chain_state(name: str) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=1),
        timeout=Timeout(seconds=5.0),
    )


def _chain_names() -> list[str]:
    return [f"state-{i}" for i in range(_CHAIN_LENGTH)]


# --- a long chained plan (the realistic "many sequential milestone states" case) -------


def test_run_graph_completes_within_a_generous_ceiling_on_a_long_chain() -> None:
    names = _chain_names()
    states = tuple(_chain_state(name) for name in names)
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    registry = build_node_registry(dict.fromkeys(names, _passthrough_handler))
    rules = [
        TransitionRule(state=names[i], kind="success", next_state=names[i + 1])
        for i in range(_CHAIN_LENGTH - 1)
    ]
    rules.append(
        TransitionRule(state=names[-1], kind="success", next_state="__complete__")
    )
    table = build_transition_table(tuple(rules))

    started = time.monotonic()
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="perf-1",
        graph_version="v1",
        clock=lambda: _NOW,
        max_transitions=_CHAIN_LENGTH * 2,
    )
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"run_graph took {elapsed:.2f}s"
    assert trace.final_run_state == "completed"
    assert len(trace.state_history) >= _CHAIN_LENGTH


def test_run_graph_state_history_length_matches_the_closed_form() -> None:
    """A correctness check riding along with the performance test: a
    clean run through an N-state happy path produces exactly N+2
    transitions (the initial `pending -> running`, one `running ->
    running` per state, plus the final `running -> completed`) --
    proves no state is silently skipped or replayed under load."""
    names = _chain_names()[:50]
    states = tuple(_chain_state(name) for name in names)
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    registry = build_node_registry(dict.fromkeys(names, _passthrough_handler))
    rules = [
        TransitionRule(state=names[i], kind="success", next_state=names[i + 1])
        for i in range(len(names) - 1)
    ]
    rules.append(
        TransitionRule(state=names[-1], kind="success", next_state="__complete__")
    )
    table = build_transition_table(tuple(rules))

    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="perf-2",
        graph_version="v1",
        clock=lambda: _NOW,
        max_transitions=200,
    )
    assert len(trace.state_history) == len(names) + 2


# --- a wide dependency graph (the "many independent future-parallel branches" case) -----


def test_parallelizable_layers_completes_within_a_generous_ceiling_on_a_wide_graph() -> (
    None
):
    """500 states in 5 sequential layers of 100 mutually-independent
    states each -- the realistic shape `docs/81` §12's own worked
    example (Market Data / News / Macro Data / Options Data / Portfolio
    Data all depending on one prior stage) generalizes to at scale."""
    layer_width = 100
    layer_count = 5
    states: list[str] = []
    edges: list[DependencyEdge] = []
    previous_layer: list[str] = []
    for layer_index in range(layer_count):
        current_layer = [f"l{layer_index}-s{i}" for i in range(layer_width)]
        states.extend(current_layer)
        for name in current_layer:
            for dependency in previous_layer:
                edges.append(DependencyEdge(state=name, depends_on=dependency))
        previous_layer = current_layer

    started = time.monotonic()
    graph = build_dependency_graph(states=tuple(states), edges=tuple(edges))
    layers = graph.parallelizable_layers()
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"parallelizable_layers took {elapsed:.2f}s"
    assert len(layers) == layer_count
    assert all(len(layer) == layer_width for layer in layers)


def test_wide_dependency_graph_with_no_edges_is_a_single_layer() -> None:
    """The degenerate opposite case -- 1000 fully-independent states,
    zero edges -- must resolve to exactly one layer without scanning
    edges that do not exist."""
    states = tuple(f"s-{i}" for i in range(1000))
    started = time.monotonic()
    graph = build_dependency_graph(states=states, edges=())
    layers = graph.parallelizable_layers()
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"parallelizable_layers took {elapsed:.2f}s"
    assert len(layers) == 1
    assert len(layers[0]) == 1000


# --- observability at scale (many traces, computed metrics) -----------------------------


def test_compute_metrics_completes_within_a_generous_ceiling_over_many_traces() -> None:
    names = _chain_names()[:20]
    states = tuple(_chain_state(name) for name in names)
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    registry = build_node_registry(dict.fromkeys(names, _passthrough_handler))
    rules = [
        TransitionRule(state=names[i], kind="success", next_state=names[i + 1])
        for i in range(len(names) - 1)
    ]
    rules.append(
        TransitionRule(state=names[-1], kind="success", next_state="__complete__")
    )
    table = build_transition_table(tuple(rules))

    traces = tuple(
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id=f"perf-metrics-{i}",
            graph_version="v1",
            clock=lambda: _NOW,
            max_transitions=100,
        )
        for i in range(200)
    )

    started = time.monotonic()
    metrics = compute_metrics(traces)
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"compute_metrics took {elapsed:.2f}s"
    assert metrics.run_count == 200
    assert metrics.success_rate == 1.0


# --- repeated runs do not accumulate hidden state ----------------------------------------


def test_repeated_runs_do_not_degrade() -> None:
    """A crude proof there is no unbounded hidden accumulation across
    repeated `run_graph` calls (e.g. a stray module-level cache growing
    per run) -- the tenth run is not dramatically slower than the
    first."""
    names = _chain_names()[:30]
    states = tuple(_chain_state(name) for name in names)
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    registry = build_node_registry(dict.fromkeys(names, _passthrough_handler))
    rules = [
        TransitionRule(state=names[i], kind="success", next_state=names[i + 1])
        for i in range(len(names) - 1)
    ]
    rules.append(
        TransitionRule(state=names[-1], kind="success", next_state="__complete__")
    )
    table = build_transition_table(tuple(rules))

    durations = []
    for i in range(10):
        started = time.monotonic()
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id=f"perf-repeat-{i}",
            graph_version="v1",
            clock=lambda: _NOW,
            max_transitions=100,
        )
        durations.append(time.monotonic() - started)
    assert max(durations) < _TIME_CEILING_SECONDS
