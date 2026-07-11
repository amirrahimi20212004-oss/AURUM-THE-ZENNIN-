"""T-LINEAGE (docs/04 §7, AC-04-2): walk a candle back to its L0 vendor
records using recorded keys alone. Requires a real Postgres with
migrations applied."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import select

from aurum_core.marketdata import (
    build_candles,
    ingest_historical_bars,
    normalise_raw_bars,
)
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.identity import compute_candle_id
from aurum_core.marketdata.lineage import walk_candle_lineage
from aurum_core.marketdata.models import RawBar
from support.marketdata_window import IngestWindow

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def test_walk_candle_lineage_reaches_exact_l0_records() -> None:
    instrument = "XAU/USD"
    start = datetime(2024, 1, 2, 1, 50, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 55, tzinfo=UTC)
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    ingest_historical_bars(FixtureFileAdapter(_FIXTURE_DIR), **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=end,
    )
    candle_id = compute_candle_id(
        instrument=instrument, timeframe="5m", close_time=end, candle_build_version="v1"
    )

    walk = walk_candle_lineage(candle_id)

    assert walk.candle_id == candle_id
    assert len(walk.normalised_bar_ids) == 5
    assert len(walk.raw_bar_ids) == 5
    assert len(walk.raw_payload_hashes) == 5
    assert walk.vendors == ("fixture",)

    with session_scope() as session:
        raw_rows = (
            session.execute(select(RawBar).where(RawBar.id.in_(walk.raw_bar_ids)))
            .scalars()
            .all()
        )
    actual_hashes = sorted(row.payload_hash for row in raw_rows)
    assert sorted(walk.raw_payload_hashes) == actual_hashes


def test_walk_candle_lineage_raises_for_unknown_candle_id() -> None:
    with pytest.raises(LookupError):
        walk_candle_lineage("no-such-candle-id-ever")
