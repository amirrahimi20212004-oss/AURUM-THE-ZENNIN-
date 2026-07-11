"""Shared helper for `intelligence`/`research` tests that need real
`verified` L2 candles to read via `marketdata.MarketView` (the same
`_prepare_verified` pattern `test_market_view.py` uses, factored out so
multiple test files can share it without duplicating the seed-state
boilerplate). Not importable from production code (docs/02 P-11 —
test-only synthetic data)."""

from datetime import UTC, datetime

from aurum_core.marketdata import (
    build_candles,
    ingest_historical_bars,
    normalise_raw_bars,
)
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.identity import compute_data_region_ref
from aurum_core.marketdata.models import DataQualityState
from support.marketdata_fake_adapter import FakeAdapter, generate_1m_bars
from support.marketdata_window import IngestWindow


def prepare_verified_candles(
    instrument: str,
    start: datetime,
    end: datetime,
    *,
    target_timeframe: str = "5m",
    bars: list[HistoricalBar] | None = None,
) -> None:
    """Ingest, normalise, and build `target_timeframe` candles for
    `instrument` in `[start, end)`, then mark that L2 region `verified`
    directly (simulating a confirmed, non-synthetic vendor — see
    `test_market_view.py`'s module docstring for why this bypasses the
    real integrity pipeline). `bars` defaults to `generate_1m_bars`'s
    flat, content-doesn't-matter fixture; pass an explicit list of 1m
    `HistoricalBar`s for tests that need genuine price movement (e.g. to
    actually trigger a stop/target in an execution-simulation test)."""
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    adapter = FakeAdapter(
        bars if bars is not None else generate_1m_bars(instrument, start, end),
        is_synthetic=False,
    )
    ingest_historical_bars(adapter, **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe=target_timeframe,
        start=start,
        end=end,
    )
    with session_scope() as session:
        session.add(
            DataQualityState(
                data_region=compute_data_region_ref(
                    instrument=instrument,
                    layer="L2",
                    timeframe_or_resolution=target_timeframe,
                    region_start=start,
                    region_end=end,
                ),
                instrument=instrument,
                layer="L2",
                timeframe_or_resolution=target_timeframe,
                region_start=start,
                region_end=end,
                previous_state="unknown",
                new_state="verified",
                reasons=["TEST_SEEDED"],
                check_name="test_seed",
                occurred_at=datetime.now(UTC),
            )
        )
