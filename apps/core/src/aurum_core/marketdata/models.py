"""SQLAlchemy models for the `marketdata` schema (docs/03 §3; docs/04
§1: L0 raw -> L1 normalised -> L2 candles). Append-only throughout: the
`aurum_marketdata` Postgres role has INSERT/SELECT only, no UPDATE/
DELETE (docs/02 P-06/P-10) — every "correction" is a new row referencing
what it supersedes (`normalisation_version`/`candle_build_version`),
never a mutation. Only `candles` is a TimescaleDB hypertable (task scope:
"Store canonical candles in TimescaleDB/PostgreSQL" — L0/L1 are plain
indexed tables on the same Timescale-enabled instance; see migration
0005 for the `create_hypertable` call and the reasoning).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    DateTime,
    Integer,
    SmallInteger,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `marketdata` schema only (see
    `aurum_core.registry.models.Base` for why this isn't shared)."""


class ImportBatchEvent(Base):
    """One lifecycle event ("started"/"completed"/"failed") for a
    historical-backfill batch (docs/04 §3: "Backfill jobs are resumable:
    progress is tracked per (instrument, time range, batch)").

    Modelled as an append-only event log, not a mutable row with a
    `status` column that transitions in place: this schema's role
    (`aurum_marketdata`) is insert-only, same as every other schema in
    this project (docs/02 P-06/P-10) — "use append-only/versioned
    correction semantics" (Milestone 2 task scope) applies to operational
    bookkeeping too, not only market data. A batch's current status is
    the latest event row for its `batch_id` (`marketdata.ingestion.
    get_batch_status`), never an UPDATE.
    """

    __tablename__ = "import_batches"
    __table_args__ = {"schema": "marketdata"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    vendor: Mapped[str] = mapped_column(String, nullable=False)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    resolution: Mapped[str] = mapped_column(String, nullable=False)
    requested_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    requested_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    adapter_version: Mapped[str] = mapped_column(String, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False)
    records_fetched: Mapped[int | None] = mapped_column(Integer, nullable=True)
    records_inserted: Mapped[int | None] = mapped_column(Integer, nullable=True)
    records_duplicate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    records_rejected: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_detail: Mapped[str | None] = mapped_column(String, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RawBar(Base):
    """L0: vendor records exactly as received (docs/04 §1). Natural key
    (vendor, instrument, resolution, vendor_open_time) is the idempotent-
    ingest key (docs/04 §3); `payload_hash` distinguishes a true
    duplicate (identical redelivery, silently no-op'd) from a conflicting
    redelivery (same key, different content — rejected, never silently
    accepted as a correction, docs/04 §3 "raw history reflects reality").
    """

    __tablename__ = "raw_bars"
    __table_args__ = {"schema": "marketdata"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    vendor: Mapped[str] = mapped_column(String, nullable=False)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    resolution: Mapped[str] = mapped_column(String, nullable=False)
    vendor_open_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    payload_hash: Mapped[str] = mapped_column(String, nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    vendor_sequence: Mapped[str | None] = mapped_column(String, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False)


class ImportRejection(Base):
    """A record the ingestion/normalisation pipeline deterministically
    refused to accept as valid data (docs' quality rule: "No silent data
    repair" — every rejection is recorded with a reason, never dropped
    without a trace). `layer` distinguishes an L0 structural rejection
    (malformed bar, natural-key conflict) from an L1 rejection (bad price
    parse, invalid OHLC, non-UTC/sub-second timestamp)."""

    __tablename__ = "import_rejections"
    __table_args__ = {"schema": "marketdata"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    layer: Mapped[str] = mapped_column(String, nullable=False)
    batch_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    source_raw_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    reason_code: Mapped[str] = mapped_column(String, nullable=False)
    detail: Mapped[str] = mapped_column(String, nullable=False)
    vendor: Mapped[str | None] = mapped_column(String, nullable=True)
    instrument: Mapped[str | None] = mapped_column(String, nullable=True)
    resolution: Mapped[str | None] = mapped_column(String, nullable=True)
    raw_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class NormalisedBar(Base):
    """L1: canonical schema, UTC, exact `Price` (mantissa+scale,
    ADR-0003), each row referencing its L0 source row (docs/04 §1, §7
    lineage). Re-normalisation creates a new `normalisation_version`;
    old rows remain (append-only, docs/04 §1)."""

    __tablename__ = "normalised_bars"
    __table_args__ = {"schema": "marketdata"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_raw_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    vendor: Mapped[str] = mapped_column(String, nullable=False)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    resolution: Mapped[str] = mapped_column(String, nullable=False)
    open_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    open_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    open_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    high_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    high_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    low_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    low_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    close_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    close_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    volume: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    normalisation_version: Mapped[str] = mapped_column(String, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False)
    normalised_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class Candle(Base):
    """L2: deterministically built candles (docs/04 §1). TimescaleDB
    hypertable partitioned on `close_time` (migration 0005). `candle_id`
    (ADR-0009) is stable per `(instrument, timeframe, close_time,
    candle_build_version)` — a rebuild produces new rows with new
    `candle_id`s, never mutates an existing one (docs/04 §8 corrections
    policy); `source_l1_ids` carries lineage."""

    __tablename__ = "candles"
    __table_args__ = {"schema": "marketdata"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    close_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True
    )
    candle_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    timeframe: Mapped[str] = mapped_column(String, nullable=False)
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    open_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    high_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    high_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    low_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    low_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    close_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    close_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    volume: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    candle_build_version: Mapped[str] = mapped_column(String, nullable=False)
    source_l1_ids: Mapped[list[int]] = mapped_column(ARRAY(BigInteger), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DataQualityState(Base):
    """A recorded integrity-state transition for one dataset region
    (docs/04 §4; `DataQualityChanged`, ADR-0009's `DataRegionRef`).
    `region_start`/`region_end` are real queryable columns (the "current
    state" of a candle's region is resolved as the latest row whose range
    contains that candle's `close_time` — see `marketdata.market_view`);
    `data_region` is carried for human/audit legibility and as the event
    payload, never parsed back apart for querying."""

    __tablename__ = "data_quality_states"
    __table_args__ = {"schema": "marketdata"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    data_region: Mapped[str] = mapped_column(String, nullable=False)
    instrument: Mapped[str] = mapped_column(String, nullable=False, index=True)
    layer: Mapped[str] = mapped_column(String, nullable=False)
    timeframe_or_resolution: Mapped[str] = mapped_column(String, nullable=False)
    region_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    region_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    previous_state: Mapped[str] = mapped_column(String, nullable=False)
    new_state: Mapped[str] = mapped_column(String, nullable=False)
    reasons: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    check_name: Mapped[str] = mapped_column(String, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
