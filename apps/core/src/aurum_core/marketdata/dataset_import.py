"""Deterministic historical dataset import from local files (Milestone 23
brief, deliverable 3).

CSV only this milestone: this project's dependency policy
(`apps/core/pyproject.toml`) has no Parquet library, and adding one
unilaterally would be exactly the kind of unrequested dependency this
milestone's operating rules prohibit — a disclosed scope limitation, not
an oversight (see docs/39).

Every check here is *detection*, never repair: a row that fails a
structural check is excluded and recorded as a rejection; a row that
trips a softer anomaly check is still included, marked `"flagged"`
(`dataset_contract.ImportedBar.quality_status`). Nothing is ever filled,
interpolated, or silently corrected (Milestone 23 brief: "never silently
fill, interpolate or repair missing bars").

Only `timestamp_timezone == "UTC"` is accepted (see `_parse_event_
timestamp`) — resolving an arbitrary IANA zone correctly requires session/
DST knowledge this project does not yet have on record (B-01/B-08/B-09,
docs/39 unresolved-blockers register). A file declaring any other zone
is rejected outright, never guessed at.
"""

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aurum_contracts import Price

from aurum_core.marketdata.dataset_contract import (
    DATASET_TIMEFRAME_SECONDS,
    AssetClass,
    BarQualityStatus,
    ImportedBar,
    PriceQuad,
    VolumeType,
)
from aurum_core.marketdata.instrument_registry import resolve_canonical_symbol

_EXPECTED_COLUMNS = (
    "event_timestamp",
    "timestamp_timezone",
    "provider_symbol",
    "open",
    "high",
    "low",
    "close",
    "bid_open",
    "bid_high",
    "bid_low",
    "bid_close",
    "ask_open",
    "ask_high",
    "ask_low",
    "ask_close",
    "volume_type",
    "volume",
)

MALFORMED_ROW = "MALFORMED_ROW"
AMBIGUOUS_TIMESTAMP = "AMBIGUOUS_TIMESTAMP"
INVALID_NUMERIC = "INVALID_NUMERIC"
INVALID_OHLC = "INVALID_OHLC"
UNKNOWN_PROVIDER_SYMBOL = "UNKNOWN_PROVIDER_SYMBOL"
INSTRUMENT_MISMATCH = "INSTRUMENT_MISMATCH"
CONFLICTING_DUPLICATE = "CONFLICTING_DUPLICATE"

_ZERO_VOLUME_SEQUENCE_THRESHOLD = 5
"""Disclosed heuristic: 5+ consecutive accepted bars (sorted by
`event_timestamp`) reporting `volume_value == 0` is flagged as a
suspicious sequence. Not derived from any vendor documentation — a
conservative, mechanical threshold, same spirit as `marketdata.
integrity.check_stale_data`'s `max_age_multiplier`."""


class UnsupportedTimezoneError(ValueError):
    """Raised when a file declares any `timestamp_timezone` other than
    `"UTC"` — fail-closed rather than guessing at an IANA zone's
    session/DST behaviour (B-01/B-08/B-09 unresolved)."""


@dataclass(frozen=True, slots=True)
class RejectedRow:
    line_number: int
    reason_code: str
    detail: str


@dataclass(frozen=True, slots=True)
class ImportResult:
    accepted_bars: tuple[ImportedBar, ...]
    rejected_rows: tuple[RejectedRow, ...]
    rows_read: int
    duplicate_count: int
    conflicting_duplicate_count: int
    out_of_order_count: int
    weekend_anomaly_count: int
    session_anomaly_count: int
    precision_inconsistency_detected: bool
    zero_volume_sequence_detected: bool


def _parse_event_timestamp(*, text: str, declared_timezone: str) -> datetime:
    declared = declared_timezone.strip()
    if declared.upper() != "UTC":
        raise UnsupportedTimezoneError(
            f"unsupported timestamp_timezone {declared_timezone!r} — only "
            f"'UTC' is supported this milestone (B-01/B-08/B-09 session/"
            f"timezone conventions are unresolved; see docs/39)"
        )
    normalized = text.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"unparseable event_timestamp {text!r}: {exc}") from exc
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    offset = parsed.utcoffset()
    if offset != timedelta(0):
        raise ValueError(
            f"event_timestamp {text!r} carries explicit offset {offset} "
            f"which conflicts with declared timestamp_timezone='UTC'"
        )
    return parsed.astimezone(UTC)


