"""The five Phase 1 core event contracts — authoritative Python binding.

Canonical source: the JSON Schema files in `packages/contracts/schemas/`.
This module is the *explicitly declared* Python binding for those
schemas (not code-generated — see this package's README for why); one
test, `tests/test_schema_parity.py`, verifies every event class
serialises to output that validates against its schema file, so the two
representations cannot silently drift apart.

Documentary basis: docs/03 §§5.2-5.4, docs/04 §§5 and 9, ADR-0003
(numeric determinism representation), ADR-0006 (correlation-ID/identifier
semantics), ADR-0007 (timestamp semantics).

Scope: these five Phase 1 events, plus `DataQualityChanged` (Milestone
2, marketdata integrity service), plus `RegimeUpdated` (Milestone 3,
regime research infrastructure — docs/03 §5.4 "Earliest phase" = Phase
4, built ahead of that placement for the same reason Milestone 2 built
`SimulatedClock`/replay ahead of its roadmap slot: this milestone's task
explicitly scopes regime *infrastructure*). The remaining five named v1
events are not implemented here — no producer or consumer exists yet for
any of them. `TickReceived` is deliberately also not implemented:
Milestone 2's ingestion path is OHLC-bar-shaped (FR-DATA-03 sanctions
building candles "from stored ticks/lower-timeframe data" — the latter
is what every adapter in this milestone actually supplies), not
tick-shaped, and no confirmed vendor tick contract exists to bind a
schema to (see the Milestone 2 completion report for the full B-01
vendor-blocker discussion).

`CandleClosed.open/high/low/close` are `Price`-typed (ADR-0003, Approved
— integer mantissa + explicit decimal scale, never a binary float).
"""

from dataclasses import asdict, dataclass
from datetime import datetime
from json import dumps
from typing import Literal, get_args

from aurum_contracts.identifiers import (
    CandleId,
    ClassificationRef,
    CorrelationId,
    DataRegionRef,
    DatasetId,
    FeatureVectorRef,
    FingerprintRef,
    HaltId,
    RecordId,
    require_nonempty_identifier,
)
from aurum_contracts.price import Price
from aurum_contracts.regime import RegimeId
from aurum_contracts.time import require_utc

_Timeframe = Literal["1m", "5m", "15m", "1h", "4h", "D"]
_TIMEFRAME_VALUES = frozenset(get_args(_Timeframe))

_RunOutcome = Literal["no_trade", "vetoed", "published"]
_RUN_OUTCOME_VALUES = frozenset(get_args(_RunOutcome))

_IntegrityState = Literal["verified", "suspect", "bad"]
_INTEGRITY_STATE_VALUES = frozenset(get_args(_IntegrityState))

_DataLayer = Literal["L0", "L1", "L2"]
_DATA_LAYER_VALUES = frozenset(get_args(_DataLayer))

_REGIME_ID_VALUES = frozenset(get_args(RegimeId))

_CertificationStatus = Literal[
    "CERTIFIED",
    "CERTIFIED_WITH_WARNINGS",
    "REJECTED",
    "INSUFFICIENT_METADATA",
    "UNSUPPORTED_SOURCE",
]
_CERTIFICATION_STATUS_VALUES = frozenset(get_args(_CertificationStatus))

_SCHEMA_VERSION = "1.0.0"


def _require_nonempty_str_tuple(
    value: tuple[str, ...], *, field_name: str
) -> tuple[str, ...]:
    if len(value) == 0:
        raise ValueError(f"{field_name} must contain at least one entry")
    for item in value:
        if not item.strip():
            raise ValueError(f"{field_name} entry must be a non-empty string")
    return value


