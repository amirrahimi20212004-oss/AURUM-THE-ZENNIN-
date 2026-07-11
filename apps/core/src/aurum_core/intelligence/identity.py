"""Deterministic identity construction for `intelligence` artifacts
(ADR-0009's pattern, extended by ADR-0011): `feature_vector_ref` and
`classification_ref`. Pure functions, no I/O, no randomness — same
inputs, same string, every time (docs/02 P-01).
"""

from datetime import datetime

from aurum_contracts import ClassificationRef, FeatureVectorRef


def compute_feature_vector_ref(
    *, instrument: str, evaluation_time: datetime, vector_schema_version: str
) -> FeatureVectorRef:
    """`{instrument}|{evaluation_time.isoformat()}|{vector_schema_version}`
    — stable, deterministically reproducible from the vector's own
    defining inputs (mirrors ADR-0009's `candle_id`/`DataRegionRef`
    construction)."""
    return FeatureVectorRef(
        f"{instrument}|{evaluation_time.isoformat()}|{vector_schema_version}"
    )


def compute_classification_ref(
    *,
    instrument: str,
    taxonomy_version: str,
    evaluation_time: datetime,
    engine_version: str,
    config_version: str,
) -> ClassificationRef:
    """`{instrument}|{taxonomy_version}|{evaluation_time.isoformat()}|
    {engine_version}|{config_version}` — ADR-0011's construction: this
    engine's own internal audit identifier for one classification, never
    a pipeline correlation ID."""
    return ClassificationRef(
        f"{instrument}|{taxonomy_version}|{evaluation_time.isoformat()}|"
        f"{engine_version}|{config_version}"
    )