def _parse_optional_quad(
    *, open_s: str, high_s: str, low_s: str, close_s: str, label: str
) -> PriceQuad | None:
    values = [open_s.strip(), high_s.strip(), low_s.strip(), close_s.strip()]
    filled = [v for v in values if v]
    if not filled:
        return None
    if len(filled) != 4:
        raise ValueError(f"{label} quad must be fully present or fully empty")
    return PriceQuad(
        open=Price.from_str(values[0]),
        high=Price.from_str(values[1]),
        low=Price.from_str(values[2]),
        close=Price.from_str(values[3]),
    )


def _parse_volume(
    *, volume_type_s: str, volume_s: str
) -> tuple[VolumeType, int | None]:
    volume_type_s = volume_type_s.strip()
    volume_s = volume_s.strip()
    volume_type: VolumeType
    if volume_type_s == "":
        volume_type = "unknown"
    elif volume_type_s in ("tick_volume", "real_volume", "unknown"):
        volume_type = volume_type_s  # type: ignore[assignment]
    else:
        raise ValueError(f"unrecognised volume_type {volume_type_s!r}")
    if volume_s == "":
        return volume_type, None
    if volume_type == "unknown":
        raise ValueError(
            "volume value supplied without a declared volume_type — a "
            "volume figure with unknown semantics must never be silently "
            "treated as real traded volume"
        )
    try:
        volume_value = int(volume_s)
    except ValueError as exc:
        raise ValueError(f"unparseable volume {volume_s!r}: {exc}") from exc
    if volume_value < 0:
        raise ValueError("volume must be >= 0")
    return volume_type, volume_value


def is_weekend_anomaly(ts: datetime) -> bool:
    """Provisional, disclosed, mechanical rule — not a confirmed session
    calendar (B-08 unresolved, docs/39): flags any bar between Saturday
    00:00 UTC and Sunday 21:00 UTC, the commonly-cited de-facto global
    FX/metals/index weekend closure window. Exists only to catch grossly
    anomalous weekend data, not to authoritatively define trading
    hours."""
    if ts.weekday() == 5:
        return True
    return ts.weekday() == 6 and ts.hour < 21


def is_session_boundary_misaligned(ts: datetime, timeframe: str) -> bool:
    """A bar whose `event_timestamp` does not fall on its timeframe's
    UTC-epoch grid boundary — mechanical, no session-calendar knowledge
    required (unlike weekend closure above)."""
    seconds = DATASET_TIMEFRAME_SECONDS[timeframe]
    return int(ts.timestamp()) % seconds != 0


def import_dataset_file(
    path: Path,
    *,
    source_provider: str,
    canonical_instrument: str,
    asset_class: AssetClass,
    timeframe: str,
    source_dataset_id: str,
    source_revision: str,
) -> ImportResult:
    """Read one CSV file end to end and return every deterministic
    detection finding (Milestone 23 brief, deliverable 3). Does not
    persist or certify anything — that is `dataset_certification`'s job,
    consuming this function's output.
    """
    if timeframe not in DATASET_TIMEFRAME_SECONDS:
        raise ValueError(
            f"timeframe {timeframe!r} not supported "
            f"({sorted(DATASET_TIMEFRAME_SECONDS)})"
        )
    ingestion_timestamp = datetime.now(UTC)
    rejected: list[RejectedRow] = []
    candidates: list[tuple[int, ImportedBar]] = []
    rows_read = 0

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing_columns = set(_EXPECTED_COLUMNS) - set(reader.fieldnames or ())
        if missing_columns:
            raise ValueError(
                f"{path}: missing required column(s) {sorted(missing_columns)}"
            )
        for line_number, row in enumerate(reader, start=2):
            rows_read += 1
            try:
                bar, _event_timestamp = _parse_row(
                    row,
                    source_provider=source_provider,
                    canonical_instrument=canonical_instrument,
                    asset_class=asset_class,
                    timeframe=timeframe,
                    source_dataset_id=source_dataset_id,
                    source_revision=source_revision,
                    ingestion_timestamp=ingestion_timestamp,
                )
            except (
                ValueError,
                UnsupportedTimezoneError,
            ) as exc:
                reason_code = (
                    AMBIGUOUS_TIMESTAMP
                    if isinstance(exc, UnsupportedTimezoneError)
                    else _classify_reason(exc)
                )
                rejected.append(
                    RejectedRow(
                        line_number=line_number,
                        reason_code=reason_code,
                        detail=str(exc),
                    )
                )
                continue
            candidates.append((line_number, bar))

    return accumulate_bars(
        parsed_candidates=candidates, initial_rejected=rejected, rows_read=rows_read
    )


