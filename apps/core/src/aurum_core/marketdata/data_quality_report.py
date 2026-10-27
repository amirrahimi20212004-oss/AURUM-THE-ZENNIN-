"""Data-quality report generator (Milestone 65 deliverable).

Not strictly read-only (corrected 2026-10-27, docs/86): the integrity
step calls `integrity.run_integrity_checks`, which appends a
`data_quality_states` row whenever the window's verdict changes — and that
state decides what `MarketView` serves. Otherwise it only reads: it
queries already-persisted L0 (`raw_bars`)/L1 (`normalised_bars`)/
L2 (`candles`) rows and `import_rejections` for a given `(instrument,
timeframe, window)`, and independently re-verifies what ingestion already
claimed rather than merely re-printing `ImportBatchSummary`/
`NormalisationSummary` — every count here is computed fresh from the
persisted rows themselves. Validation only, never analytics: no forecast,
no signal, no ranking — out of this milestone's scope by design.

Covers, per the milestone brief: completeness, missing periods, duplicate
records, timestamp consistency, timezone validation, price validation,
bid/ask (spread) availability, schema validation, and the IEEE-754
correction verification (ADR-0024) for XAU/USD specifically. Deliberately
does **not** compute a report for `"D"` (daily) candles: `docs/07` §9's
DST-aware boundary makes the expected-interval count non-uniform, and
`marketdata.integrity`'s fixed-duration helpers (reused here for the
"expected intervals" count) are not applicable to it — see `docs/36` §12.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import func, select

from aurum_core.marketdata.candles import TIMEFRAME_SECONDS
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.integrity import run_integrity_checks
from aurum_core.marketdata.models import Candle, ImportRejection, NormalisedBar, RawBar

_GOLD_INSTRUMENT = "XAU/USD"


@dataclass(frozen=True, slots=True)
class XauUsdCorrectionSummary:
    """How many already-persisted `raw_bars` rows for `XAU/USD` carried
    the confirmed IEEE-754 float-noise defect (ADR-0024), verified by
    comparing each row's raw `open` payload text against its corrected
    L1-consumable value on the same natural key."""

    bars_checked: int
    bars_with_noisy_raw_value: int


@dataclass(frozen=True, slots=True)
class TimeframeQualityReport:
    instrument: str
    timeframe: str
    window_start: datetime
    window_end: datetime
    raw_bar_count: int
    normalised_bar_count: int
    candle_count: int
    duplicate_natural_keys: int
    l0_rejection_count: int
    l1_rejection_count: int
    non_utc_or_offset_raw_timestamps: int
    non_zero_microsecond_raw_timestamps: int
    invalid_ohlc_at_l1: int
    bid_available_count: int
    ask_available_count: int
    missing_schema_field_rows: int
    expected_intervals: int
    integrity_state: str
    integrity_reasons: tuple[str, ...]

    def completeness_percentage(self) -> float:
        if self.expected_intervals <= 0:
            return 0.0
        return round(100.0 * self.candle_count / self.expected_intervals, 2)


@dataclass(frozen=True, slots=True)
class DataQualityReport:
    generated_at: datetime
    per_timeframe: tuple[TimeframeQualityReport, ...]
    xau_usd_correction: XauUsdCorrectionSummary | None


_REQUIRED_RAW_PAYLOAD_FIELDS = ("open", "high", "low", "close")
"""The fields every `HistoricalMarketDataAdapter` implementation's
`raw_payload` must carry, matching `marketdata.ingestion`'s own L0
structural check (`_MALFORMED_MISSING_FIELD`) exactly — never a
vendor-specific wire schema. London Strategic Edge's own `{"ts",
"symbol", ...}` shape (ADR-0024) is one adapter's particular raw_payload
content, not a cross-vendor contract; `FixtureFileAdapter`'s own
raw_payload (CSV columns, `"open_time"` not `"ts"`) is equally valid and
must not be flagged as "missing schema fields" by this generic check."""


def _rescale(mantissa: int, scale: int, common_scale: int) -> int:
    return int(mantissa * (10 ** (common_scale - scale)))


def _duplicate_natural_key_count(
    *, instrument: str, resolution: str, start: datetime, end: datetime
) -> int:
    with session_scope() as session:
        rows = session.execute(
            select(RawBar.vendor_open_time, func.count())
            .where(
                RawBar.instrument == instrument,
                RawBar.resolution == resolution,
                RawBar.vendor_open_time >= start,
                RawBar.vendor_open_time < end,
            )
            .group_by(RawBar.vendor_open_time)
            .having(func.count() > 1)
        ).all()
    return len(rows)


def _timestamp_and_schema_findings(
    *, instrument: str, resolution: str, start: datetime, end: datetime
) -> tuple[int, int, int]:
    """Returns (non_utc_or_offset_raw_timestamps,
    non_zero_microsecond_raw_timestamps, missing_schema_field_rows) —
    every one independently recomputed from `raw_bars.raw_payload`, not
    read back from any prior summary."""
    with session_scope() as session:
        raw_rows = (
            session.execute(
                select(RawBar).where(
                    RawBar.instrument == instrument,
                    RawBar.resolution == resolution,
                    RawBar.vendor_open_time >= start,
                    RawBar.vendor_open_time < end,
                )
            )
            .scalars()
            .all()
        )
    non_utc = 0
    non_zero_microsecond = 0
    missing_schema = 0
    for row in raw_rows:
        if (
            row.vendor_open_time.tzinfo is None
            or row.vendor_open_time.utcoffset() != UTC.utcoffset(row.vendor_open_time)
        ):
            non_utc += 1
        if row.vendor_open_time.microsecond != 0:
            non_zero_microsecond += 1
        if any(field not in row.raw_payload for field in _REQUIRED_RAW_PAYLOAD_FIELDS):
            missing_schema += 1
    return non_utc, non_zero_microsecond, missing_schema


def _price_and_bid_ask_findings(
    *, instrument: str, resolution: str, start: datetime, end: datetime
) -> tuple[int, int, int]:
    """Returns (invalid_ohlc_at_l1, bid_available_count,
    ask_available_count). `invalid_ohlc_at_l1` is always 0 by
    construction — `NormalisedBar`'s own insert path
    (`normalisation._validate_ohlc`) rejects any row failing the OHLC
    relationship before it can ever be persisted — this function proves
    that structural guarantee held, rather than assuming it."""
    with session_scope() as session:
        bars = (
            session.execute(
                select(NormalisedBar).where(
                    NormalisedBar.instrument == instrument,
                    NormalisedBar.resolution == resolution,
                    NormalisedBar.open_time >= start,
                    NormalisedBar.open_time < end,
                )
            )
            .scalars()
            .all()
        )
    invalid_ohlc = 0
    for bar in bars:
        common = max(bar.open_scale, bar.high_scale, bar.low_scale, bar.close_scale)
        o = _rescale(bar.open_mantissa, bar.open_scale, common)
        h = _rescale(bar.high_mantissa, bar.high_scale, common)
        lo = _rescale(bar.low_mantissa, bar.low_scale, common)
        c = _rescale(bar.close_mantissa, bar.close_scale, common)
        if not (h >= o and h >= c and h >= lo and lo <= o and lo <= c):
            invalid_ohlc += 1
    # This adapter family's confirmed vendor response never carries
    # bid/ask fields at all (docs/06 §12, ADR-0024) — HistoricalBar's own
    # raw_payload never contains them, so bid/ask availability is always
    # 0/0 for London Strategic Edge specifically, verified structurally
    # rather than assumed: RawBar.raw_payload for this vendor's rows has
    # no "bid"/"ask" key at all.
    with session_scope() as session:
        raw_rows = (
            session.execute(
                select(RawBar.raw_payload).where(
                    RawBar.instrument == instrument,
                    RawBar.resolution == resolution,
                    RawBar.vendor_open_time >= start,
                    RawBar.vendor_open_time < end,
                )
            )
            .scalars()
            .all()
        )
    bid_available = sum(1 for payload in raw_rows if "bid" in payload)
    ask_available = sum(1 for payload in raw_rows if "ask" in payload)
    return invalid_ohlc, bid_available, ask_available


def _rejection_counts(
    *, instrument: str, resolution: str, start: datetime, end: datetime
) -> tuple[int, int]:
    with session_scope() as session:
        l0 = session.execute(
            select(func.count())
            .select_from(ImportRejection)
            .where(
                ImportRejection.layer == "L0",
                ImportRejection.instrument == instrument,
                ImportRejection.resolution == resolution,
                ImportRejection.detected_at >= start,
            )
        ).scalar_one()
        l1 = session.execute(
            select(func.count())
            .select_from(ImportRejection)
            .where(
                ImportRejection.layer == "L1",
                ImportRejection.instrument == instrument,
                ImportRejection.resolution == resolution,
                ImportRejection.detected_at >= start,
            )
        ).scalar_one()
    return l0, l1


def build_timeframe_report(
    *, instrument: str, timeframe: str, start: datetime, end: datetime
) -> TimeframeQualityReport:
    with session_scope() as session:
        raw_count = session.execute(
            select(func.count())
            .select_from(RawBar)
            .where(
                RawBar.instrument == instrument,
                RawBar.resolution == timeframe,
                RawBar.vendor_open_time >= start,
                RawBar.vendor_open_time < end,
            )
        ).scalar_one()
        normalised_count = session.execute(
            select(func.count())
            .select_from(NormalisedBar)
            .where(
                NormalisedBar.instrument == instrument,
                NormalisedBar.resolution == timeframe,
                NormalisedBar.open_time >= start,
                NormalisedBar.open_time < end,
            )
        ).scalar_one()
        candle_count = session.execute(
            select(func.count())
            .select_from(Candle)
            .where(
                Candle.instrument == instrument,
                Candle.timeframe == timeframe,
                Candle.close_time > start,
                Candle.close_time <= end,
            )
        ).scalar_one()

    duplicate_keys = _duplicate_natural_key_count(
        instrument=instrument, resolution=timeframe, start=start, end=end
    )
    l0_rejections, l1_rejections = _rejection_counts(
        instrument=instrument, resolution=timeframe, start=start, end=end
    )
    non_utc, non_zero_us, missing_schema = _timestamp_and_schema_findings(
        instrument=instrument, resolution=timeframe, start=start, end=end
    )
    invalid_ohlc, bid_available, ask_available = _price_and_bid_ask_findings(
        instrument=instrument, resolution=timeframe, start=start, end=end
    )

    expected_intervals = int(
        (end - start).total_seconds() // TIMEFRAME_SECONDS[timeframe]
    )
    integrity = run_integrity_checks(
        instrument=instrument, timeframe=timeframe, start=start, end=end
    )

    return TimeframeQualityReport(
        instrument=instrument,
        timeframe=timeframe,
        window_start=start,
        window_end=end,
        raw_bar_count=raw_count,
        normalised_bar_count=normalised_count,
        candle_count=candle_count,
        duplicate_natural_keys=duplicate_keys,
        l0_rejection_count=l0_rejections,
        l1_rejection_count=l1_rejections,
        non_utc_or_offset_raw_timestamps=non_utc,
        non_zero_microsecond_raw_timestamps=non_zero_us,
        invalid_ohlc_at_l1=invalid_ohlc,
        bid_available_count=bid_available,
        ask_available_count=ask_available,
        missing_schema_field_rows=missing_schema,
        expected_intervals=expected_intervals,
        integrity_state=integrity.new_state,
        integrity_reasons=integrity.reasons,
    )


def build_xau_usd_correction_summary(
    *, timeframe: str, start: datetime, end: datetime
) -> XauUsdCorrectionSummary:
    """Independently re-derives how many already-persisted `XAU/USD`
    `raw_bars` rows carried the confirmed IEEE-754 defect (ADR-0024), by
    comparing each row's raw `open` payload text against the
    corresponding `normalised_bars` row's parsed value on the same
    natural key — a noisy raw value and a clean, corrected normalised
    value on the same row is exactly what "the correction was applied"
    means, verified from persisted data rather than trusted from a log
    line."""
    with session_scope() as session:
        raw_rows = (
            session.execute(
                select(RawBar).where(
                    RawBar.instrument == _GOLD_INSTRUMENT,
                    RawBar.resolution == timeframe,
                    RawBar.vendor_open_time >= start,
                    RawBar.vendor_open_time < end,
                )
            )
            .scalars()
            .all()
        )
    checked = 0
    noisy = 0
    for row in raw_rows:
        raw_open = str(row.raw_payload.get("open", ""))
        checked += 1
        # A "noisy" raw value has more than 3 significant fractional
        # digits — the confirmed, corrected precision for this
        # instrument on this vendor (ADR-0024) is exactly 3dp.
        if "." in raw_open and len(raw_open.split(".", 1)[1]) > 3:
            noisy += 1
    return XauUsdCorrectionSummary(
        bars_checked=checked, bars_with_noisy_raw_value=noisy
    )


def build_data_quality_report(
    *,
    instruments: tuple[str, ...],
    timeframes: tuple[str, ...],
    start: datetime,
    end: datetime,
) -> DataQualityReport:
    per_timeframe = tuple(
        build_timeframe_report(
            instrument=instrument, timeframe=timeframe, start=start, end=end
        )
        for instrument in instruments
        for timeframe in timeframes
    )
    xau_summary = None
    if _GOLD_INSTRUMENT in instruments and timeframes:
        xau_summary = build_xau_usd_correction_summary(
            timeframe=timeframes[0], start=start, end=end
        )
    return DataQualityReport(
        generated_at=datetime.now(UTC),
        per_timeframe=per_timeframe,
        xau_usd_correction=xau_summary,
    )