def _require_valid_ohlc(
    *, open_price: Price, high: Price, low: Price, close: Price
) -> None:
    """Exact-integer OHLC relationship check: high is the max, low is the
    min. Prices may carry different scales (a vendor's own feed can quote
    OHLC to different precisions across fields in rare cases) — each is
    rescaled to a common scale via exact integer multiplication (ADR-0003
    rule 7: no float anywhere in this path) before comparison.
    """
    common_scale = max(open_price.scale, high.scale, low.scale, close.scale)
    open_i = open_price.rescaled_mantissa(common_scale)
    high_i = high.rescaled_mantissa(common_scale)
    low_i = low.rescaled_mantissa(common_scale)
    close_i = close.rescaled_mantissa(common_scale)
    if not (high_i >= open_i and high_i >= close_i and high_i >= low_i):
        raise ValueError(
            f"high ({high.as_decimal_string()}) must be >= open "
            f"({open_price.as_decimal_string()}), close "
            f"({close.as_decimal_string()}), and low ({low.as_decimal_string()})"
        )
    if not (low_i <= open_i and low_i <= close_i and low_i <= high_i):
        raise ValueError(
            f"low ({low.as_decimal_string()}) must be <= open "
            f"({open_price.as_decimal_string()}), close "
            f"({close.as_decimal_string()}), and high ({high.as_decimal_string()})"
        )


def _validate_envelope(
    *, event_type: str, expected_event_type: str, schema_version: str
) -> None:
    if event_type != expected_event_type:
        raise ValueError(
            f"event_type must be {expected_event_type!r}, got {event_type!r}"
        )
    if schema_version != _SCHEMA_VERSION:
        raise ValueError(
            f"schema_version must be {_SCHEMA_VERSION!r}, got {schema_version!r}"
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class CandleClosed:
    """A candle has closed for one timeframe (docs/03 §5.2, §5.4).

    Producer: candle builder / replayer. Consumers: intelligence, pipeline
    (5m is the primary decision-cadence entry point). No `correlation_id`:
    causally precedes any run's correlation ID (ADR-0006; docs/03 §5.3
    sequencing). `open`/`high`/`low`/`close` are `Price`-typed (ADR-0003).
    No `volume` field: not documented anywhere in docs/03 §5.2's payload
    for this event — adding one would be exactly the speculative field
    this project's conventions forbid.
    """

    event_type: Literal["CandleClosed"] = "CandleClosed"
    schema_version: str = _SCHEMA_VERSION
    candle_id: CandleId
    timeframe: _Timeframe
    open: Price
    high: Price
    low: Price
    close: Price
    close_time: datetime

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="CandleClosed",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.candle_id, field_name="candle_id")
        if self.timeframe not in _TIMEFRAME_VALUES:
            raise ValueError(
                f"timeframe must be one of {sorted(_TIMEFRAME_VALUES)}, "
                f"got {self.timeframe!r}"
            )
        require_utc(self.close_time, field_name="close_time")
        _require_valid_ohlc(
            open_price=self.open, high=self.high, low=self.low, close=self.close
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class RunCompleted:
    """A pipeline run has finished (docs/03 §5.2, §5.4).

    Producer: pipeline. Consumers: audit, learning. `fingerprint_ref`
    points at the run's reproducibility fingerprint (docs/04 §9); its
    fields (besides `evaluation_time`, denormalised here for ordering)
    are not duplicated.
    """

    event_type: Literal["RunCompleted"] = "RunCompleted"
    schema_version: str = _SCHEMA_VERSION
    correlation_id: CorrelationId
    evaluation_time: datetime
    outcome: _RunOutcome
    fingerprint_ref: FingerprintRef

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="RunCompleted",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.correlation_id, field_name="correlation_id")
        require_utc(self.evaluation_time, field_name="evaluation_time")
        if self.outcome not in _RUN_OUTCOME_VALUES:
            raise ValueError(
                f"outcome must be one of {sorted(_RUN_OUTCOME_VALUES)}, "
                f"got {self.outcome!r}"
            )
        require_nonempty_identifier(self.fingerprint_ref, field_name="fingerprint_ref")


