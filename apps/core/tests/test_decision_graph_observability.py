"""Observability (`docs/81` §14, ADR-0065)."""

from datetime import UTC, datetime, timedelta

from aurum_core.decision_graph.observability import (
    GraphMetrics,
    compute_metrics,
    node_runtime_stats_sort_key,
)
from aurum_core.decision_graph.state_machine import TransitionRecord
from aurum_core.decision_graph.trace import (
    ExecutionTrace,
    RecoveryAttempt,
    StateExecutionRecord,
)

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _trace(
    *,
    final_run_state: str = "completed",
    duration_seconds: float = 10.0,
    records: tuple[TransitionRecord, ...] = (),
    recovery_attempts: tuple[RecoveryAttempt, ...] = (),
    execution_records: tuple[StateExecutionRecord, ...] = (),
) -> ExecutionTrace:
    return ExecutionTrace(
        run_id="run-1",
        graph_version="v1",
        final_run_state=final_run_state,  # type: ignore[arg-type]
        state_history=records,
        started_at=_NOW,
        completed_at=_NOW + timedelta(seconds=duration_seconds),
        metrics={},
        recovery_attempts=recovery_attempts,
        execution_records=execution_records,
    )


def test_compute_metrics_of_no_traces_is_all_zero() -> None:
    metrics = compute_metrics(())
    assert metrics.run_count == 0
    assert metrics.average_runtime_seconds == 0.0
    assert metrics.node_runtime == ()
    assert metrics.success_rate == 0.0


def test_run_count() -> None:
    metrics = compute_metrics((_trace(), _trace()))
    assert metrics.run_count == 2


def test_average_runtime_seconds() -> None:
    metrics = compute_metrics(
        (_trace(duration_seconds=10.0), _trace(duration_seconds=20.0))
    )
    assert metrics.average_runtime_seconds == 15.0


def test_average_runtime_seconds_ignores_incomplete_runs() -> None:
    incomplete = ExecutionTrace(
        run_id="r",
        graph_version="v",
        final_run_state="running",
        state_history=(),
        started_at=_NOW,
        completed_at=None,
        metrics={},
    )
    metrics = compute_metrics((_trace(duration_seconds=10.0), incomplete))
    assert metrics.average_runtime_seconds == 10.0


def test_success_rate_all_success() -> None:
    metrics = compute_metrics(
        (_trace(final_run_state="completed"), _trace(final_run_state="completed"))
    )
    assert metrics.success_rate == 1.0


def test_success_rate_mixed() -> None:
    metrics = compute_metrics(
        (_trace(final_run_state="completed"), _trace(final_run_state="escalated"))
    )
    assert metrics.success_rate == 0.5


def test_failure_count_counts_failed_and_escalated() -> None:
    traces = (
        _trace(final_run_state="completed"),
        _trace(final_run_state="failed"),
        _trace(final_run_state="escalated"),
    )
    metrics = compute_metrics(traces)
    assert metrics.failure_count == 2


def test_transition_count_sums_state_history_lengths() -> None:
    record = TransitionRecord(
        from_state="pending",
        to_state="running",
        state_name=None,
        at=_NOW,
        duration_seconds=None,
    )
    metrics = compute_metrics(
        (_trace(records=(record, record)), _trace(records=(record,)))
    )
    assert metrics.transition_count == 3


def test_recovery_frequency_counts_runs_with_any_recovery_attempt() -> None:
    attempt = RecoveryAttempt(
        state_name="x", kind="retry", attempt_number=1, succeeded=True, at=_NOW
    )
    metrics = compute_metrics(
        (_trace(recovery_attempts=(attempt,)), _trace(recovery_attempts=()))
    )
    assert metrics.recovery_frequency == 0.5


def test_recovery_frequency_zero_when_no_run_recovered() -> None:
    metrics = compute_metrics((_trace(), _trace()))
    assert metrics.recovery_frequency == 0.0


def test_total_retry_count_takes_the_highest_recorded_value_per_state() -> None:
    """`TransitionRecord.retry_count` is cumulative -- summing every
    reading would double-count; only the final reading per state
    counts."""
    r1 = TransitionRecord(
        from_state="failed",
        to_state="recovered",
        state_name="x",
        at=_NOW,
        duration_seconds=None,
        retry_count=1,
    )
    r2 = TransitionRecord(
        from_state="recovered",
        to_state="running",
        state_name="x",
        at=_NOW,
        duration_seconds=None,
        retry_count=1,
    )
    r3 = TransitionRecord(
        from_state="running",
        to_state="failed",
        state_name="x",
        at=_NOW,
        duration_seconds=1.0,
        retry_count=1,
    )
    r4 = TransitionRecord(
        from_state="failed",
        to_state="recovered",
        state_name="x",
        at=_NOW,
        duration_seconds=None,
        retry_count=2,
    )
    metrics = compute_metrics((_trace(records=(r1, r2, r3, r4)),))
    assert metrics.total_retry_count == 2


def test_total_retry_count_sums_across_distinct_states() -> None:
    r1 = TransitionRecord(
        from_state="failed",
        to_state="recovered",
        state_name="x",
        at=_NOW,
        duration_seconds=None,
        retry_count=1,
    )
    r2 = TransitionRecord(
        from_state="failed",
        to_state="recovered",
        state_name="y",
        at=_NOW,
        duration_seconds=None,
        retry_count=2,
    )
    metrics = compute_metrics((_trace(records=(r1, r2)),))
    assert metrics.total_retry_count == 3


