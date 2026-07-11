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
"""

from typing import NewType

CorrelationId = NewType("CorrelationId", str)
HaltId = NewType("HaltId", str)
CandleId = NewType("CandleId", str)
RecordId = NewType("RecordId", str)
FingerprintRef = NewType("FingerprintRef", str)
DataRegionRef = NewType("DataRegionRef", str)


def require_nonempty_identifier(value: str, *, field_name: str) -> str:
    """Minimal validation shared by every identifier field: non-empty,
    non-whitespace-only. Deliberately does not validate structure/format
    (ADR-0008 — undecided)."""
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value
