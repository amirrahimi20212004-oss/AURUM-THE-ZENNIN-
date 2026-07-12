"""`marketdata.providers.latency` tests (Milestone 7 Parts B, G). Pure
functions — no database required.
"""

from decimal import Decimal

import pytest

from aurum_core.marketdata.providers.latency import LatencySample, summarize_latency


def _sample(provider_id: str, operation: str, latency_ms: str) -> LatencySample:
    return LatencySample(
        provider_id=provider_id, operation=operation, latency_ms=Decimal(latency_ms)
    )


def test_latency_sample_rejects_negative_latency() -> None:
    with pytest.raises(ValueError):
        LatencySample(provider_id="p1", operation="fetch", latency_ms=Decimal("-1"))


def test_summarize_latency_single_sample() -> None:
    stats = summarize_latency(
        [_sample("p1", "fetch", "100")], provider_id="p1", operation="fetch"
    )
    assert stats.sample_count == 1
    assert stats.min_ms == stats.max_ms == stats.mean_ms == Decimal("100")
    assert stats.p50_ms == stats.p95_ms == stats.p99_ms == Decimal("100")


def test_summarize_latency_computes_min_max_mean() -> None:
    samples = [_sample("p1", "fetch", v) for v in ("10", "20", "30")]
    stats = summarize_latency(samples, provider_id="p1", operation="fetch")
    assert stats.sample_count == 3
    assert stats.min_ms == Decimal("10")
    assert stats.max_ms == Decimal("30")
    assert stats.mean_ms == Decimal("20")


def test_summarize_latency_filters_by_provider_and_operation() -> None:
    samples = [
        _sample("p1", "fetch", "10"),
        _sample("p1", "heartbeat", "999"),
        _sample("p2", "fetch", "999"),
    ]
    stats = summarize_latency(samples, provider_id="p1", operation="fetch")
    assert stats.sample_count == 1
    assert stats.mean_ms == Decimal("10")


def test_summarize_latency_raises_when_no_matching_samples() -> None:
    with pytest.raises(ValueError):
        summarize_latency([], provider_id="p1", operation="fetch")


def test_summarize_latency_p99_uses_nearest_rank() -> None:
    samples = [_sample("p1", "fetch", str(v)) for v in range(1, 101)]  # 1..100
    stats = summarize_latency(samples, provider_id="p1", operation="fetch")
    assert stats.p50_ms == Decimal("50")
    assert stats.p95_ms == Decimal("95")
    assert stats.p99_ms == Decimal("99")
