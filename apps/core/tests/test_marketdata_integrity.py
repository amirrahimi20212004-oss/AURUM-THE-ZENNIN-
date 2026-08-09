"""T-INT/T-FAIL for the DB-backed data-integrity checks (docs/04 §4, §11;
task scope item 5). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from aurum_contracts import DataQualityChanged
from sqlalchemy.exc import IntegrityError

from aurum_core.common.eventbus import EventBus
from aurum_core.marketdata import (
    build_candles,
    ingest_historical_bars,
    normalise_raw_bars,
    run_integrity_checks,
)
from aurum_core.marketdata.adapters.base import (
    HistoricalBar,
    HistoricalMarketDataAdapter,
)
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.integrity import (
    check_duplicate_candles,
    check_invalid_ohlc_candles,
    check_missing_intervals,
    check_out_of_order_arrivals,
    check_stale_data,
    check_vendor_precision_inconsistency,
)
from aurum_core.marketdata.models import Candle
from support.marketdata_fake_adapter import FakeAdapter, generate_1m_bars
from support.marketdata_window import IngestWindow

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def _ingest_normalise_build(
    *,
    instrument: str,
    start: datetime,
    end: datetime,
    adapter: HistoricalMarketDataAdapter | None = None,
) -> None:
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    ingest_historical_bars(adapter or FixtureFileAdapter(_FIXTURE_DIR), **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=end,
    )


def test_check_missing_intervals_passes_on_complete_range() -> None:
    start = datetime(2024, 1, 2, 1, 10, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 20, tzinfo=UTC)
    _ingest_normalise_build(instrument="XAU/USD", start=start, end=end)
    finding = check_missing_intervals(
        instrument="XAU/USD", timeframe="5m", start=start, end=end
    )
    assert finding.passed is True


def test_check_missing_intervals_detects_a_gap() -> None:
    # Unique per invocation: a shared "XAU/USD" range could have already
    # been completed by some other test's broader range in an earlier
    # suite run (candles are append-only and idempotent, so a "missing"
    # window can silently stop being missing once any test ever builds
    # it), which would break this test's premise on a persistent Postgres.
    instrument = f"XAU/USD-MISSING-GAP-TEST-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 1, 20, tzinfo=UTC)
    only_one_window_end = datetime(2024, 1, 2, 1, 25, tzinfo=UTC)
    full_end = datetime(2024, 1, 2, 1, 30, tzinfo=UTC)
    # Only ingest/build the first 5m window, not the second.
    _ingest_normalise_build(
        instrument=instrument,
        start=start,
        end=only_one_window_end,
        adapter=FakeAdapter(generate_1m_bars(instrument, start, only_one_window_end)),
    )
    finding = check_missing_intervals(
        instrument=instrument, timeframe="5m", start=start, end=full_end
    )
    assert finding.passed is False
    assert "missing" in finding.reasons[0]


def test_check_duplicate_candles_passes_on_clean_data() -> None:
    start = datetime(2024, 1, 2, 1, 30, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 35, tzinfo=UTC)
    _ingest_normalise_build(instrument="XAU/USD", start=start, end=end)
    finding = check_duplicate_candles(
        instrument="XAU/USD", timeframe="5m", start=start, end=end
    )
    assert finding.passed is True


def test_database_constraint_structurally_prevents_duplicate_candles() -> None:
    """The unique constraint (instrument, timeframe, close_time,
    candle_build_version) makes a true duplicate impossible via any
    insert path, application bug or not — proven directly at the DB
    level, not merely asserted by application logic."""
    instrument = "XAU/USD-DUP-CONSTRAINT-TEST"
    close_time = datetime(2024, 6, 10, 0, 5, tzinfo=UTC)
    # Unique build_version per invocation (see
    # test_check_invalid_ohlc_detects_corrupted_row for why) so the seed
    # insert itself never collides with a prior suite run.
    build_version = f"dup-test-{uuid4().hex[:8]}"
    row_kwargs = {
        "close_time": close_time,
        "candle_id": f"dup-test-1-{build_version}",
        "instrument": instrument,
        "timeframe": "5m",
        "open_time": datetime(2024, 6, 10, 0, 0, tzinfo=UTC),
        "open_mantissa": 190000,
        "open_scale": 2,
        "high_mantissa": 190100,
        "high_scale": 2,
        "low_mantissa": 189900,
        "low_scale": 2,
        "close_mantissa": 190050,
        "close_scale": 2,
        "volume": None,
        "candle_build_version": build_version,
        "source_l1_ids": [],
        "is_synthetic": True,
        "created_at": datetime.now(UTC),
    }
    with session_scope() as session:
        session.add(Candle(**row_kwargs))
    with pytest.raises(IntegrityError), session_scope() as session:
        session.add(
            Candle(**{**row_kwargs, "candle_id": f"dup-test-2-{build_version}"})
        )


def test_check_invalid_ohlc_detects_corrupted_row() -> None:
    instrument = "XAU/USD-BAD-OHLC-DIRECT-TEST"
    close_time = datetime(2024, 6, 11, 0, 5, tzinfo=UTC)
    # A unique build_version per test invocation keeps the natural key
    # (instrument, timeframe, close_time, candle_build_version) fresh
    # across repeated suite runs against a persistent Postgres — the
    # unique constraint would otherwise reject this seed insert itself.
    build_version = f"corrupt-test-{uuid4().hex[:8]}"
    with session_scope() as session:
        session.add(
            Candle(
                close_time=close_time,
                candle_id=f"bad-ohlc-direct-{build_version}",
                instrument=instrument,
                timeframe="5m",
                open_time=datetime(2024, 6, 11, 0, 0, tzinfo=UTC),
                open_mantissa=190000,
                open_scale=2,
                high_mantissa=189000,
                high_scale=2,  # high below open — corrupted
                low_mantissa=188000,
                low_scale=2,
                close_mantissa=190050,
                close_scale=2,
                volume=None,
                candle_build_version=build_version,
                source_l1_ids=[],
                is_synthetic=True,
                created_at=datetime.now(UTC),
            )
        )
    finding = check_invalid_ohlc_candles(
        instrument=instrument,
        timeframe="5m",
        start=datetime(2024, 6, 11, 0, 0, tzinfo=UTC),
        end=close_time,
    )
    assert finding.passed is False
    # Accumulated corrupted rows from prior suite runs (each with its own
    # unique build_version) may also be in range — assert this run's own
    # finding is present, not that it's the only one.
    assert any(
        f"bad-ohlc-direct-{build_version}" in reason for reason in finding.reasons
    )


def test_check_out_of_order_arrivals_detects_reversed_delivery() -> None:
    instrument = "XAU/USD-OOO-TEST"
    later = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 12, 0, 5, tzinfo=UTC),
        open="1900.00",
        high="1901.00",
        low="1899.00",
        close="1900.50",
        volume=None,
        raw_payload={
            "open": "1900.00",
            "high": "1901.00",
            "low": "1899.00",
            "close": "1900.50",
        },
    )
    earlier = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 12, 0, 0, tzinfo=UTC),
        open="1899.00",
        high="1900.00",
        low="1898.00",
        close="1899.50",
        volume=None,
        raw_payload={
            "open": "1899.00",
            "high": "1900.00",
            "low": "1898.00",
            "close": "1899.50",
        },
    )
    # Deliver the later-timed bar first, then the earlier-timed one.
    ingest_historical_bars(
        FakeAdapter([later, earlier]),
        instrument=instrument,
        resolution="1m",
        start=datetime(2024, 6, 12, 0, 0, tzinfo=UTC),
        end=datetime(2024, 6, 12, 0, 10, tzinfo=UTC),
    )
    finding = check_out_of_order_arrivals(
        instrument=instrument,
        resolution="1m",
        start=datetime(2024, 6, 12, 0, 0, tzinfo=UTC),
        end=datetime(2024, 6, 12, 0, 10, tzinfo=UTC),
    )
    assert finding.passed is False


def test_check_vendor_precision_inconsistency_detects_scale_change() -> None:
    instrument = "XAU/USD-PRECISION-TEST"
    two_dp = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 13, 0, 0, tzinfo=UTC),
        open="1900.00",
        high="1901.00",
        low="1899.00",
        close="1900.50",
        volume=None,
        raw_payload={
            "open": "1900.00",
            "high": "1901.00",
            "low": "1899.00",
            "close": "1900.50",
        },
    )
    three_dp = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 13, 0, 1, tzinfo=UTC),
        open="1900.500",
        high="1901.000",
        low="1899.500",
        close="1900.750",
        volume=None,
        raw_payload={
            "open": "1900.500",
            "high": "1901.000",
            "low": "1899.500",
            "close": "1900.750",
        },
    )
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": datetime(2024, 6, 13, 0, 0, tzinfo=UTC),
        "end": datetime(2024, 6, 13, 0, 5, tzinfo=UTC),
    }
    ingest_historical_bars(FakeAdapter([two_dp, three_dp]), **window)
    normalise_raw_bars(**window)
    finding = check_vendor_precision_inconsistency(
        instrument=instrument, resolution="1m", start=window["start"], end=window["end"]
    )
    assert finding.passed is False


def test_check_stale_data_with_no_candles_fails() -> None:
    finding = check_stale_data(
        instrument="XAU/USD-NEVER-INGESTED", timeframe="5m", as_of=datetime.now(UTC)
    )
    assert finding.passed is False
    assert "no candles" in finding.reasons[0]


def test_check_stale_data_passes_when_recent() -> None:
    start = datetime(2024, 1, 2, 1, 40, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 45, tzinfo=UTC)
    _ingest_normalise_build(instrument="XAU/USD", start=start, end=end)
    finding = check_stale_data(instrument="XAU/USD", timeframe="5m", as_of=end)
    assert finding.passed is True


def test_check_stale_data_fails_when_far_in_future() -> None:
    start = datetime(2024, 1, 2, 1, 45, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 50, tzinfo=UTC)
    _ingest_normalise_build(instrument="XAU/USD", start=start, end=end)
    far_future = end.replace(year=2030)
    finding = check_stale_data(instrument="XAU/USD", timeframe="5m", as_of=far_future)
    assert finding.passed is False


def test_run_integrity_checks_excludes_synthetic_source_from_verified() -> None:
    """P-11: fixture (synthetic) data can never become `verified`, no
    matter how clean it looks — this is the central architectural
    consequence of ingesting only through a synthetic-tagged adapter."""
    start = datetime(2024, 1, 2, 2, 10, tzinfo=UTC)
    end = datetime(2024, 1, 2, 2, 15, tzinfo=UTC)
    _ingest_normalise_build(instrument="XAU/USD", start=start, end=end)
    report = run_integrity_checks(
        instrument="XAU/USD", timeframe="5m", start=start, end=end
    )
    assert report.new_state == "suspect"
    assert "SYNTHETIC_SOURCE_EXCLUDED_FROM_VERIFIED" in report.reasons


def test_run_integrity_checks_bad_on_missing_intervals() -> None:
    # Unique per invocation (same reasoning as the two tests below).
    # This test's premise is that the 5m slot closing at `full_end` has
    # *no* data, so the missing-interval check fails. A shared "XAU/USD"
    # cannot guarantee that against a persistent database: real XAU/USD
    # history now covers 2022-2026, which fills the very slot the test
    # needs empty and flips the verdict to "verified". The instrument is
    # isolated rather than the assertion relaxed — the behaviour under
    # test is unchanged, only its precondition is made real.
    instrument = f"XAU/USD-MISSING-INTERVAL-TEST-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 2, 20, tzinfo=UTC)
    incomplete_end = datetime(2024, 1, 2, 2, 23, tzinfo=UTC)
    full_end = datetime(2024, 1, 2, 2, 25, tzinfo=UTC)
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": incomplete_end,
    }
    ingest_historical_bars(
        FakeAdapter(generate_1m_bars(instrument, start, incomplete_end)), **window
    )
    normalise_raw_bars(**window)
    report = run_integrity_checks(
        instrument=instrument, timeframe="5m", start=start, end=full_end
    )
    assert report.new_state == "bad"


def test_run_integrity_checks_second_call_with_same_verdict_does_not_retransition() -> (
    None
):
    # A unique-per-invocation instrument (never queried by any other
    # test or prior suite run) guarantees a genuine genesis transition
    # (previous_state == "unknown") on the first call — `transitioned`
    # depends on that history, unlike `new_state` (always freshly
    # recomputed regardless of prior runs).
    instrument = f"XAU/USD-RETRANSITION-TEST-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 2, 30, tzinfo=UTC)
    end = datetime(2024, 1, 2, 2, 35, tzinfo=UTC)
    _ingest_normalise_build(
        instrument=instrument,
        start=start,
        end=end,
        adapter=FakeAdapter(generate_1m_bars(instrument, start, end)),
    )
    first = run_integrity_checks(
        instrument=instrument, timeframe="5m", start=start, end=end
    )
    second = run_integrity_checks(
        instrument=instrument, timeframe="5m", start=start, end=end
    )
    assert first.transitioned is True
    assert second.transitioned is False
    assert second.new_state == first.new_state


def test_run_integrity_checks_publishes_data_quality_changed_on_real_transition() -> (
    None
):
    # Unique per invocation (see the retransition test above for why):
    # this test's premise requires a genuine genesis transition and a
    # region no prior suite run has ever written corrupted data into.
    instrument = f"XAU/USD-DQC-EVENT-TEST-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 2, 40, tzinfo=UTC)
    end = datetime(2024, 1, 2, 2, 45, tzinfo=UTC)
    _ingest_normalise_build(
        instrument=instrument,
        start=start,
        end=end,
        adapter=FakeAdapter(generate_1m_bars(instrument, start, end)),
    )
    bus = EventBus()
    received: list[DataQualityChanged] = []
    bus.subscribe(DataQualityChanged, received.append)

    # First call: genesis transition (unknown -> suspect, synthetic
    # source) — no event (see run_integrity_checks docstring).
    first = run_integrity_checks(
        instrument=instrument, timeframe="5m", start=start, end=end, bus=bus
    )
    assert first.new_state == "suspect"
    assert received == []

    # Inject a corrupted row at the *same* close_time under a different,
    # unique-per-run build_version (never touches the unique constraint,
    # and never collides with a prior suite run) so a re-scan of the
    # identical [start, end) region now finds an OHLC violation.
    corrupt_build_version = f"v1-corrupt-{uuid4().hex[:8]}"
    with session_scope() as session:
        session.add(
            Candle(
                close_time=end,
                candle_id=f"dqc-event-test-corrupt-{corrupt_build_version}",
                instrument=instrument,
                timeframe="5m",
                open_time=start,
                open_mantissa=190000,
                open_scale=2,
                high_mantissa=189000,
                high_scale=2,  # high below open — corrupted
                low_mantissa=188000,
                low_scale=2,
                close_mantissa=190050,
                close_scale=2,
                volume=None,
                candle_build_version=corrupt_build_version,
                source_l1_ids=[],
                is_synthetic=True,
                created_at=datetime.now(UTC),
            )
        )

    # Second call, identical range -> real transition (suspect -> bad) -> event.
    second = run_integrity_checks(
        instrument=instrument, timeframe="5m", start=start, end=end, bus=bus
    )
    assert second.new_state == "bad"
    assert len(received) == 1
    assert received[0].previous_state == "suspect"
    assert received[0].new_state == "bad"
    assert received[0].layer == "L2"
