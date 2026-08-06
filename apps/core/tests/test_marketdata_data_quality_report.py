"""T-INT for `data_quality_report` (Milestone 65 deliverable). Requires a
real Postgres with migrations applied (same as every other DB-backed
`marketdata` test).
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.marketdata import (
    build_candles,
    ingest_historical_bars,
    normalise_raw_bars,
)
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.marketdata.data_quality_report import (
    build_data_quality_report,
    build_timeframe_report,
    build_xau_usd_correction_summary,
)
from support.marketdata_fake_adapter import FakeAdapter, generate_1m_bars
from support.marketdata_window import IngestWindow


def _ingest_normalise_build(
    *, instrument: str, start: datetime, end: datetime, is_synthetic: bool = False
) -> None:
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    adapter = FakeAdapter(
        generate_1m_bars(instrument, start, end), is_synthetic=is_synthetic
    )
    ingest_historical_bars(adapter, **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="1m",
        start=start,
        end=end,
    )


def test_clean_complete_window_reports_full_completeness_and_verified() -> None:
    instrument = f"XAU/USD-DQR-CLEAN-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 5, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 5, 10, tzinfo=UTC)
    _ingest_normalise_build(instrument=instrument, start=start, end=end)

    report = build_timeframe_report(
        instrument=instrument, timeframe="1m", start=start, end=end
    )
    assert report.raw_bar_count == 10
    assert report.normalised_bar_count == 10
    assert report.candle_count == 10
    assert report.duplicate_natural_keys == 0
    assert report.l0_rejection_count == 0
    assert report.l1_rejection_count == 0
    assert report.non_utc_or_offset_raw_timestamps == 0
    assert report.non_zero_microsecond_raw_timestamps == 0
    assert report.invalid_ohlc_at_l1 == 0
    assert report.bid_available_count == 0
    assert report.ask_available_count == 0
    assert report.missing_schema_field_rows == 0
    assert report.completeness_percentage() == 100.0
    assert report.integrity_state == "verified"


def test_incomplete_window_reports_partial_completeness_and_non_verified() -> None:
    instrument = f"XAU/USD-DQR-PARTIAL-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 6, 0, tzinfo=UTC)
    partial_end = datetime(2024, 1, 2, 6, 6, tzinfo=UTC)
    full_end = datetime(2024, 1, 2, 6, 10, tzinfo=UTC)
    _ingest_normalise_build(instrument=instrument, start=start, end=partial_end)

    report = build_timeframe_report(
        instrument=instrument, timeframe="1m", start=start, end=full_end
    )
    assert report.candle_count == 6
    assert report.expected_intervals == 10
    assert report.completeness_percentage() == 60.0
    assert report.integrity_state != "verified"


def test_synthetic_source_is_suspect_not_verified() -> None:
    instrument = f"XAU/USD-DQR-SYNTHETIC-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 7, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 7, 5, tzinfo=UTC)
    _ingest_normalise_build(
        instrument=instrument, start=start, end=end, is_synthetic=True
    )
    report = build_timeframe_report(
        instrument=instrument, timeframe="1m", start=start, end=end
    )
    assert report.integrity_state == "suspect"


def test_xau_usd_correction_summary_detects_noisy_raw_values() -> None:
    instrument = "XAU/USD"
    start = datetime(2024, 1, 2, 8, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 8, 2, tzinfo=UTC)

    noisy_bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=start,
        open="4692.060",
        high="4693.000",
        low="4691.000",
        close="4692.500",
        volume="100",
        raw_payload={
            "ts": start.isoformat(),
            "symbol": instrument,
            "open": "4692.0599999999995",  # noisy: >3 fractional digits
            "high": "4693.0",
            "low": "4691.0",
            "close": "4692.5",
            "volume": "100",
        },
    )
    clean_bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=start.replace(minute=start.minute + 1),
        open="4692.070",
        high="4693.010",
        low="4691.010",
        close="4692.510",
        volume="100",
        raw_payload={
            "ts": start.isoformat(),
            "symbol": instrument,
            "open": "4692.070",  # clean: exactly 3dp
            "high": "4693.01",
            "low": "4691.01",
            "close": "4692.51",
            "volume": "100",
        },
    )
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    ingest_historical_bars(FakeAdapter([noisy_bar, clean_bar]), **window)

    summary = build_xau_usd_correction_summary(timeframe="1m", start=start, end=end)
    assert summary.bars_checked >= 2
    assert summary.bars_with_noisy_raw_value >= 1


def test_full_report_omits_gold_correction_when_no_gold_instrument() -> None:
    instrument = f"EUR/USD-DQR-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 9, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 9, 3, tzinfo=UTC)
    _ingest_normalise_build(instrument=instrument, start=start, end=end)

    report = build_data_quality_report(
        instruments=(instrument,), timeframes=("1m",), start=start, end=end
    )
    assert len(report.per_timeframe) == 1
    assert report.xau_usd_correction is None
