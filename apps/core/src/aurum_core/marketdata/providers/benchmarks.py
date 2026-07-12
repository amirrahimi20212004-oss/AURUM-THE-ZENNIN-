"""Deterministic performance benchmarking (Milestone 7 Part G).

"Deterministic" here means the *methodology* is reproducible (the same
workload measured the same way, every time) — not that wall-clock
timings themselves are bit-identical across machines or runs, which is
not physically possible for real I/O/CPU measurement. Every function
below measures something real (`time.perf_counter`, `resource.
getrusage`) over a caller-supplied, already-constructed workload; none
fabricates a number. Provider/stream latency specifically reuse
`providers.latency`'s `LatencySample`/`summarize_latency` rather than
duplicating that logic — "measure provider latency" and "measure stream
latency" (Part G) are applications of that module, not new mechanisms.
"""

import resource
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from time import perf_counter


@dataclass(frozen=True, slots=True, kw_only=True)
class BenchmarkResult:
    name: str
    unit: str
    value: Decimal
    sample_count: int
    metadata: dict[str, str] = field(default_factory=dict)


def _rate_per_second(*, count: int, elapsed_seconds: Decimal) -> Decimal:
    if elapsed_seconds <= 0:
        raise ValueError("elapsed_seconds must be > 0 to compute a rate")
    return Decimal(count) / elapsed_seconds


def measure_throughput(
    *, name: str, unit: str, work: Callable[[], int]
) -> BenchmarkResult:
    """Times `work()` (which performs and returns a count of units
    processed, e.g. bars ingested or candles replayed) and reports a
    per-second rate. Used for ingestion throughput and replay
    throughput alike — both are "run this real workload, count what it
    processed, divide by elapsed time.\" """
    start = perf_counter()
    count = work()
    elapsed = Decimal(str(perf_counter() - start))
    rate = (
        _rate_per_second(count=count, elapsed_seconds=elapsed)
        if elapsed > 0
        else Decimal(count)
    )
    return BenchmarkResult(
        name=name,
        unit=unit,
        value=rate,
        sample_count=count,
        metadata={"elapsed_seconds": str(elapsed)},
    )


def measure_operation_latency(
    *, name: str, operation: Callable[[], None], iterations: int
) -> BenchmarkResult:
    """Times `operation()` `iterations` times (e.g. one database round
    trip, one candle's worth of pipeline processing) and reports the
    mean latency in milliseconds. Use `providers.latency.
    summarize_latency` on the individual samples if percentile detail
    (not just a mean) is needed."""
    if iterations < 1:
        raise ValueError("iterations must be >= 1")
    total_seconds = Decimal(0)
    for _ in range(iterations):
        start = perf_counter()
        operation()
        total_seconds += Decimal(str(perf_counter() - start))
    mean_ms = (total_seconds / Decimal(iterations)) * Decimal(1000)
    return BenchmarkResult(
        name=name, unit="milliseconds_mean", value=mean_ms, sample_count=iterations
    )


def measure_memory_usage_kb() -> BenchmarkResult:
    """Peak resident set size for this process so far, via the stdlib
    `resource` module (no new dependency) — `ru_maxrss` is kilobytes on
    Linux, bytes on macOS/BSD; this project's dev/CI environment is
    Linux (docs/00 §14), so kilobytes is reported as-is without a
    platform correction that would itself need verifying on every
    target OS."""
    peak_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return BenchmarkResult(
        name="peak_memory_usage",
        unit="kilobytes",
        value=Decimal(peak_kb),
        sample_count=1,
    )


def measure_cpu_time_seconds() -> BenchmarkResult:
    """Total user+system CPU time consumed by this process so far."""
    usage = resource.getrusage(resource.RUSAGE_SELF)
    total = Decimal(str(usage.ru_utime + usage.ru_stime))
    return BenchmarkResult(name="cpu_time", unit="seconds", value=total, sample_count=1)


@dataclass(slots=True)
class QueueDepthTracker:
    """A minimal, real (not simulated) bounded-queue depth tracker for a
    future live-stream consumer (Part D/G) — measures actual queue
    occupancy as items are enqueued/dequeued, not an estimate."""

    _queue: deque[object] = field(default_factory=deque)
    _max_depth_observed: int = 0

    def enqueue(self, item: object) -> None:
        self._queue.append(item)
        self._max_depth_observed = max(self._max_depth_observed, len(self._queue))

    def dequeue(self) -> object:
        return self._queue.popleft()

    @property
    def current_depth(self) -> int:
        return len(self._queue)

    @property
    def max_depth_observed(self) -> int:
        return self._max_depth_observed

    def as_benchmark_result(self) -> BenchmarkResult:
        return BenchmarkResult(
            name="queue_depth",
            unit="items",
            value=Decimal(self.max_depth_observed),
            sample_count=1,
            metadata={"current_depth": str(self.current_depth)},
        )
