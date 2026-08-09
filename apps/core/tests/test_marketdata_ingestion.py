"""T-INT for L0 historical ingestion (docs/04 §1, §3; AC-04-1 double-
ingestion idempotency). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import select

from aurum_core.marketdata import (
    UnsupportedTimeframeError,
    get_batch_status,
    ingest_historical_bars,
)
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import ImportRejection, RawBar
from support.marketdata_fake_adapter import FakeAdapter
from support.marketdata_window import IngestWindow

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def _fixture_adapter() -> FixtureFileAdapter:
    return FixtureFileAdapter(_FIXTURE_DIR)


def test_ingestion_is_idempotent_on_repeated_calls() -> None:
    kwargs: IngestWindow = {
        "instrument": "XAU/USD",
        "resolution": "1m",
        "start": datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
        "end": datetime(2024, 1, 2, 0, 10, tzinfo=UTC),
    }
    first = ingest_historical_bars(_fixture_adapter(), **kwargs)
    second = ingest_historical_bars(_fixture_adapter(), **kwargs)

    assert first.records_fetched == 10
    assert first.records_inserted + first.records_duplicate == 10
    assert first.records_rejected == 0

    assert second.records_fetched == 10
    assert second.records_inserted == 0
    assert second.records_duplicate == 10
    assert second.records_rejected == 0


def test_batch_status_reports_completed_with_counts() -> None:
    summary = ingest_historical_bars(
        _fixture_adapter(),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, 0, 10, tzinfo=UTC),
        end=datetime(2024, 1, 2, 0, 15, tzinfo=UTC),
    )
    status = get_batch_status(summary.batch_id)
    assert status["event_type"] == "completed"
    assert status["records_fetched"] == 5


def test_unsupported_timeframe_raises_before_any_fetch() -> None:
    with pytest.raises(UnsupportedTimeframeError):
        ingest_historical_bars(
            _fixture_adapter(),
            instrument="XAU/USD",
            resolution="D",
            start=datetime(2024, 1, 2, tzinfo=UTC),
            end=datetime(2024, 1, 3, tzinfo=UTC),
        )


def test_malformed_missing_field_is_rejected_not_stored() -> None:
    bad_bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument="XAU/USD-MALFORMED-TEST",
        resolution="1m",
        open_time=datetime(2024, 6, 1, 0, 0, tzinfo=UTC),
        open="",  # missing/empty required field
        high="1901.00",
        low="1899.00",
        close="1900.50",
        volume=None,
        raw_payload={
            "open": "",
            "high": "1901.00",
            "low": "1899.00",
            "close": "1900.50",
        },
    )
    adapter = FakeAdapter([bad_bar])
    summary = ingest_historical_bars(
        adapter,
        instrument="XAU/USD-MALFORMED-TEST",
        resolution="1m",
        start=datetime(2024, 6, 1, 0, 0, tzinfo=UTC),
        end=datetime(2024, 6, 1, 0, 1, tzinfo=UTC),
    )
    assert summary.records_fetched == 1
    assert summary.records_inserted == 0
    assert summary.records_rejected == 1

    with session_scope() as session:
        stored = (
            session.execute(
                select(RawBar).where(RawBar.instrument == "XAU/USD-MALFORMED-TEST")
            )
            .scalars()
            .all()
        )
        rejections = (
            session.execute(
                select(ImportRejection)
                .where(ImportRejection.instrument == "XAU/USD-MALFORMED-TEST")
                .order_by(ImportRejection.id)
            )
            .scalars()
            .all()
        )
    assert stored == []
    # >= 1, not == 1: re-running the suite against a persistent Postgres
    # re-creates a rejection each time (no natural-key dedup for
    # rejections, unlike raw_bars) — the reason_code is what matters.
    assert len(rejections) >= 1
    assert rejections[-1].reason_code == "MALFORMED_MISSING_FIELD"
    assert rejections[-1].layer == "L0"


def test_malformed_naive_timestamp_is_rejected() -> None:
    instrument = "XAU/USD-NAIVE-TS-TEST"
    bad_bar = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=datetime(2024, 6, 1, 0, 0),  # naive, no tzinfo
        open="1900.00",
        high="1901.00",
        low="1899.00",
        close="1900.50",
        volume=None,
        raw_payload={"open": "1900.00"},
    )
    summary = ingest_historical_bars(
        FakeAdapter([bad_bar]),
        instrument=instrument,
        resolution="1m",
        start=datetime(2024, 1, 1, tzinfo=UTC),
        end=datetime(2025, 1, 1, tzinfo=UTC),
    )
    assert summary.records_fetched == 1
    assert summary.records_inserted == 0
    assert summary.records_rejected == 1

    with session_scope() as session:
        rejections = (
            session.execute(
                select(ImportRejection)
                .where(ImportRejection.instrument == instrument)
                .order_by(ImportRejection.id)
            )
            .scalars()
            .all()
        )
    assert len(rejections) >= 1
    assert rejections[-1].reason_code == "MALFORMED_TIMESTAMP"


def test_natural_key_conflict_is_rejected_and_original_row_kept() -> None:
    instrument = "XAU/USD-CONFLICT-TEST"
    open_time = datetime(2024, 6, 1, 0, 0, tzinfo=UTC)
    original = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=open_time,
        open="1900.00",
        high="1901.00",
        low="1899.00",
        close="1900.50",
        volume="100",
        raw_payload={
            "open": "1900.00",
            "high": "1901.00",
            "low": "1899.00",
            "close": "1900.50",
            "volume": "100",
        },
    )
    conflicting = HistoricalBar(
        vendor="fake-test-vendor",
        instrument=instrument,
        resolution="1m",
        open_time=open_time,
        open="1950.00",  # different content, same natural key
        high="1951.00",
        low="1949.00",
        close="1950.50",
        volume="999",
        raw_payload={
            "open": "1950.00",
            "high": "1951.00",
            "low": "1949.00",
            "close": "1950.50",
            "volume": "999",
        },
    )
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": open_time,
        "end": open_time.replace(minute=1),
    }
    first = ingest_historical_bars(FakeAdapter([original]), **window)
    second = ingest_historical_bars(FakeAdapter([conflicting]), **window)

    # >= / duplicate-tolerant: re-running the suite against a persistent
    # Postgres may find "original"'s natural key already present from a
    # prior run (idempotent duplicate, not a fresh insert) — either
    # outcome proves the same thing here (the original content is what's
    # stored, never the conflicting content).
    assert first.records_inserted + first.records_duplicate == 1
    assert second.records_inserted == 0
    assert second.records_rejected == 1

    with session_scope() as session:
        stored = (
            session.execute(select(RawBar).where(RawBar.instrument == instrument))
            .scalars()
            .all()
        )
        rejections = (
            session.execute(
                select(ImportRejection)
                .where(ImportRejection.instrument == instrument)
                .order_by(ImportRejection.id)
            )
            .scalars()
            .all()
        )
    assert len(stored) == 1
    assert (
        stored[0].raw_payload["open"] == "1900.00"
    )  # original kept, never overwritten
    assert len(rejections) >= 1
    assert rejections[-1].reason_code == "NATURAL_KEY_CONFLICT"


def test_raw_bar_records_lineage_fields() -> None:
    summary = ingest_historical_bars(
        _fixture_adapter(),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, 0, 20, tzinfo=UTC),
        end=datetime(2024, 1, 2, 0, 21, tzinfo=UTC),
    )
    with session_scope() as session:
        row = session.execute(
            select(RawBar).where(
                RawBar.instrument == "XAU/USD",
                # Resolution is part of the natural key: without it this
                # matches every resolution ingested at this instant, and
                # `scalar_one()` raises once XAU/USD carries more than
                # one (real 1h/5m history now does).
                RawBar.resolution == "1m",
                RawBar.vendor_open_time == datetime(2024, 1, 2, 0, 20, tzinfo=UTC),
            )
        ).scalar_one()
    # batch_id reflects whichever batch *first* inserted this natural
    # key — only equal to this call's own batch_id if this call actually
    # inserted it fresh (records_inserted, not records_duplicate) rather
    # than finding it already present from an earlier suite run.
    if summary.records_inserted == 1:
        assert row.batch_id == summary.batch_id
    assert row.vendor == "fixture"
    assert row.payload_hash
    assert row.is_synthetic is True
    assert row.received_at is not None
