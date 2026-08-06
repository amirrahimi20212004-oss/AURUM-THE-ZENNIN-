"""T-INT for `build_daily_candles` (Milestone 65): docs/07 §9's decided,
DST-aware daily-candle boundary (17:00 `America/New_York`, converted to
UTC per the active US DST rule), applied for the first time. Requires a
real Postgres with migrations applied (same as `test_marketdata_candles.py`,
whose fixed-modulus timeframes this module never touches).

DST transition dates used below are independently verified (not merely
asserted from the production code under test): US DST began 2026-03-08
(spring forward, 02:00 local -> 03:00 local) and ended 2026-11-01 (fall
back, 02:00 local -> 01:00 local).
"""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from aurum_core.marketdata import (
    DAILY_TIMEFRAME,
    build_daily_candles,
    ingest_historical_bars,
    normalise_raw_bars,
)
from aurum_core.marketdata.adapters.base import AdapterCapabilities, HistoricalBar
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import Candle
from support.marketdata_window import IngestWindow

_NY_TZ = ZoneInfo("America/New_York")


def _ny_close_utc(year: int, month: int, day: int) -> datetime:
    """Independently computed (not imported from production code): the
    UTC instant for 17:00 `America/New_York` local time on the given
    date."""
    local = datetime(year, month, day, 17, 0, 0, tzinfo=_NY_TZ)
    return local.astimezone(UTC)


def _generate_1h_bars(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    """One synthetic, valid 1h bar per hour in `[start, end)` — mirrors
    `support.marketdata_fake_adapter.generate_1m_bars` but at 1h cadence
    (that helper hardcodes `resolution="1m"` on every bar, so it can't be
    reused directly for a 1h-sourced daily aggregation test)."""
    bars = []
    current = start
    while current < end:
        bars.append(
            HistoricalBar(
                vendor="fake-test-vendor",
                instrument=instrument,
                resolution="1h",
                open_time=current,
                open="1900.00",
                high="1900.01",
                low="1899.99",
                close="1900.00",
                volume="100",
                raw_payload={
                    "open": "1900.00",
                    "high": "1900.01",
                    "low": "1899.99",
                    "close": "1900.00",
                    "volume": "100",
                },
            )
        )
        current += timedelta(hours=1)
    return bars


class _FakeHourlyAdapter:
    def __init__(self, bars: list[HistoricalBar]) -> None:
        self._bars = bars

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id="fake-test-vendor",
            adapter_version="0.0.0-test",
            supports_ticks=False,
            supports_historical_bars=True,
            supported_resolutions=("1h",),
            symbol_format_example="XAU/USD",
            is_synthetic=True,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        for bar in self._bars:
            if start <= bar.open_time < end:
                yield bar


def _ingest_and_normalise_1h(instrument: str, start: datetime, end: datetime) -> None:
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1h",
        "start": start,
        "end": end,
    }
    ingest_historical_bars(
        _FakeHourlyAdapter(_generate_1h_bars(instrument, start, end)), **window
    )
    normalise_raw_bars(**window)


def test_daily_candle_normal_day_aggregates_24_hourly_bars() -> None:
    instrument = f"XAU/USD-DAILY-NORMAL-{uuid4().hex[:8]}"
    window_open = _ny_close_utc(2026, 6, 14)
    window_close = _ny_close_utc(2026, 6, 15)
    assert window_close - window_open == timedelta(hours=24)

    _ingest_and_normalise_1h(instrument, window_open, window_close)
    summary = build_daily_candles(
        instrument=instrument,
        source_resolution="1h",
        start=window_open,
        end=window_close,
    )
    assert summary.candles_built == 1
    assert summary.windows_incomplete == 0

    with session_scope() as session:
        candle = session.execute(
            select(Candle).where(
                Candle.instrument == instrument,
                Candle.timeframe == DAILY_TIMEFRAME,
                Candle.close_time == window_close,
            )
        ).scalar_one()
    assert candle.open_time == window_open
    assert len(candle.source_l1_ids) == 24


