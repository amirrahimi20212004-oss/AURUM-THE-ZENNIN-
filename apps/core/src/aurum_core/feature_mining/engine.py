"""The Feature Mining Engine's own orchestration layer (Milestone 21
task brief "Responsibilities"): `compute_feature`/`compute_feature_set`
tie together registry lookup, preflight validation, the feature's own
`compute` callable, quality scoring, reproducibility fingerprinting, and
optional caching into one call — every one of these five steps happens
identically for every one of the thirty registered v1 features, so no
feature module duplicates any of it.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps

from aurum_core.feature_mining.cache import FeatureCache, FeatureCacheKey
from aurum_core.feature_mining.feature import FeatureComputationContext, FeatureResult
from aurum_core.feature_mining.quality import compute_feature_quality
from aurum_core.feature_mining.registry import FeatureRegistry, get_registry
from aurum_core.feature_mining.validation import run_preflight


def compute_feature_result_fingerprint(
    *,
    feature_id: str,
    version: str,
    context: FeatureComputationContext,
) -> str:
    """Content-addressed hash over one *computation* (definition +
    instrument/timeframe/evaluation instant + the exact bars supplied) —
    distinct from `metadata.compute_feature_definition_fingerprint`
    (which never varies with data). Two calls with identical
    `feature_id`/`version`/`context` always fingerprint identically,
    proving reproducibility directly (task brief's own "Reproducibility"
    validation requirement)."""
    payload = {
        "feature_id": feature_id,
        "version": version,
        "instrument": context.instrument,
        "timeframe": context.timeframe,
        "evaluation_time": context.evaluation_time.isoformat(),
        "bars": [
            {
                "timestamp": bar.timestamp.isoformat(),
                "open": str(bar.open),
                "high": str(bar.high),
                "low": str(bar.low),
                "close": str(bar.close),
                "volume": str(bar.volume) if bar.volume is not None else None,
                "spread": str(bar.spread) if bar.spread is not None else None,
            }
            for bar in context.bars
        ],
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def compute_feature(
    *,
    feature_id: str,
    version: str,
    context: FeatureComputationContext,
    registry: FeatureRegistry | None = None,
    cache: FeatureCache | None = None,
) -> FeatureResult:
    """The one entry point that turns a `(feature_id, version)` binding
    plus a `FeatureComputationContext` into an immutable `FeatureResult`.
    `registry`/`cache` default to the process-wide singleton/no cache;
    both are accepted as explicit parameters so tests (and callers
    wanting isolation) never depend on global state."""
    active_registry = registry if registry is not None else get_registry()
    feature = active_registry.get(feature_id, version)

    cache_key: FeatureCacheKey | None = None
    if cache is not None:
        if context.dataset_fingerprint is None:
            raise ValueError(
                "context.dataset_fingerprint must be supplied to use a cache — "
                "the cache key's own staleness guarantee depends on it"
            )
        cache_key = FeatureCacheKey(
            feature_id=feature_id,
            version=version,
            instrument=context.instrument,
            timeframe=context.timeframe,
            window=feature.metadata.warmup_length,
            dataset_fingerprint=context.dataset_fingerprint,
        )
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

    preflight = run_preflight(
        context,
        warmup_length=feature.metadata.warmup_length,
        required_inputs=feature.metadata.required_inputs,
    )
    if preflight.passed:
        value, status, reasons = feature.compute(context)
    else:
        value, status, reasons = None, preflight.status, preflight.reasons

    closes = [bar.close for bar in context.bars]
    quality = compute_feature_quality(
        bars=context.bars,
        closes=closes,
        status=status,
        warmup_length=feature.metadata.warmup_length,
        required_inputs=feature.metadata.required_inputs,
        reproducibility=True,
    )
    fingerprint = compute_feature_result_fingerprint(
        feature_id=feature_id, version=version, context=context
    )
    result = FeatureResult(
        feature_id=feature_id,
        version=version,
        instrument=context.instrument,
        timeframe=context.timeframe,
        evaluation_time=context.evaluation_time,
        value=value,
        status=status,
        reasons=reasons,
        reproducibility_fingerprint=fingerprint,
        computed_at=datetime.now(UTC),
        quality=quality,
    )
    if cache is not None and cache_key is not None:
        cache.put(cache_key, result)
    return result


def compute_feature_set(
    *,
    requests: Sequence[tuple[str, str]],
    context: FeatureComputationContext,
    registry: FeatureRegistry | None = None,
    cache: FeatureCache | None = None,
) -> tuple[FeatureResult, ...]:
    """Batch convenience — `requests` is a sequence of `(feature_id,
    version)` pairs, each computed independently over the same
    `context`. Never partially fails: an `UnknownFeatureError` for any
    one request propagates immediately (fail loudly, never publish a
    partial set as if complete — mirrors `docs/18` §7's own "never
    publishes a partially-validated vector" discipline)."""
    return tuple(
        compute_feature(
            feature_id=feature_id,
            version=version,
            context=context,
            registry=registry,
            cache=cache,
        )
        for feature_id, version in requests
    )
