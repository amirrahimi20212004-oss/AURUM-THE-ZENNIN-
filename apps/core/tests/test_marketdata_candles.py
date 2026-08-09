"""T-INT for the L2 candle builder (docs/04 §1; task scope item 4):
deterministic identity, closed-window-only aggregation, idempotent
rebuilds. Requires a real Postgres with migrations applied.

Tests that assert *counts* ("exactly 1 candle got built just now",
"exactly 0 windows are incomplete") use a unique-per-invocation
instrument (`uuid4`-suffixed, via `FakeAdapter`) rather than the shared
"XAU/USD" fixture instrument: candle building is idempotent and
append-only, so a persistent Postgres re-running this suite would
otherwise find prior runs' candles already present and report 0 newly
built where a fresh count is expected. Tests that only assert *content*
(candle_id construction, OHLC/volume aggregation correctness) are safe
on the shared fixture instrument regardless of prior runs, since they
don't care whether the candle was just built or already existed.
"""

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from aurum_contracts import Price
from sqlalchemy import select

from aurum_core.marketdata import (
    build_candles,
    ingest_historical_bars,
    normalise_raw_bars,
)
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.identity import compute_candle_id
from aurum_core.marketdata.models import Candle
from support.marketdata_fake_adapter import FakeAdapter, generate_1m_bars
from support.marketdata_window import BuildCandlesWindow, IngestWindow

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def _ingest_and_normalise(start: datetime, end: datetime) -> None:
    window: IngestWindow = {
        "instrument": "XAU/USD",
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    ingest_historical_bars(FixtureFileAdapter(_FIXTURE_DIR), **window)
    normalise_raw_bars(**window)


def _ingest_and_normalise_isolated(
    instrument: str, start: datetime, end: datetime
) -> None:
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    ingest_historical_bars(
        FakeAdapter(generate_1m_bars(instrument, start, end)), **window
    )
    normalise_raw_bars(**window)


def test_build_candles_produces_deterministic_candle_id() -> None:
    start = datetime(2024, 1, 2, 1, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 5, tzinfo=UTC)
    _ingest_and_normalise(start, end)
    build_candles(
        instrument="XAU/USD",
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=end,
    )
    with session_scope() as session:
        row = session.execute(
            select(Candle).where(
                Candle.instrument == "XAU/USD", Candle.close_time == end
            )
        ).scalar_one()
    expected_id = compute_candle_id(
        instrument="XAU/USD", timeframe="5m", close_time=end, candle_build_version="v1"
    )
    assert row.candle_id == expected_id


def test_5m_candle_aggregates_1m_bars_correctly() -> None:
    start = datetime(2024, 1, 2, 2, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 2, 5, tzinfo=UTC)
    _ingest_and_normalise(start, end)
    build_candles(
        instrument="XAU/USD",
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=end,
    )
    with session_scope() as session:
        candle = session.execute(
            select(Candle).where(
                Candle.instrument == "XAU/USD",
                Candle.timeframe == "5m",
                Candle.close_time == end,
            )
        ).scalar_one()
        from aurum_core.marketdata.models import NormalisedBar

        # Resolution/timeframe are part of the natural key. Without them
        # these match every resolution XAU/USD carries at these instants
        # — this assertion counted 7 rows (5 fixture 1m + one 5m + one
        # 1h) once real history was ingested, rather than the 5 source
        # bars the aggregation under test actually consumes.
        source_bars = (
            session.execute(
                select(NormalisedBar)
                .where(
                    NormalisedBar.instrument == "XAU/USD",
                    NormalisedBar.resolution == "1m",
                    NormalisedBar.open_time >= start,
                    NormalisedBar.open_time < end,
                )
                .order_by(NormalisedBar.open_time)
            )
            .scalars()
            .all()
        )

    assert len(source_bars) == 5
    expected_open = Price(
        mantissa=source_bars[0].open_mantissa, scale=source_bars[0].open_scale
    )
    expected_close = Price(
        mantissa=source_bars[-1].close_mantissa, scale=source_bars[-1].close_scale
    )
    actual_open = Price(mantissa=candle.open_mantissa, scale=candle.open_scale)
    actual_close = Price(mantissa=candle.close_mantissa, scale=candle.close_scale)
    assert actual_open == expected_open
    assert actual_close == expected_close

    highs = [Price(mantissa=b.high_mantissa, scale=b.high_scale) for b in source_bars]
    lows = [Price(mantissa=b.low_mantissa, scale=b.low_scale) for b in source_bars]
    common_scale = max(p.scale for p in highs + lows)
    expected_high_mantissa = max(p.rescaled_mantissa(common_scale) for p in highs)
    expected_low_mantissa = min(p.rescaled_mantissa(common_scale) for p in lows)
    actual_high = Price(mantissa=candle.high_mantissa, scale=candle.high_scale)
    actual_low = Price(mantissa=candle.low_mantissa, scale=candle.low_scale)
    assert actual_high.rescaled_mantissa(common_scale) == expected_high_mantissa
    assert actual_low.rescaled_mantissa(common_scale) == expected_low_mantissa

    expected_volume = sum(b.volume for b in source_bars if b.volume is not None)
    assert candle.volume == expected_volume
    assert set(candle.source_l1_ids) == {b.id for b in source_bars}


def test_build_candles_is_idempotent() -> None:
    instrument = f"XAU/USD-BUILD-IDEMPOTENT-TEST-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 3, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 3, 5, tzinfo=UTC)
    _ingest_and_normalise_isolated(instrument, start, end)
    kwargs: BuildCandlesWindow = {
        "instrument": instrument,
        "source_resolution": "1m",
        "target_timeframe": "5m",
        "start": start,
        "end": end,
    }
    first = build_candles(**kwargs)
    second = build_candles(**kwargs)
    assert first.candles_built == 1
    assert second.candles_built == 0


def test_incomplete_window_produces_no_candle() -> None:
    instrument = f"XAU/USD-INCOMPLETE-WINDOW-TEST-{uuid4().hex[:8]}"
    # Ingest only 3 of the 5 minutes a 5m window needs.
    start = datetime(2024, 1, 2, 0, 30, tzinfo=UTC)
    partial_end = datetime(2024, 1, 2, 0, 33, tzinfo=UTC)
    full_end = datetime(2024, 1, 2, 0, 35, tzinfo=UTC)
    _ingest_and_normalise_isolated(instrument, start, partial_end)
    summary = build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=full_end,
    )
    assert summary.candles_built == 0
    assert summary.windows_incomplete == 1
    with session_scope() as session:
        row = session.execute(
            select(Candle).where(
                Candle.instrument == instrument, Candle.close_time == full_end
            )
        ).scalar_one_or_none()
    assert row is None


def test_direct_promotion_1m_to_1m() -> None:
    instrument = f"XAU/USD-DIRECT-PROMOTION-TEST-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 0, 40, tzinfo=UTC)
    end = datetime(2024, 1, 2, 0, 41, tzinfo=UTC)
    _ingest_and_normalise_isolated(instrument, start, end)
    summary = build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="1m",
        start=start,
        end=end,
    )
    assert summary.candles_built == 1


def test_4h_window_builds_from_full_fixture() -> None:
    instrument = f"XAU/USD-4H-WINDOW-TEST-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 2, 0, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 4, 0, tzinfo=UTC)
    _ingest_and_normalise_isolated(instrument, start, end)
    summary = build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="4h",
        start=start,
        end=end,
    )
    assert summary.candles_built == 1
    assert summary.windows_incomplete == 0
