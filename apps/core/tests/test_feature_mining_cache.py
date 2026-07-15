"""`feature_mining.cache` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.feature_mining.cache import FeatureCache, FeatureCacheKey
from aurum_core.feature_mining.feature import FeatureResult
from aurum_core.feature_mining.quality import FeatureQuality

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _result(value: Decimal) -> FeatureResult:
    return FeatureResult(
        feature_id="FM-TEST-001",
        version="v1",
        instrument="XAUUSD",
        timeframe="H1",
        evaluation_time=_T0,
        value=value,
        status="OK",
        reasons=(),
        reproducibility_fingerprint="deadbeef",
        computed_at=_T0,
        quality=FeatureQuality(
            availability=Decimal(1),
            stability=Decimal(1),
            coverage=Decimal(1),
            missing_percentage=Decimal(0),
            warmup_percentage=Decimal(100),
            drift=Decimal(0),
            variance=Decimal(0),
            reproducibility=True,
            quality_state="GOOD",
        ),
    )


def _key(fingerprint: str) -> FeatureCacheKey:
    return FeatureCacheKey(
        feature_id="FM-TEST-001",
        version="v1",
        instrument="XAUUSD",
        timeframe="H1",
        window=20,
        dataset_fingerprint=fingerprint,
    )


def test_cache_key_rejects_empty_dataset_fingerprint() -> None:
    with pytest.raises(ValueError, match="dataset_fingerprint"):
        _key("")


def test_cache_miss_on_first_lookup() -> None:
    cache = FeatureCache()
    assert cache.get(_key("fp-1")) is None


def test_cache_hit_for_identical_key() -> None:
    cache = FeatureCache()
    key = _key("fp-1")
    result = _result(Decimal("1.5"))
    cache.put(key, result)
    assert cache.get(key) is result


def test_cache_never_stale_a_different_dataset_fingerprint_is_a_miss() -> None:
    cache = FeatureCache()
    cache.put(_key("fp-1"), _result(Decimal("1.5")))
    assert cache.get(_key("fp-2")) is None


def test_cache_invalidate_removes_the_entry() -> None:
    cache = FeatureCache()
    key = _key("fp-1")
    cache.put(key, _result(Decimal("1.5")))
    cache.invalidate(key)
    assert cache.get(key) is None


def test_cache_clear_removes_everything() -> None:
    cache = FeatureCache()
    cache.put(_key("fp-1"), _result(Decimal("1.5")))
    cache.put(_key("fp-2"), _result(Decimal("2.5")))
    cache.clear()
    assert len(cache) == 0
