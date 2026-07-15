"""Deterministic feature cache (Milestone 21 task brief "Feature
Cache"). In-memory only — this module persists nothing (no `db.py`, no
`models.py`); a cache's lifetime is the process that created it, exactly
like `registry.FeatureRegistry`.

**"Never allow stale cache usage"** (task brief's own rule) is enforced
structurally, not by a TTL or an invalidation callback: `dataset_fingerprint`
is a mandatory component of every cache key, so a change to the
underlying data (a different fingerprint) is a cache **miss**, never a
stale hit. A caller who wants to force recomputation of otherwise-
identical data need only supply a different fingerprint — there is no
other invalidation mechanism to get wrong.
"""

from __future__ import annotations

from dataclasses import dataclass

from aurum_core.feature_mining.feature import FeatureResult


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureCacheKey:
    feature_id: str
    version: str
    instrument: str
    timeframe: str
    window: int
    dataset_fingerprint: str

    def __post_init__(self) -> None:
        if not self.dataset_fingerprint.strip():
            raise ValueError(
                "dataset_fingerprint must be a non-empty string — an empty or "
                "constant fingerprint would let a genuinely different dataset "
                "collide with a stale cache entry"
            )


class FeatureCache:
    def __init__(self) -> None:
        self._store: dict[FeatureCacheKey, FeatureResult] = {}

    def get(self, key: FeatureCacheKey) -> FeatureResult | None:
        return self._store.get(key)

    def put(self, key: FeatureCacheKey, result: FeatureResult) -> None:
        self._store[key] = result

    def invalidate(self, key: FeatureCacheKey) -> None:
        self._store.pop(key, None)

    def clear(self) -> None:
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)