@dataclass(frozen=True, slots=True, kw_only=True)
class NoTradeRecorded:
    """A pipeline run concluded with a No Trade decision (docs/03 §5.2,
    §5.4; docs/02 P-12: No Trade is a first-class, expected-frequent
    output).

    Producer: pipeline. Consumers: learning, api (WS).
    """

    event_type: Literal["NoTradeRecorded"] = "NoTradeRecorded"
    schema_version: str = _SCHEMA_VERSION
    correlation_id: CorrelationId
    evaluation_time: datetime
    record_id: RecordId
    reason_codes: tuple[str, ...]

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="NoTradeRecorded",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.correlation_id, field_name="correlation_id")
        require_utc(self.evaluation_time, field_name="evaluation_time")
        require_nonempty_identifier(self.record_id, field_name="record_id")
        _require_nonempty_str_tuple(self.reason_codes, field_name="reason_codes")


@dataclass(frozen=True, slots=True, kw_only=True)
class SystemHalted:
    """Signal production has halted (docs/01 §6; docs/03 §5.2, §5.4).

    Producer: pipeline. Consumers: api, alerting. `halt_id` is new
    (ADR-0006) — not a pipeline correlation_id, since a system-wide
    condition is not attributable to one run.
    """

    event_type: Literal["SystemHalted"] = "SystemHalted"
    schema_version: str = _SCHEMA_VERSION
    halt_id: HaltId
    occurred_at: datetime
    reasons: tuple[str, ...]

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="SystemHalted",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.halt_id, field_name="halt_id")
        require_utc(self.occurred_at, field_name="occurred_at")
        _require_nonempty_str_tuple(self.reasons, field_name="reasons")


@dataclass(frozen=True, slots=True, kw_only=True)
class SystemResumed:
    """Signal production has resumed after a halt (docs/01 §6; docs/03
    §5.2, §5.4). `halt_id` must match the `SystemHalted` this clears.
    """

    event_type: Literal["SystemResumed"] = "SystemResumed"
    schema_version: str = _SCHEMA_VERSION
    halt_id: HaltId
    occurred_at: datetime
    reasons: tuple[str, ...]

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="SystemResumed",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.halt_id, field_name="halt_id")
        require_utc(self.occurred_at, field_name="occurred_at")
        _require_nonempty_str_tuple(self.reasons, field_name="reasons")


