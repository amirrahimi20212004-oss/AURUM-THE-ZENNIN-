"""Provider latency statistics (Milestone 7 Parts B, G).

`record_latency_sample` accumulates raw, already-observed measurements
(never measures anything itself — the caller times its own request);
`summarize_latency` reduces a batch to deterministic percentile/mean
statistics. Percentiles use nearest-rank on a sorted copy — simple,
reproducible, no interpolation-method ambiguity to document.
"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class LatencySample:
    provider_id: str
    operation: str
    """Free-text label for what was timed (e.g. `"fetch_historical_bars"`,
    `"heartbeat"`) — never interpreted, only grouped on."""
    latency_ms: Decimal

    def __post_init__(self) -> None:
        if self.latency_ms < 0:
            raise ValueError("latency_ms must be >= 0")


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderLatencyStatistics:
    provider_id: str
    operation: str
    sample_count: int
    min_ms: Decimal
    max_ms: Decimal
    mean_ms: Decimal
    p50_ms: Decimal
    p95_ms: Decimal
    p99_ms: Decimal


def _percentile(sorted_values: list[Decimal], fraction: Decimal) -> Decimal:
    """Nearest-rank percentile: index = ceil(fraction * n) - 1, clamped."""
    n = len(sorted_values)
    if n == 1:
        return sorted_values[0]
    rank = int((fraction * Decimal(n)).to_integral_value(rounding="ROUND_CEILING"))
    index = max(0, min(rank - 1, n - 1))
    return sorted_values[index]


def summarize_latency(
    samples: list[LatencySample], *, provider_id: str, operation: str
) -> ProviderLatencyStatistics:
    relevant = [
        s for s in samples if s.provider_id == provider_id and s.operation == operation
    ]
    if not relevant:
        raise ValueError(
            f"no latency samples for provider_id={provider_id!r} operation={operation!r}"
        )
    values = sorted(s.latency_ms for s in relevant)
    total = sum(values, Decimal(0))
    return ProviderLatencyStatistics(
        provider_id=provider_id,
        operation=operation,
        sample_count=len(values),
        min_ms=values[0],
        max_ms=values[-1],
        mean_ms=total / Decimal(len(values)),
        p50_ms=_percentile(values, Decimal("0.50")),
        p95_ms=_percentile(values, Decimal("0.95")),
        p99_ms=_percentile(values, Decimal("0.99")),
    )