def accumulate_bars(
    *,
    parsed_candidates: Iterable[tuple[int, ImportedBar]],
    initial_rejected: Iterable[RejectedRow],
    rows_read: int,
) -> ImportResult:
    """Shared, source-independent finalisation over already-parsed,
    already quality-flagged `ImportedBar` candidates (in arrival order):
    duplicate/conflicting-duplicate detection by natural key, out-of-
    order-arrival detection (by iteration order, not timestamp order),
    weekend/session anomaly tallying (already flagged per-bar by the
    caller's own parsing — this function adds no per-bar flags of its
    own), and dataset-level precision-inconsistency / suspicious-zero-
    volume-sequence detection.

    `import_dataset_file` (CSV) and any vendor-adapter import path (e.g.
    `dataset_vendor_lse.py`) both delegate to this one function rather
    than reimplementing any of this detection independently — Milestone
    23's own "do not duplicate logic already present in marketdata"
    discipline, applied to itself.

    Each candidate's `int` half is a source-relative position reference
    (a CSV line number for the file path; a fetched-sequence position for
    a vendor-adapter path) — carried through only so a newly-detected
    conflicting duplicate can cite where the conflicting copy came from;
    it is never interpreted as a byte offset or assumed to be a CSV line
    number specifically.
    """
    rejected: list[RejectedRow] = list(initial_rejected)
    accepted_by_key: dict[tuple[str, str, datetime], ImportedBar] = {}
    duplicate_count = 0
    conflicting_duplicate_count = 0
    out_of_order_count = 0
    weekend_anomaly_count = 0
    session_anomaly_count = 0
    largest_timestamp_seen: datetime | None = None

    for position, bar in parsed_candidates:
        event_timestamp = bar.event_timestamp
        if largest_timestamp_seen is not None and event_timestamp < (
            largest_timestamp_seen
        ):
            out_of_order_count += 1
        largest_timestamp_seen = (
            event_timestamp
            if largest_timestamp_seen is None
            else max(largest_timestamp_seen, event_timestamp)
        )

        if bar.quality_status == "flagged":
            if "WEEKEND_ANOMALY" in bar.quality_flags:
                weekend_anomaly_count += 1
            if "SESSION_BOUNDARY_MISALIGNED" in bar.quality_flags:
                session_anomaly_count += 1

        natural_key = (bar.canonical_instrument, bar.timeframe, event_timestamp)
        existing = accepted_by_key.get(natural_key)
        if existing is None:
            accepted_by_key[natural_key] = bar
            continue
        if _same_content(existing, bar):
            duplicate_count += 1
            continue
        conflicting_duplicate_count += 1
        rejected.append(
            RejectedRow(
                line_number=position,
                reason_code=CONFLICTING_DUPLICATE,
                detail=(
                    f"natural key {natural_key!r} already has a "
                    f"different payload — redelivery with different "
                    f"content is never silently accepted as a "
                    f"correction"
                ),
            )
        )

    accepted_bars = tuple(
        sorted(accepted_by_key.values(), key=lambda b: b.event_timestamp)
    )
    precision_inconsistency_detected = (
        len({bar.mid.close.scale for bar in accepted_bars}) > 1
    )
    zero_volume_sequence_detected = _has_zero_volume_sequence(accepted_bars)

    return ImportResult(
        accepted_bars=accepted_bars,
        rejected_rows=tuple(rejected),
        rows_read=rows_read,
        duplicate_count=duplicate_count,
        conflicting_duplicate_count=conflicting_duplicate_count,
        out_of_order_count=out_of_order_count,
        weekend_anomaly_count=weekend_anomaly_count,
        session_anomaly_count=session_anomaly_count,
        precision_inconsistency_detected=precision_inconsistency_detected,
        zero_volume_sequence_detected=zero_volume_sequence_detected,
    )


