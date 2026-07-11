"""L0 historical ingestion (docs/04 §1, §3; task scope item 2).

Idempotent: re-ingesting the same `(vendor, instrument, resolution,
start, end)` range is a no-op on already-present rows (natural key
unique constraint) — verified by `test_marketdata_ingestion.py`'s
double-ingestion test (docs/04 §3, AC-04-1). Deterministic
accept/duplicate/reject outcome for every bar: a genuinely new natural
key is inserted; an exact redelivery (same key, same payload hash) is
silently skipped (`records_duplicate`); a conflicting redelivery (same
key, different payload) is rejected and recorded, never silently
accepted as a correction (docs/04 §3: "raw history reflects reality
including vendor misbehaviour" — the conflict itself becomes part of
that history, in `import_rejections`, not a dropped byte).

Structural (L0) malformed checks only: missing required fields, an
unparseable/non-UTC `open_time`. Semantic validation (price parsing,
OHLC relationship) is L1's job (`marketdata.normalisation`) — L0's job
is "vendor records exactly as received" (docs/04 §1), not interpretation.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.marketdata.adapters.base import (
    SUPPORTED_TIMEFRAMES,
    HistoricalBar,
    HistoricalMarketDataAdapter,
)
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.identity import compute_payload_hash
from aurum_core.marketdata.models import ImportBatchEvent, ImportRejection, RawBar

_MALFORMED_MISSING_FIELD = "MALFORMED_MISSING_FIELD"
_MALFORMED_TIMESTAMP = "MALFORMED_TIMESTAMP"
_NATURAL_KEY_CONFLICT = "NATURAL_KEY_CONFLICT"


class UnsupportedTimeframeError(ValueError):
    """Raised when a requested resolution is not in
    `adapters.base.SUPPORTED_TIMEFRAMES` — deterministic, fail-fast
    rejection at the ingestion boundary (task scope item 5)."""


@dataclass(frozen=True, slots=True)
class ImportBatchSummary:
    batch_id: str
    records_fetched: int
    records_inserted: int
    records_duplicate: int
    records_rejected: int


def _record_batch_event(
    *,
    batch_id: str,
    event_type: str,
    vendor: str,
    instrument: str,
    resolution: str,
    requested_start: datetime,
    requested_end: datetime,
    adapter_version: str,
    is_synthetic: bool,
    records_fetched: int | None = None,
    records_inserted: int | None = None,
    records_duplicate: int | None = None,
    records_rejected: int | None = None,
    error_detail: str | None = None,
) -> None:
    with session_scope() as session:
        session.add(
            ImportBatchEvent(
                batch_id=batch_id,
                event_type=event_type,
                vendor=vendor,
                instrument=instrument,
                resolution=resolution,
                requested_start=requested_start,
                requested_end=requested_end,
                adapter_version=adapter_version,
                is_synthetic=is_synthetic,
                records_fetched=records_fetched,
                records_inserted=records_inserted,
                records_duplicate=records_duplicate,
                records_rejected=records_rejected,
                error_detail=error_detail,
                occurred_at=datetime.now(UTC),
            )
        )


def get_batch_status(batch_id: str) -> dict[str, object]:
    """The latest event row for `batch_id` — the batch's current status,
    derived by query rather than a mutable column (see `ImportBatchEvent`
    docstring)."""
    with session_scope() as session:
        row = session.execute(
            select(ImportBatchEvent)
            .where(ImportBatchEvent.batch_id == batch_id)
            .order_by(ImportBatchEvent.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(f"no import batch {batch_id!r}")
        return {
            "batch_id": row.batch_id,
            "event_type": row.event_type,
            "records_fetched": row.records_fetched,
            "records_inserted": row.records_inserted,
            "records_duplicate": row.records_duplicate,
            "records_rejected": row.records_rejected,
            "error_detail": row.error_detail,
            "occurred_at": row.occurred_at,
        }


def _reject(
    *,
    layer: str,
    batch_id: str | None,
    source_raw_id: int | None,
    reason_code: str,
    detail: str,
    vendor: str | None,
    instrument: str | None,
    resolution: str | None,
    raw_payload: dict[str, object] | None,
) -> None:
    with session_scope() as session:
        session.add(
            ImportRejection(
                layer=layer,
                batch_id=batch_id,
                source_raw_id=source_raw_id,
                reason_code=reason_code,
                detail=detail,
                vendor=vendor,
                instrument=instrument,
                resolution=resolution,
                raw_payload=raw_payload,
                detected_at=datetime.now(UTC),
            )
        )


def ingest_historical_bars(
    adapter: HistoricalMarketDataAdapter,
    *,
    instrument: str,
    resolution: str,
    start: datetime,
    end: datetime,
) -> ImportBatchSummary:
    """Fetch `[start, end)` from `adapter` and persist every structurally
    valid bar as an L0 `raw_bars` row, deterministically. Raises (and
    records a `failed` batch event) rather than partially succeeding
    silently if the adapter itself fails (fail-closed, docs/02 P-08) —
    already-inserted rows from before the failure remain (append-only;
    re-running the same range afterwards is a safe, idempotent resume,
    docs/04 §3).
    """
    if resolution not in SUPPORTED_TIMEFRAMES:
        raise UnsupportedTimeframeError(
            f"resolution {resolution!r} is not supported "
            f"(supported: {SUPPORTED_TIMEFRAMES}); see docs/04 §5 on the "
            f"unresolved daily-candle boundary convention for why 'D' "
            f"is excluded"
        )
    require_utc(start, field_name="start")
    require_utc(end, field_name="end")
    if end <= start:
        raise ValueError(f"end ({end}) must be after start ({start})")

    capabilities = adapter.capabilities
    batch_id = new_id()
    _record_batch_event(
        batch_id=batch_id,
        event_type="started",
        vendor=capabilities.vendor_id,
        instrument=instrument,
        resolution=resolution,
        requested_start=start,
        requested_end=end,
        adapter_version=capabilities.adapter_version,
        is_synthetic=capabilities.is_synthetic,
    )

    fetched = inserted = duplicate = rejected = 0
    try:
        for bar in adapter.fetch_historical_bars(
            instrument=instrument, resolution=resolution, start=start, end=end
        ):
            fetched += 1
            missing = [
                field_name
                for field_name in ("vendor", "instrument", "resolution", "open")
                if not getattr(bar, field_name)
            ]
            if not bar.high or not bar.low or not bar.close:
                missing += [
                    name
                    for name, value in (
                        ("high", bar.high),
                        ("low", bar.low),
                        ("close", bar.close),
                    )
                    if not value
                ]
            if missing:
                _reject(
                    layer="L0",
                    batch_id=batch_id,
                    source_raw_id=None,
                    reason_code=_MALFORMED_MISSING_FIELD,
                    detail=f"missing/empty field(s): {sorted(set(missing))}",
                    vendor=bar.vendor,
                    instrument=bar.instrument,
                    resolution=bar.resolution,
                    raw_payload=bar.raw_payload,
                )
                rejected += 1
                continue
            try:
                require_utc(bar.open_time, field_name="open_time")
            except ValueError as exc:
                _reject(
                    layer="L0",
                    batch_id=batch_id,
                    source_raw_id=None,
                    reason_code=_MALFORMED_TIMESTAMP,
                    detail=str(exc),
                    vendor=bar.vendor,
                    instrument=bar.instrument,
                    resolution=bar.resolution,
                    raw_payload=bar.raw_payload,
                )
                rejected += 1
                continue

            payload_hash = compute_payload_hash(bar.raw_payload)
            outcome = _insert_or_detect_conflict(
                batch_id=batch_id,
                bar=bar,
                payload_hash=payload_hash,
                is_synthetic=capabilities.is_synthetic,
            )
            if outcome == "inserted":
                inserted += 1
            elif outcome == "duplicate":
                duplicate += 1
            else:
                rejected += 1
    except Exception as exc:
        _record_batch_event(
            batch_id=batch_id,
            event_type="failed",
            vendor=capabilities.vendor_id,
            instrument=instrument,
            resolution=resolution,
            requested_start=start,
            requested_end=end,
            adapter_version=capabilities.adapter_version,
            is_synthetic=capabilities.is_synthetic,
            records_fetched=fetched,
            records_inserted=inserted,
            records_duplicate=duplicate,
            records_rejected=rejected,
            error_detail=str(exc),
        )
        raise

    _record_batch_event(
        batch_id=batch_id,
        event_type="completed",
        vendor=capabilities.vendor_id,
        instrument=instrument,
        resolution=resolution,
        requested_start=start,
        requested_end=end,
        adapter_version=capabilities.adapter_version,
        is_synthetic=capabilities.is_synthetic,
        records_fetched=fetched,
        records_inserted=inserted,
        records_duplicate=duplicate,
        records_rejected=rejected,
    )
    return ImportBatchSummary(
        batch_id=batch_id,
        records_fetched=fetched,
        records_inserted=inserted,
        records_duplicate=duplicate,
        records_rejected=rejected,
    )


def _insert_or_detect_conflict(
    *, batch_id: str, bar: HistoricalBar, payload_hash: str, is_synthetic: bool
) -> str:
    """Query-then-insert (not insert-then-catch): avoids relying on a
    constraint-violation exception for expected control flow, which
    would otherwise abort the whole batch's transaction without
    per-row `SAVEPOINT` handling. Returns "inserted", "duplicate", or
    "rejected"."""
    with session_scope() as session:
        existing = session.execute(
            select(RawBar).where(
                RawBar.vendor == bar.vendor,
                RawBar.instrument == bar.instrument,
                RawBar.resolution == bar.resolution,
                RawBar.vendor_open_time == bar.open_time,
            )
        ).scalar_one_or_none()
        if existing is not None:
            if existing.payload_hash == payload_hash:
                return "duplicate"
            _conflict_reject(batch_id=batch_id, bar=bar, existing_raw_id=existing.id)
            return "rejected"
        try:
            with session.begin_nested():
                session.add(
                    RawBar(
                        batch_id=batch_id,
                        vendor=bar.vendor,
                        instrument=bar.instrument,
                        resolution=bar.resolution,
                        vendor_open_time=bar.open_time,
                        received_at=datetime.now(UTC),
                        payload_hash=payload_hash,
                        raw_payload=bar.raw_payload,
                        vendor_sequence=bar.vendor_sequence,
                        is_synthetic=is_synthetic,
                    )
                )
            return "inserted"
        except IntegrityError:
            # Lost a race against a concurrent ingest of the same key
            # (or a stale read above) — re-resolve deterministically
            # rather than propagating a raw DB error.
            existing = session.execute(
                select(RawBar).where(
                    RawBar.vendor == bar.vendor,
                    RawBar.instrument == bar.instrument,
                    RawBar.resolution == bar.resolution,
                    RawBar.vendor_open_time == bar.open_time,
                )
            ).scalar_one()
            if existing.payload_hash == payload_hash:
                return "duplicate"
            _conflict_reject(batch_id=batch_id, bar=bar, existing_raw_id=existing.id)
            return "rejected"


def _conflict_reject(
    *, batch_id: str, bar: HistoricalBar, existing_raw_id: int
) -> None:
    _reject(
        layer="L0",
        batch_id=batch_id,
        source_raw_id=existing_raw_id,
        reason_code=_NATURAL_KEY_CONFLICT,
        detail=(
            f"natural key already has a different payload at raw_bars.id="
            f"{existing_raw_id} — redelivery with different content is "
            f"never silently accepted as a correction (docs/04 §3, §8)"
        ),
        vendor=bar.vendor,
        instrument=bar.instrument,
        resolution=bar.resolution,
        raw_payload=bar.raw_payload,
    )