def test_node_runtime_only_counts_completion_records() -> None:
    """A `duration_seconds=None` record (e.g. a recovery-driven resume)
    must not contribute to a node's own average runtime."""
    completion = TransitionRecord(
        from_state="running",
        to_state="running",
        state_name="x",
        at=_NOW,
        duration_seconds=2.0,
    )
    resume = TransitionRecord(
        from_state="recovered",
        to_state="running",
        state_name="x",
        at=_NOW,
        duration_seconds=None,
    )
    metrics = compute_metrics((_trace(records=(completion, resume)),))
    assert len(metrics.node_runtime) == 1
    assert metrics.node_runtime[0].state_name == "x"
    assert metrics.node_runtime[0].average_seconds == 2.0
    assert metrics.node_runtime[0].run_count == 1


def test_node_runtime_averages_across_multiple_completions() -> None:
    r1 = TransitionRecord(
        from_state="running",
        to_state="running",
        state_name="x",
        at=_NOW,
        duration_seconds=2.0,
    )
    r2 = TransitionRecord(
        from_state="running",
        to_state="running",
        state_name="x",
        at=_NOW,
        duration_seconds=4.0,
    )
    metrics = compute_metrics((_trace(records=(r1,)), _trace(records=(r2,))))
    assert metrics.node_runtime[0].average_seconds == 3.0
    assert metrics.node_runtime[0].run_count == 2


def test_node_runtime_is_sorted_by_state_name() -> None:
    r1 = TransitionRecord(
        from_state="running",
        to_state="running",
        state_name="z",
        at=_NOW,
        duration_seconds=1.0,
    )
    r2 = TransitionRecord(
        from_state="running",
        to_state="running",
        state_name="a",
        at=_NOW,
        duration_seconds=1.0,
    )
    metrics = compute_metrics((_trace(records=(r1, r2)),))
    assert [n.state_name for n in metrics.node_runtime] == ["a", "z"]


def test_node_runtime_stats_sort_key_is_state_name() -> None:
    stats = compute_metrics(
        (
            _trace(
                records=(
                    TransitionRecord(
                        from_state="running",
                        to_state="running",
                        state_name="x",
                        at=_NOW,
                        duration_seconds=1.0,
                    ),
                )
            ),
        )
    ).node_runtime[0]
    assert node_runtime_stats_sort_key(stats) == "x"


# --- immutability ------------------------------------------------------------------------


def test_graph_metrics_is_frozen() -> None:
    import pytest

    metrics = compute_metrics(())
    with pytest.raises(AttributeError):
        metrics.run_count = 1  # type: ignore[misc]


def test_graph_metrics_is_a_graph_metrics_instance() -> None:
    assert isinstance(compute_metrics(()), GraphMetrics)


# --- Milestone 63: transition latency, retry/escalation frequency, failure rate, depth --------


def test_compute_metrics_of_no_traces_zeroes_the_new_fields() -> None:
    metrics = compute_metrics(())
    assert metrics.transition_latency_average_seconds == 0.0
    assert metrics.retry_frequency == 0.0
    assert metrics.escalation_frequency == 0.0
    assert metrics.failure_rate == 0.0
    assert metrics.average_graph_depth == 0.0


def test_transition_latency_average_seconds_across_consecutive_transitions() -> None:
    r1 = TransitionRecord(
        from_state="pending",
        to_state="running",
        state_name=None,
        at=_NOW,
        duration_seconds=None,
    )
    r2 = TransitionRecord(
        from_state="running",
        to_state="running",
        state_name="x",
        at=_NOW + timedelta(seconds=3.0),
        duration_seconds=3.0,
    )
    r3 = TransitionRecord(
        from_state="running",
        to_state="completed",
        state_name="x",
        at=_NOW + timedelta(seconds=9.0),
        duration_seconds=6.0,
    )
    metrics = compute_metrics((_trace(records=(r1, r2, r3)),))
    assert metrics.transition_latency_average_seconds == 4.5


def test_transition_latency_zero_when_fewer_than_two_transitions() -> None:
    r1 = TransitionRecord(
        from_state="pending",
        to_state="running",
        state_name=None,
        at=_NOW,
        duration_seconds=None,
    )
    metrics = compute_metrics((_trace(records=(r1,)),))
    assert metrics.transition_latency_average_seconds == 0.0


def test_retry_frequency_counts_only_runs_with_a_retry_kind_attempt() -> None:
    retry_attempt = RecoveryAttempt(
        state_name="x", kind="retry", attempt_number=1, succeeded=True, at=_NOW
    )
    escalate_only_attempt = RecoveryAttempt(
        state_name="y", kind="escalate", attempt_number=1, succeeded=False, at=_NOW
    )
    metrics = compute_metrics(
        (
            _trace(recovery_attempts=(retry_attempt,)),
            _trace(recovery_attempts=(escalate_only_attempt,)),
        )
    )
    assert metrics.retry_frequency == 0.5


def test_escalation_frequency_counts_runs_that_ended_escalated() -> None:
    metrics = compute_metrics(
        (
            _trace(final_run_state="completed"),
            _trace(final_run_state="escalated"),
        )
    )
    assert metrics.escalation_frequency == 0.5


def test_failure_rate_matches_failure_count_over_run_count() -> None:
    metrics = compute_metrics(
        (
            _trace(final_run_state="completed"),
            _trace(final_run_state="failed"),
            _trace(final_run_state="escalated"),
            _trace(final_run_state="completed"),
        )
    )
    assert metrics.failure_rate == 0.5
    assert metrics.failure_rate == metrics.failure_count / metrics.run_count


def test_average_graph_depth_is_execution_record_count_averaged() -> None:
    record = StateExecutionRecord(
        state_name="x", inputs={}, outputs={}, metrics={}, success=True, at=_NOW
    )
    metrics = compute_metrics(
        (
            _trace(execution_records=(record, record, record)),
            _trace(execution_records=(record,)),
        )
    )
    assert metrics.average_graph_depth == 2.0
