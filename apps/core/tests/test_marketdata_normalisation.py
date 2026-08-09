"""T-INT for L1 normalisation (ADR-0003 exact Price parsing; docs/04 §1,
§7). Requires a real Postgres with migrations applied."""

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from aurum_contracts import Price
from sqlalchemy import select

from aurum_core.marketdata import ingest_historical_bars, normalise_raw_bars
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import ImportRejection, NormalisedBar
from support.marketdata_fake_adapter import FakeAdapter, generate_1m_bars
from support.marketdata_window import IngestWindow

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def test_normalisation_preserves_exact_price_from_fixture_text() -> None:
    ingest_historical_bars(
        FixtureFileAdapter(_FIXTURE_DIR),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
        end=datetime(2024, 1, 2, 0, 1, tzinfo=UTC),
    )
    normalise_raw_bars(
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
        end=datetime(2024, 1, 2, 0, 1, tzinfo=UTC),
    )
    with session_scope() as session:
        row = session.execute(
            select(NormalisedBar).where(
                NormalisedBar.instrument == "XAU/USD",
                # Resolution is part of the natural key: without it this
                # matches every resolution normalised at this instant, and
                # `scalar_one()` raises once XAU/USD carries more than
                # one (real 1h/5m history now does).
                NormalisedBar.resolution == "1m",
                NormalisedBar.open_time == datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
            )
        ).scalar_one()
    # Fixture row: open=1900.00,high=1900.08,low=1899.99,close=1900.08
    assert (
        Price(mantissa=row.open_mantissa, scale=row.open_scale).as_decimal_string()
        == "1900.00"
    )
    assert (
        Price(mantissa=row.high_mantissa, scale=row.high_scale).as_decimal_string()
        == "1900.08"
    )
    assert (
        Price(mantissa=row.low_mantissa, scale=row.low_scale).as_decimal_string()
        == "1899.99"
    )
    assert (
        Price(mantissa=row.close_mantissa, scale=row.close_scale).as_decimal_string()
        == "1900.08"
    )
    assert row.is_synthetic is True


def test_normalisation_is_idempotent_at_same_version() -> None:
    # A distinct, isolated instrument (via FakeAdapter, not the shared
    # "XAU/USD" fixture instrument other test files also normalise)
    # guarantees this test's "first call does real work" premise holds
    # regardless of what other tests in the suite already touched.
    instrument = f"XAU/USD-NORMALISE-IDEMPOTENT-TEST-{uuid4().hex[:8]}"
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": datetime(2024, 6, 20, 0, 0, tzinfo=UTC),
        "end": datetime(2024, 6, 20, 0, 1, tzinfo=UTC),
    }
    ingest_historical_bars(
        FakeAdapter(generate_1m_bars(instrument, window["start"], window["end"])),
        **window,
    )
    first = normalise_raw_bars(**window)
    second = normalise_raw_bars(**window)
    assert first.normalised >= 1
    assert second.candidates == 0
    assert second.normalised == 0


def test_normalisation_rejects_unparseable_price() -> None:
    instrument = "XAU/USD-BADPRICE-TEST"
    bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 2, 0, 0, tzinfo=UTC),
        open="not-a-number",
        high="1901.00",
        low="1899.00",
        close="1900.50",
        volume=None,
        raw_payload={
            "open": "not-a-number",
            "high": "1901.00",
            "low": "1899.00",
            "close": "1900.50",
        },
    )
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": datetime(2024, 6, 2, 0, 0, tzinfo=UTC),
        "end": datetime(2024, 6, 2, 0, 1, tzinfo=UTC),
    }
    ingest_historical_bars(FakeAdapter([bar]), **window)
    result = normalise_raw_bars(**window)
    assert result.candidates == 1
    assert result.rejected == 1
    with session_scope() as session:
        rejections = (
            session.execute(
                select(ImportRejection)
                .where(
                    ImportRejection.instrument == instrument,
                    ImportRejection.layer == "L1",
                )
                .order_by(ImportRejection.id)
            )
            .scalars()
            .all()
        )
    # >= 1, not == 1: a rejected raw bar is never excluded from future
    # normalisation attempts (only successful normalisation is tracked),
    # so re-running the suite against a persistent Postgres re-creates a
    # rejection each time — the reason_code is what matters.
    assert len(rejections) >= 1
    assert rejections[-1].reason_code == "MALFORMED_PRICE"


def test_normalisation_rejects_invalid_ohlc() -> None:
    instrument = "XAU/USD-BADOHLC-TEST"
    bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 3, 0, 0, tzinfo=UTC),
        open="1900.00",
        high="1899.00",  # high below open/close/low — invalid
        low="1898.00",
        close="1900.50",
        volume=None,
        raw_payload={
            "open": "1900.00",
            "high": "1899.00",
            "low": "1898.00",
            "close": "1900.50",
        },
    )
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": datetime(2024, 6, 3, 0, 0, tzinfo=UTC),
        "end": datetime(2024, 6, 3, 0, 1, tzinfo=UTC),
    }
    ingest_historical_bars(FakeAdapter([bar]), **window)
    result = normalise_raw_bars(**window)
    assert result.rejected == 1
    with session_scope() as session:
        rejections = (
            session.execute(
                select(ImportRejection)
                .where(
                    ImportRejection.instrument == instrument,
                    ImportRejection.layer == "L1",
                )
                .order_by(ImportRejection.id)
            )
            .scalars()
            .all()
        )
    assert rejections[-1].reason_code == "INVALID_OHLC"


def test_normalisation_rejects_subsecond_precision_timestamp() -> None:
    instrument = "XAU/USD-MICROSEC-TEST"
    bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(
            2024, 6, 4, 0, 0, 0, 500000, tzinfo=UTC
        ),  # nonzero microsecond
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
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": datetime(2024, 6, 4, 0, 0, tzinfo=UTC),
        "end": datetime(2024, 6, 4, 0, 1, tzinfo=UTC),
    }
    ingest_historical_bars(FakeAdapter([bar]), **window)
    result = normalise_raw_bars(**window)
    assert result.rejected == 1
    with session_scope() as session:
        rejections = (
            session.execute(
                select(ImportRejection)
                .where(
                    ImportRejection.instrument == instrument,
                    ImportRejection.layer == "L1",
                )
                .order_by(ImportRejection.id)
            )
            .scalars()
            .all()
        )
    assert rejections[-1].reason_code == "INVALID_TIMESTAMP_PRECISION"


def test_normalisation_rejects_malformed_volume() -> None:
    instrument = "XAU/USD-BADVOL-TEST"
    bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 5, 0, 0, tzinfo=UTC),
        open="1900.00",
        high="1901.00",
        low="1899.00",
        close="1900.50",
        volume="not-a-number",
        raw_payload={
            "open": "1900.00",
            "high": "1901.00",
            "low": "1899.00",
            "close": "1900.50",
            "volume": "not-a-number",
        },
    )
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": datetime(2024, 6, 5, 0, 0, tzinfo=UTC),
        "end": datetime(2024, 6, 5, 0, 1, tzinfo=UTC),
    }
    ingest_historical_bars(FakeAdapter([bar]), **window)
    result = normalise_raw_bars(**window)
    assert result.rejected == 1
    with session_scope() as session:
        rejections = (
            session.execute(
                select(ImportRejection)
                .where(
                    ImportRejection.instrument == instrument,
                    ImportRejection.layer == "L1",
                )
                .order_by(ImportRejection.id)
            )
            .scalars()
            .all()
        )
    assert rejections[-1].reason_code == "MALFORMED_VOLUME"