def _classify_reason(exc: ValueError) -> str:
    message = str(exc)
    if "unparseable event_timestamp" in message or "conflicts with declared" in message:
        return AMBIGUOUS_TIMESTAMP
    if "quad" in message or "high must be" in message or "low must be" in message:
        return INVALID_OHLC
    if "not a valid decimal" in message or "not a finite decimal" in message:
        return INVALID_NUMERIC
    return MALFORMED_ROW


def _parse_row(
    row: dict[str, str],
    *,
    source_provider: str,
    canonical_instrument: str,
    asset_class: AssetClass,
    timeframe: str,
    source_dataset_id: str,
    source_revision: str,
    ingestion_timestamp: datetime,
) -> tuple[ImportedBar, datetime]:
    provider_symbol = (row.get("provider_symbol") or "").strip()
    if not provider_symbol:
        raise ValueError("provider_symbol must not be empty")
    resolved = resolve_canonical_symbol(
        source_provider=source_provider, provider_symbol=provider_symbol
    )
    if resolved is None:
        raise ValueError(
            f"no registered instrument maps provider={source_provider!r} "
            f"symbol={provider_symbol!r} to a canonical instrument"
        )
    if resolved != canonical_instrument:
        raise ValueError(
            f"provider_symbol {provider_symbol!r} resolves to "
            f"{resolved!r}, not the declared canonical_instrument "
            f"{canonical_instrument!r}"
        )

    event_timestamp = _parse_event_timestamp(
        text=row["event_timestamp"], declared_timezone=row["timestamp_timezone"]
    )
    mid = _parse_optional_quad(
        open_s=row["open"],
        high_s=row["high"],
        low_s=row["low"],
        close_s=row["close"],
        label="mid",
    )
    if mid is None:
        raise ValueError("mid OHLC (open/high/low/close) must not be empty")
    bid = _parse_optional_quad(
        open_s=row["bid_open"],
        high_s=row["bid_high"],
        low_s=row["bid_low"],
        close_s=row["bid_close"],
        label="bid",
    )
    ask = _parse_optional_quad(
        open_s=row["ask_open"],
        high_s=row["ask_high"],
        low_s=row["ask_low"],
        close_s=row["ask_close"],
        label="ask",
    )
    volume_type, volume_value = _parse_volume(
        volume_type_s=row["volume_type"], volume_s=row["volume"]
    )

    flags: list[str] = []
    if is_weekend_anomaly(event_timestamp):
        flags.append("WEEKEND_ANOMALY")
    if is_session_boundary_misaligned(event_timestamp, timeframe):
        flags.append("SESSION_BOUNDARY_MISALIGNED")
    quality_status: BarQualityStatus = "flagged" if flags else "ok"

    bar = ImportedBar(
        canonical_instrument=canonical_instrument,
        provider_instrument=provider_symbol,
        asset_class=asset_class,
        timeframe=timeframe,
        event_timestamp=event_timestamp,
        source_timestamp_text=row["event_timestamp"],
        source_timezone_label=row["timestamp_timezone"],
        mid=mid,
        bid=bid,
        ask=ask,
        volume_type=volume_type,
        volume_value=volume_value,
        source_provider=source_provider,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        ingestion_timestamp=ingestion_timestamp,
        quality_status=quality_status,
        quality_flags=tuple(flags),
    )
    return bar, event_timestamp


def _same_content(a: ImportedBar, b: ImportedBar) -> bool:
    def quad_key(q: PriceQuad | None) -> tuple[object, ...] | None:
        if q is None:
            return None
        return (
            (q.open.mantissa, q.open.scale),
            (q.high.mantissa, q.high.scale),
            (q.low.mantissa, q.low.scale),
            (q.close.mantissa, q.close.scale),
        )

    return (
        quad_key(a.mid) == quad_key(b.mid)
        and quad_key(a.bid) == quad_key(b.bid)
        and quad_key(a.ask) == quad_key(b.ask)
        and a.volume_type == b.volume_type
        and a.volume_value == b.volume_value
    )


def _has_zero_volume_sequence(bars: Iterable[ImportedBar]) -> bool:
    run = 0
    for bar in bars:
        if bar.volume_type != "unknown" and bar.volume_value == 0:
            run += 1
            if run >= _ZERO_VOLUME_SEQUENCE_THRESHOLD:
                return True
        else:
            run = 0
    return False