def test_daily_candle_spring_forward_uses_23_hour_window() -> None:
    """2026-03-08: US DST begins. The daily window closing on this date
    (opening the previous day) spans only 23 hours — proving
    `build_daily_candles` computes the expected bar count per-window
    rather than assuming a fixed 24."""
    instrument = f"XAU/USD-DAILY-SPRINGFWD-{uuid4().hex[:8]}"
    window_open = _ny_close_utc(2026, 3, 7)
    window_close = _ny_close_utc(2026, 3, 8)
    assert window_close - window_open == timedelta(hours=23)

    _ingest_and_normalise_1h(instrument, window_open, window_close)
    summary = build_daily_candles(
        instrument=instrument,
        source_resolution="1h",
        start=window_open,
        end=window_close,
    )
    assert summary.candles_built == 1
    assert summary.windows_incomplete == 0
    with session_scope() as session:
        candle = session.execute(
            select(Candle).where(
                Candle.instrument == instrument,
                Candle.timeframe == DAILY_TIMEFRAME,
                Candle.close_time == window_close,
            )
        ).scalar_one()
    assert len(candle.source_l1_ids) == 23


def test_daily_candle_fall_back_uses_25_hour_window() -> None:
    """2026-11-01: US DST ends. The daily window closing on this date
    spans 25 hours."""
    instrument = f"XAU/USD-DAILY-FALLBACK-{uuid4().hex[:8]}"
    window_open = _ny_close_utc(2026, 10, 31)
    window_close = _ny_close_utc(2026, 11, 1)
    assert window_close - window_open == timedelta(hours=25)

    _ingest_and_normalise_1h(instrument, window_open, window_close)
    summary = build_daily_candles(
        instrument=instrument,
        source_resolution="1h",
        start=window_open,
        end=window_close,
    )
    assert summary.candles_built == 1
    assert summary.windows_incomplete == 0
    with session_scope() as session:
        candle = session.execute(
            select(Candle).where(
                Candle.instrument == instrument,
                Candle.timeframe == DAILY_TIMEFRAME,
                Candle.close_time == window_close,
            )
        ).scalar_one()
    assert len(candle.source_l1_ids) == 25


def test_daily_candle_is_idempotent() -> None:
    instrument = f"XAU/USD-DAILY-IDEMPOTENT-{uuid4().hex[:8]}"
    window_open = _ny_close_utc(2026, 6, 20)
    window_close = _ny_close_utc(2026, 6, 21)
    _ingest_and_normalise_1h(instrument, window_open, window_close)
    first = build_daily_candles(
        instrument=instrument,
        source_resolution="1h",
        start=window_open,
        end=window_close,
    )
    second = build_daily_candles(
        instrument=instrument,
        source_resolution="1h",
        start=window_open,
        end=window_close,
    )
    assert first.candles_built == 1
    assert second.candles_built == 0


def test_daily_candle_incomplete_window_produces_no_candle() -> None:
    instrument = f"XAU/USD-DAILY-INCOMPLETE-{uuid4().hex[:8]}"
    window_open = _ny_close_utc(2026, 6, 22)
    window_close = _ny_close_utc(2026, 6, 23)
    partial_end = window_open + timedelta(hours=10)  # only 10 of 24 hours
    _ingest_and_normalise_1h(instrument, window_open, partial_end)
    summary = build_daily_candles(
        instrument=instrument,
        source_resolution="1h",
        start=window_open,
        end=window_close,
    )
    assert summary.candles_built == 0
    assert summary.windows_incomplete == 1
    with session_scope() as session:
        row = session.execute(
            select(Candle).where(
                Candle.instrument == instrument,
                Candle.timeframe == DAILY_TIMEFRAME,
                Candle.close_time == window_close,
            )
        ).scalar_one_or_none()
    assert row is None


def test_daily_candle_rejects_unsupported_source_resolution() -> None:
    with pytest.raises(ValueError, match="source_resolution"):
        build_daily_candles(
            instrument="XAU/USD",
            source_resolution="D",
            start=datetime(2026, 1, 1, tzinfo=UTC),
            end=datetime(2026, 1, 2, tzinfo=UTC),
        )
