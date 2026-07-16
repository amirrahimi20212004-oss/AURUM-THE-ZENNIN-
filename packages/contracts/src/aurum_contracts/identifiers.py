"""Opaque identifier types (ADR-0006; format undecided — ADR-0008 candidate).

Each identifier is a `typing.NewType` wrapper around `str`: type-safe at
the mypy level (a `CorrelationId` cannot be silently passed where a
`HaltId` is expected) with zero runtime format commitment — no UUID
constraint, no regex, no fixed length. This is a deliberate choice, not
an oversight: no current document specifies a concrete format for any of
these identifiers except a partial constraint on `candle_id` (docs/04
§1: "stable" — deterministically reproducible from its inputs, which is
the *producer's* responsibility, not this type's). See this package's
README and ADR-0008 for the proposed (non-blocking) follow-up decision.

`DataRegionRef` (Milestone 2 / `DataQualityChanged`) identifies the
dataset region an integrity-state transition applies to — ADR-0006
explicitly deferred this field's name to "the marketdata/integrity
implementation ticket" (docs/03 §5.4); its concrete construction is
recorded by ADR-0009, owned by `marketdata` (the producer), same pattern
as `candle_id`.

`FeatureId` (Milestone 3, DOC-18 §5) is a feature's stable registry
identifier, e.g. `"F-VOL-001"` — never reused, even after deprecation.
`FeatureVectorRef` (Milestone 3, DOC-18 §8.1) identifies one assembled
feature vector `(instrument, evaluation_time, vector_schema_version)`;
construction is owned by `intelligence` (the producer), same pattern as
`candle_id` (ADR-0009). `ClassificationRef` (Milestone 3, ADR-0011)
identifies one Regime Record — the regime engine's own internal audit
identifier, renamed from the `correlation_id` `docs/17` §8 originally
(incorrectly) used; it is not a pipeline correlation ID (ADR-0006).
`ParameterId` (Milestone 3, ADR-0012) is a parameter's stable global
identifier in the unified FP-xx registry, e.g. `"FP-0001"`.

`DatasetId` (Milestone 23, historical market-data dataset certification)
identifies one imported historical dataset manifest — construction
owned by `marketdata` (the producer), same "producer owns identifier
construction" pattern as `candle_id`/`DataRegionRef`.
"""

from typing import NewType

CorrelationId = NewType("CorrelationId", str)
HaltId = NewType("HaltId", str)
CandleId = NewType("CandleId", str)
RecordId = NewType("RecordId", str)
FingerprintRef = NewType("FingerprintRef", str)
DataRegionRef = NewType("DataRegionRef", str)
FeatureId = NewType("FeatureId", str)
FeatureVectorRef = NewType("FeatureVectorRef", str)
ClassificationRef = NewType("ClassificationRef", str)
ParameterId = NewType("ParameterId", str)
DatasetId = NewType("DatasetId", str)


def require_nonempty_identifier(value: str, *, field_name: str) -> str:
    """Minimal validation shared by every identifier field: non-empty,
    non-whitespace-only. Deliberately does not validate structure/format
    (ADR-0008 — undecided)."""
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value
