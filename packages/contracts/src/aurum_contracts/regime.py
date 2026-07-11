"""Regime Record contract (DOC-17 §3, §8; ADR-0002, ADR-0011; Milestone 3).

The ten-regime, two-tier taxonomy adopted by ADR-0002. Tier B
(`accumulation`, `distribution`) occupies stable schema slots — this
type accepts them structurally — but **no v1 engine may ever emit them**
(DOC-17 §3.1, ADR-0002); that is an engine-level runtime invariant
(`intelligence.regime`), not something this schema alone enforces, the
same relationship `CandleClosed.timeframe` has with `"D"` (schema
allows it; nothing in Milestone 2 builds it yet).

`classification_ref` (not `correlation_id` — ADR-0011 renamed DOC-17
§8's field) is the regime engine's own internal audit identifier.
"""

from dataclasses import asdict, dataclass
from datetime import datetime
from json import dumps
from typing import Literal, get_args

from aurum_contracts.decimal_value import DecimalValue
from aurum_contracts.identifiers import (
    ClassificationRef,
    FeatureVectorRef,
    require_nonempty_identifier,
)
from aurum_contracts.time import require_utc

RegimeId = Literal[
    "bull_trend",
    "bear_trend",
    "bull_expansion",
    "bear_expansion",
    "balanced_range",
    "compression",
    "transition",
    "uncertain",
    "accumulation",
    "distribution",
]
_REGIME_ID_VALUES = frozenset(get_args(RegimeId))

TIER_B_REGIMES = frozenset({"accumulation", "distribution"})
"""ADR-0002: defined, disabled. Any code path that would set
`RegimeRecord.regime` to one of these must not exist in `intelligence`
until a DOC-15 validation campaign and a new engine version enable it."""

_SCHEMA_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeRecord:
    """The full regime classification record (DOC-17 §8). Producer:
    `intelligence.regime` (DOC-17 §6, a pure function of `(feature_vector,
    previous_regime_state, config_version)`). No `correlation_id` — this
    is a source/context artifact (ADR-0006), not a pipeline-run record;
    `classification_ref` is its own internal identifier (ADR-0011).
    """

    event_type: Literal["RegimeRecord"] = "RegimeRecord"
    schema_version: str = _SCHEMA_VERSION
    regime: RegimeId
    taxonomy_version: str
    engine_version: str
    config_version: str
    feature_vector_schema_version: str
    evaluation_time: datetime
    feature_vector_ref: FeatureVectorRef
    condition_trace: tuple[str, ...]
    scores: tuple[tuple[RegimeId, DecimalValue], ...]
    previous_regime: RegimeId | None
    dwell_count: int
    from_regime: RegimeId | None
    classification_ref: ClassificationRef

    def __post_init__(self) -> None:
        if self.schema_version != _SCHEMA_VERSION:
            raise ValueError(
                f"schema_version must be {_SCHEMA_VERSION!r}, got {self.schema_version!r}"
            )
        if self.regime not in _REGIME_ID_VALUES:
            raise ValueError(
                f"regime must be one of {sorted(_REGIME_ID_VALUES)}, got {self.regime!r}"
            )
        for field_name, taxonomy_field_value in (
            ("taxonomy_version", self.taxonomy_version),
            ("engine_version", self.engine_version),
            ("config_version", self.config_version),
            ("feature_vector_schema_version", self.feature_vector_schema_version),
        ):
            if not taxonomy_field_value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        require_utc(self.evaluation_time, field_name="evaluation_time")
        require_nonempty_identifier(
            self.feature_vector_ref, field_name="feature_vector_ref"
        )
        if len(self.condition_trace) == 0:
            raise ValueError(
                "condition_trace must contain at least one reason code — RE-P3 "
                "requires every output to carry machine-readable reasons"
            )
        seen_score_regimes = [regime_id for regime_id, _ in self.scores]
        if len(seen_score_regimes) != len(set(seen_score_regimes)):
            raise ValueError("scores must not contain duplicate regime entries")
        for regime_id, _ in self.scores:
            if regime_id not in _REGIME_ID_VALUES:
                raise ValueError(f"scores contains an invalid regime id {regime_id!r}")
        if (
            self.previous_regime is not None
            and self.previous_regime not in _REGIME_ID_VALUES
        ):
            raise ValueError(f"previous_regime {self.previous_regime!r} is invalid")
        if self.dwell_count < 0:
            raise ValueError(f"dwell_count must be >= 0, got {self.dwell_count}")
        if self.from_regime is not None and self.from_regime not in _REGIME_ID_VALUES:
            raise ValueError(f"from_regime {self.from_regime!r} is invalid")
        if self.from_regime is not None and self.regime != "transition":
            raise ValueError(
                "from_regime is only meaningful when regime == 'transition' "
                "(DOC-17 §7)"
            )
        require_nonempty_identifier(
            self.classification_ref, field_name="classification_ref"
        )


def _json_default(value: object) -> object:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serialisable")


def serialize_regime_record(record: RegimeRecord) -> str:
    """Deterministic canonical serialisation, mirroring `serialize_event`."""
    return dumps(asdict(record), default=_json_default, sort_keys=True)
