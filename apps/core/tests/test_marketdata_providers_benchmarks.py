"""`marketdata.providers.benchmarks` tests (Milestone 7 Part G). Every
function measures something real (`time.perf_counter`, `resource.
getrusage`) — these tests assert shape/invariants, not exact timing
values (wall-clock measurements are inherently non-deterministic).
"""

from decimal import Decimal

import pytest

from aurum_core.marketdata.providers.benchmarks import (
    QueueDepthTracker,
    measure_cpu_time_seconds,
    measure_memory_usage_kb,
    measure_operation_latency,
    measure_throughput,
)


def test_measure_throughput_reports_positive_rate() -> None:
    result = measure_throughput(name="ingest", unit="bars_per_second", work=lambda: 100)
    assert result.name == "ingest"
    assert result.unit == "bars_per_second"
    assert result.sample_count == 100
    assert result.value >= 0


def test_measure_operation_latency_runs_operation_n_times() -> None:
    calls = []
    result = measure_operation_latency(
        name="op", operation=lambda: calls.append(1), iterations=5
    )
    assert len(calls) == 5
    assert result.sample_count == 5
    assert result.value >= 0


def test_measure_operation_latency_rejects_zero_iterations() -> None:
    with pytest.raises(ValueError):
        measure_operation_latency(name="op", operation=lambda: None, iterations=0)


def test_measure_memory_usage_kb_is_positive() -> None:
    result = measure_memory_usage_kb()
    assert result.unit == "kilobytes"
    assert result.value > 0


def test_measure_cpu_time_seconds_is_non_negative() -> None:
    result = measure_cpu_time_seconds()
    assert result.unit == "seconds"
    assert result.value >= 0


def test_queue_depth_tracker_tracks_max_and_current_depth() -> None:
    tracker = QueueDepthTracker()
    tracker.enqueue("a")
    tracker.enqueue("b")
    assert tracker.current_depth == 2
    assert tracker.max_depth_observed == 2
    tracker.dequeue()
    assert tracker.current_depth == 1
    assert tracker.max_depth_observed == 2  # high-water mark, not current


def test_queue_depth_tracker_as_benchmark_result() -> None:
    tracker = QueueDepthTracker()
    tracker.enqueue("a")
    result = tracker.as_benchmark_result()
    assert result.value == Decimal(1)
    assert result.metadata["current_depth"] == "1"
