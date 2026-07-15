"""`feature_mining.engine` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.feature_mining.cache import FeatureCache
from aurum_core.feature_mining.engine import compute_feature, compute_feature_set
from aurum_core.feature_mining.exceptions import UnknownFeatureError
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(index: int, close: Decimal) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=close,
        high=close + Decimal("1"),
        low=close - Decimal("1"),
        close=close,
    )


def _context(n: int, **overrides: object) -> FeatureComputationContext:
    bars = tuple(_bar(i, Decimal(str(100 + i))) for i in range(n))
    base: dict[str, object] = {
        "bars": bars,
        "instrument": "XAUUSD",
        "timeframe": "H1",
        "evaluation_time": bars[-1].timestamp,
    }
    base.update(overrides)
    return FeatureComputationContext(**base)  # type: ignore[arg-type]


def test_compute_feature_raises_on_unknown_feature() -> None:
    with pytest.raises(UnknownFeatureError):
        compute_feature(feature_id="FM-UNKNOWN-001", version="v1", context=_context(25))


def test_compute_feature_returns_immutable_result_with_quality_and_fingerprint() -> (
    None
):
    result = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=_context(25)
    )
    assert result.status == "OK"
    assert result.feature_id == "FM-STAT-001"
    assert result.version == "v1"
    assert result.reproducibility_fingerprint
    assert result.quality.quality_state == "GOOD"


def test_compute_feature_is_reproducible() -> None:
    context = _context(25)
    result_a = compute_feature(feature_id="FM-STAT-001", version="v1", context=context)
    result_b = compute_feature(feature_id="FM-STAT-001", version="v1", context=context)
    assert result_a.value == result_b.value
    assert result_a.reproducibility_fingerprint == result_b.reproducibility_fingerprint


def test_fingerprint_differs_when_bars_differ() -> None:
    result_a = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=_context(25)
    )
    result_b = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=_context(26)
    )
    assert result_a.reproducibility_fingerprint != result_b.reproducibility_fingerprint


def test_compute_feature_set_computes_every_request() -> None:
    context = _context(25)
    results = compute_feature_set(
        requests=(("FM-STAT-001", "v1"), ("FM-STAT-002", "v1")), context=context
    )
    assert len(results) == 2
    assert {r.feature_id for r in results} == {"FM-STAT-001", "FM-STAT-002"}


def test_compute_feature_with_cache_requires_dataset_fingerprint() -> None:
    cache = FeatureCache()
    context = _context(25)  # no dataset_fingerprint
    with pytest.raises(ValueError, match="dataset_fingerprint"):
        compute_feature(
            feature_id="FM-STAT-001", version="v1", context=context, cache=cache
        )


def test_compute_feature_with_cache_hits_on_identical_key() -> None:
    cache = FeatureCache()
    context = _context(25, dataset_fingerprint="fp-1")
    first = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=context, cache=cache
    )
    second = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=context, cache=cache
    )
    assert first is second
    assert len(cache) == 1


def test_compute_feature_with_cache_misses_on_different_fingerprint() -> None:
    cache = FeatureCache()
    context_a = _context(25, dataset_fingerprint="fp-1")
    context_b = _context(25, dataset_fingerprint="fp-2")
    first = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=context_a, cache=cache
    )
    second = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=context_b, cache=cache
    )
    assert first is not second
    assert len(cache) == 2


def test_compute_feature_warmup_status_never_calls_the_feature_body() -> None:
    context = _context(2)  # far below FM-STAT-001's warmup_length of 20
    result = compute_feature(feature_id="FM-STAT-001", version="v1", context=context)
    assert result.status == "WARMUP"
    assert result.value is None