@dataclass(frozen=True, slots=True, kw_only=True)
class DataQualityChanged:
    """A dataset region's integrity state has transitioned (docs/03 §5.2,
    §5.4; docs/04 §4).

    Producer: marketdata integrity service. Consumer: pipeline (halt
    gate). No `correlation_id` (ADR-0006): a source/context event, not
    attributable to one pipeline run — a single state transition can gate
    many runs. Identified by `data_region` (ADR-0006 left this field's
    exact name/construction to "the marketdata/integrity implementation
    ticket" — resolved by ADR-0009). Timestamp is `occurred_at`
    (ADR-0007): no documented basis for a distinct "true onset" instant
    separate from detection.
    """

    event_type: Literal["DataQualityChanged"] = "DataQualityChanged"
    schema_version: str = _SCHEMA_VERSION
    data_region: DataRegionRef
    layer: _DataLayer
    previous_state: _IntegrityState
    new_state: _IntegrityState
    reasons: tuple[str, ...]
    occurred_at: datetime

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="DataQualityChanged",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.data_region, field_name="data_region")
        if self.layer not in _DATA_LAYER_VALUES:
            raise ValueError(
                f"layer must be one of {sorted(_DATA_LAYER_VALUES)}, "
                f"got {self.layer!r}"
            )
        if self.previous_state not in _INTEGRITY_STATE_VALUES:
            raise ValueError(
                f"previous_state must be one of {sorted(_INTEGRITY_STATE_VALUES)}, "
                f"got {self.previous_state!r}"
            )
        if self.new_state not in _INTEGRITY_STATE_VALUES:
            raise ValueError(
                f"new_state must be one of {sorted(_INTEGRITY_STATE_VALUES)}, "
                f"got {self.new_state!r}"
            )
        if self.previous_state == self.new_state:
            raise ValueError(
                "previous_state and new_state must differ — this event "
                "represents a transition, not a steady state"
            )
        _require_nonempty_str_tuple(self.reasons, field_name="reasons")
        require_utc(self.occurred_at, field_name="occurred_at")


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeUpdated:
    """A new regime classification has been produced (docs/03 §5.2, §5.4;
    DOC-17 §6, §8; Milestone 3).

    Producer: regime engine (`intelligence.regime`). Consumer: pipeline
    (strategy gating — not wired in this milestone, no strategies exist).
    No `correlation_id` (ADR-0006): a source/context event, causally
    precedes any pipeline run that consults it, and is not itself
    produced by one. `classification_ref` (ADR-0011) points at the full
    `RegimeRecord`; this event carries only what is needed to identify,
    order, and locate that record (ADR-0006's "records carry full
    detail, events carry only what's needed" principle) — `regime` is
    included directly since consumers gating on it (a future pipeline)
    need it without a second lookup, mirroring how `outcome` is inlined
    on `RunCompleted` alongside its own `fingerprint_ref`.
    """

    event_type: Literal["RegimeUpdated"] = "RegimeUpdated"
    schema_version: str = _SCHEMA_VERSION
    regime: RegimeId
    evaluation_time: datetime
    feature_vector_ref: FeatureVectorRef
    classification_ref: ClassificationRef

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="RegimeUpdated",
            schema_version=self.schema_version,
        )
        if self.regime not in _REGIME_ID_VALUES:
            raise ValueError(
                f"regime must be one of {sorted(_REGIME_ID_VALUES)}, "
                f"got {self.regime!r}"
            )
        require_utc(self.evaluation_time, field_name="evaluation_time")
        require_nonempty_identifier(
            self.feature_vector_ref, field_name="feature_vector_ref"
        )
        require_nonempty_identifier(
            self.classification_ref, field_name="classification_ref"
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class DatasetImported:
    """A historical market-data dataset has been imported from an
    approved local source (Milestone 23: historical dataset import and
    certification).

    Producer: `marketdata`'s historical dataset-import pipeline.
    Consumer: the dataset-certification engine (same module) and any
    operator tooling. No `correlation_id` (ADR-0006): a source/context
    event, not attributable to one pipeline run — historical import
    happens entirely outside the live/replay pipeline this platform
    otherwise runs. **This event must never be published by a live or
    streaming ingestion path** — Milestone 23 supports historical,
    file-based import only; a future live-ingestion capability would
    need its own, separately-named event, never this one repurposed.
    """

    event_type: Literal["DatasetImported"] = "DatasetImported"
    schema_version: str = _SCHEMA_VERSION
    dataset_id: DatasetId
    canonical_instrument: str
    timeframe: str
    source_provider: str
    source_dataset_id: str
    source_revision: str
    row_count: int
    imported_at: datetime

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="DatasetImported",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.dataset_id, field_name="dataset_id")
        require_nonempty_identifier(
            self.canonical_instrument, field_name="canonical_instrument"
        )
        require_nonempty_identifier(self.timeframe, field_name="timeframe")
        require_nonempty_identifier(self.source_provider, field_name="source_provider")
        require_nonempty_identifier(
            self.source_dataset_id, field_name="source_dataset_id"
        )
        require_nonempty_identifier(self.source_revision, field_name="source_revision")
        if self.row_count < 0:
            raise ValueError("row_count must be >= 0")
        require_utc(self.imported_at, field_name="imported_at")


