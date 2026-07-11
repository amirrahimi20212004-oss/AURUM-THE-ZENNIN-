"""Feature Vector contract (DOC-18 §8; Milestone 3).

The canonical Feature Vector: `(instrument, evaluation_time,
vector_schema_version) -> ordered [(feature_id, definition_version,
value, status), ...]` — schema-versioned, ordered, content-hashed,
immutable once produced. This is the shared consumption surface DOC-18
§1 exists to make mandatory (no consumer may compute its own feature);
it lives in `packages/contracts` per DOC-18 §11 ("Schema (T-SCHEMA):
Vector schema in packages/contracts").

`FeatureValue`'s numeric member is `DecimalValue` (ADR-0010) — never
`float`. `status` is mandatory on every entry (FE-P12: "a feature value
is always accompanied by an explicit status; missing data yields a
status, never an invented value").
"""

from dataclasses import asdict, dataclass
from datetime import datetime
from hashlib import sha256
from json import dumps
from typing import Literal, get_args

from aurum_contracts.decimal_value import DecimalValue
from aurum_contracts.identifiers import (
    CandleId,
    FeatureId,
    require_nonempty_identifier,
)
from aurum_contracts.time import require_utc

FeatureStatus = Literal["OK", "WARMUP", "UNAVAILABLE", "DEGRADED", "CORRUPT"]
_FEATURE_STATUS_VALUES = frozenset(get_args(FeatureStatus))

FeatureValue = DecimalValue | int | str | None
"""A feature's computed value: a `DecimalValue` for continuous decimal
quantities (ADR-0010), a plain `int` for counts, a plain `str` for
categorical outputs (e.g. session identity), or `None` — `None` is only
valid paired with a non-`OK` status (FE-P12); `OK` requires a real
value."""

_SCHEMA_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureValueEntry:
    """One feature's value within a vector. Consumers bind to
    `(feature_id, definition_version)` explicitly (DOC-18 §6) — never
    "latest"."""

    feature_id: FeatureId
    definition_version: str
    value: FeatureValue
    status: FeatureStatus

    def __post_init__(self) -> None:
        require_nonempty_identifier(self.feature_id, field_name="feature_id")
        if not self.definition_version.strip():
            raise ValueError("definition_version must be a non-empty string")
        if self.status not in _FEATURE_STATUS_VALUES:
            raise ValueError(
                f"status must be one of {sorted(_FEATURE_STATUS_VALUES)}, "
                f"got {self.status!r}"
            )
        if self.status == "OK" and self.value is None:
            raise ValueError(
                f"feature {self.feature_id!r} has status OK but value is None — "
                f"FE-P12 requires OK to carry a real value"
            )
        if self.status != "OK" and self.value is not None:
            raise ValueError(
                f"feature {self.feature_id!r} has status {self.status!r} but a "
                f"non-None value — FE-P12 forbids a value without OK status "
                f"(no silent absence, no invented value)"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureVector:
    """The full, canonical feature vector (DOC-18 §8.1-§8.2). `entries`
    order is the vector schema's own canonical order (registry-generated,
    stable) — callers must not reorder; `content_hash()` hashes exactly
    this order, so two logically-identical-but-differently-ordered
    entry tuples would (correctly) hash differently, which is itself a
    contract-conformance signal, not a bug to work around.
    """

    event_type: Literal["FeatureVector"] = "FeatureVector"
    schema_version: str = _SCHEMA_VERSION
    instrument: str
    evaluation_time: datetime
    vector_schema_version: str
    entries: tuple[FeatureValueEntry, ...]
    source_candle_ids: tuple[CandleId, ...]
    dataset_versions: str

    def __post_init__(self) -> None:
        if self.schema_version != _SCHEMA_VERSION:
            raise ValueError(
                f"schema_version must be {_SCHEMA_VERSION!r}, got {self.schema_version!r}"
            )
        if not self.instrument.strip():
            raise ValueError("instrument must be a non-empty string")
        require_utc(self.evaluation_time, field_name="evaluation_time")
        if not self.vector_schema_version.strip():
            raise ValueError("vector_schema_version must be a non-empty string")
        if len(self.entries) == 0:
            raise ValueError("entries must contain at least one feature")
        seen_ids = [entry.feature_id for entry in self.entries]
        if len(seen_ids) != len(set(seen_ids)):
            raise ValueError(
                "entries must not contain duplicate feature_id values — a "
                "vector schema version binds each feature_id exactly once"
            )
        if not self.dataset_versions.strip():
            raise ValueError("dataset_versions must be a non-empty string")

    def content_hash(self) -> str:
        """Deterministic content hash (DOC-18 §8.2: "the serialized
        vector is content-hashed; the hash joins the reproducibility
        fingerprint chain"). Same vector, same hash, every time."""
        return sha256(serialize_feature_vector(self).encode("utf-8")).hexdigest()


def _json_default(value: object) -> object:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serialisable")


def serialize_feature_vector(vector: FeatureVector) -> str:
    """Deterministically serialise a `FeatureVector` to a JSON string —
    sorted keys, lossless datetime encoding, exact `DecimalValue`
    mantissa+scale structure (never a float or a bare string)."""
    return dumps(asdict(vector), default=_json_default, sort_keys=True)
