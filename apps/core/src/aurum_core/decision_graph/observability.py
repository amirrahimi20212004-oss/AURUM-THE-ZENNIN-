"""Observability (`docs/81` §14) -- metrics computed purely from one or
more already-recorded `ExecutionTrace`s: average runtime, per-node
runtime, retry count, failure count, success rate, transition count,
recovery frequency -- the milestone's own required metric list,
verbatim. A pure reporting layer; nothing here measures anything
itself or reads the clock.
"""

from dataclasses import dataclass

from aurum_core.decision_graph.trace import ExecutionTrace


@dataclass(frozen=True, slots=True, kw_only=True)
class NodeRuntimeStats:
    state_name: str
    average_seconds: float
    run_count: int


def node_runtime_stats_sort_key(stats: NodeRuntimeStats) -> str:
    return stats.state_name


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphMetrics:
    """`docs/81` §14. Every named metric the milestone requires,
    computed directly from the supplied traces -- `0`/empty for every
    field when no trace is supplied, never a fabricated placeholder
    value."""

    run_count: int
    average_runtime_seconds: float
    node_runtime: tuple[NodeRuntimeStats, ...]
    total_retry_count: int
    failure_count: int
    success_rate: float
    transition_count: int
    recovery_frequency: float


def _total_retries_in_trace(trace: ExecutionTrace) -> int:
    """The final (highest) recorded retry count per state within one
    trace, summed -- `TransitionRecord.retry_count` is a running
    cumulative count per state, so the *last* value recorded for each
    state is that state's own total, never the sum of every
    intermediate reading (which would double-count)."""
    highest_by_state: dict[str, int] = {}
    for record in trace.state_history:
        if record.state_name is None:
            continue
        highest_by_state[record.state_name] = max(
            highest_by_state.get(record.state_name, 0), record.retry_count
        )
    return sum(highest_by_state.values())


def compute_metrics(traces: tuple[ExecutionTrace, ...]) -> GraphMetrics:
    """`docs/81` §14. Every named metric, computed directly from
    `traces` -- no state is re-run, nothing is estimated."""
    if not traces:
        return GraphMetrics(
            run_count=0,
            average_runtime_seconds=0.0,
            node_runtime=(),
            total_retry_count=0,
            failure_count=0,
            success_rate=0.0,
            transition_count=0,
            recovery_frequency=0.0,
        )

    completed_times: list[float] = []
    for trace in traces:
        execution_time = trace.execution_time_seconds()
        if execution_time is not None:
            completed_times.append(execution_time)
    average_runtime = (
        sum(completed_times) / len(completed_times) if completed_times else 0.0
    )

    per_state_durations: dict[str, list[float]] = {}
    transition_count = 0
    for trace in traces:
        transition_count += len(trace.state_history)
        for record in trace.state_history:
            if record.state_name is not None and record.duration_seconds is not None:
                per_state_durations.setdefault(record.state_name, []).append(
                    record.duration_seconds
                )

    node_runtime = tuple(
        NodeRuntimeStats(
            state_name=name,
            average_seconds=sum(durations) / len(durations),
            run_count=len(durations),
        )
        for name, durations in sorted(per_state_durations.items())
    )

    total_retry_count = sum(_total_retries_in_trace(t) for t in traces)
    failure_count = sum(
        1 for t in traces if t.final_run_state in ("failed", "escalated")
    )
    success_count = sum(1 for t in traces if t.final_run_state == "completed")
    success_rate = success_count / len(traces)
    recovery_frequency = sum(1 for t in traces if t.recovery_attempts) / len(traces)

    return GraphMetrics(
        run_count=len(traces),
        average_runtime_seconds=average_runtime,
        node_runtime=node_runtime,
        total_retry_count=total_retry_count,
        failure_count=failure_count,
        success_rate=success_rate,
        transition_count=transition_count,
        recovery_frequency=recovery_frequency,
    )