@dataclass(frozen=True, slots=True, kw_only=True)
class DatasetCertificationCompleted:
    """A dataset-certification pass has finished and reached one of the
    five defined certification statuses (Milestone 23).

    Producer: the dataset-certification engine. No `correlation_id`
    (ADR-0006, source/context event)."""

    event_type: Literal["DatasetCertificationCompleted"] = (
        "DatasetCertificationCompleted"
    )
    schema_version: str = _SCHEMA_VERSION
    dataset_id: DatasetId
    certification_status: _CertificationStatus
    dataset_fingerprint: FingerprintRef
    certified_at: datetime

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="DatasetCertificationCompleted",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.dataset_id, field_name="dataset_id")
        if self.certification_status not in _CERTIFICATION_STATUS_VALUES:
            raise ValueError(
                f"certification_status must be one of "
                f"{sorted(_CERTIFICATION_STATUS_VALUES)}, got "
                f"{self.certification_status!r}"
            )
        require_nonempty_identifier(
            self.dataset_fingerprint, field_name="dataset_fingerprint"
        )
        require_utc(self.certified_at, field_name="certified_at")


@dataclass(frozen=True, slots=True, kw_only=True)
class DatasetRejected:
    """A dataset failed certification outright (`REJECTED` status,
    Milestone 23) — a distinct, narrower event from
    `DatasetCertificationCompleted` so a consumer interested only in
    rejections need not inspect every certification outcome's status
    field. Producer: the dataset-certification engine. No
    `correlation_id` (ADR-0006, source/context event)."""

    event_type: Literal["DatasetRejected"] = "DatasetRejected"
    schema_version: str = _SCHEMA_VERSION
    dataset_id: DatasetId
    reasons: tuple[str, ...]
    rejected_at: datetime

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="DatasetRejected",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.dataset_id, field_name="dataset_id")
        _require_nonempty_str_tuple(self.reasons, field_name="reasons")
        require_utc(self.rejected_at, field_name="rejected_at")


@dataclass(frozen=True, slots=True, kw_only=True)
class DatasetSuperseded:
    """An already-certified dataset manifest has been superseded by a
    new one (docs/04 §8 corrections policy, applied to historical
    dataset manifests, Milestone 23) — the old manifest is never
    mutated or deleted; this event records only that a newer manifest
    now supersedes it, with a reason. Producer: the dataset-certification
    engine / operator tooling. No `correlation_id` (ADR-0006,
    source/context event)."""

    event_type: Literal["DatasetSuperseded"] = "DatasetSuperseded"
    schema_version: str = _SCHEMA_VERSION
    dataset_id: DatasetId
    superseded_by_dataset_id: DatasetId
    reason: str
    superseded_at: datetime

    def __post_init__(self) -> None:
        _validate_envelope(
            event_type=self.event_type,
            expected_event_type="DatasetSuperseded",
            schema_version=self.schema_version,
        )
        require_nonempty_identifier(self.dataset_id, field_name="dataset_id")
        require_nonempty_identifier(
            self.superseded_by_dataset_id, field_name="superseded_by_dataset_id"
        )
        if self.dataset_id == self.superseded_by_dataset_id:
            raise ValueError("a dataset cannot supersede itself")
        if not self.reason.strip():
            raise ValueError("reason must be a non-empty string")
        require_utc(self.superseded_at, field_name="superseded_at")


AurumEvent = (
    CandleClosed
    | RunCompleted
    | NoTradeRecorded
    | SystemHalted
    | SystemResumed
    | DataQualityChanged
    | RegimeUpdated
    | DatasetImported
    | DatasetCertificationCompleted
    | DatasetRejected
    | DatasetSuperseded
)


def _json_default(value: object) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serialisable")


def serialize_event(event: AurumEvent) -> str:
    """Deterministically serialise an event contract to a JSON string.

    Same event, same output, every time: dict keys are sorted and
    datetime values use a fixed, lossless encoding (docs/02 P-01/P-07).
    """
    return dumps(asdict(event), default=_json_default, sort_keys=True)
