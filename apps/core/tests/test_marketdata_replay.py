"""T-REPLAY for `HistoricalReplayer` (docs/02 P-01, P-07; task scope item
7: "Replaying the same immutable dataset twice must produce byte-
identical event serialisation and identical audit fingerprints").
Requires a real Postgres with migrations applied."""

from datetime import UTC, datetime
from pathlib import Path

from aurum_contracts import CandleClosed

from aurum_core.common.clock import SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.marketdata import (
    HistoricalReplayer,
    build_candles,
    ingest_historical_bars,
    normalise_raw_bars,
)
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from support.marketdata_window import IngestWindow

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def _prepare(instrument: str, start: datetime, end: datetime) -> None:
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


def test_replay_two_runs_are_byte_identical() -> None:
    start = datetime(2024, 1, 2, 1, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 20, tzinfo=UTC)
    _prepare("XAU/USD", start, end)

    first = HistoricalReplayer(clock=SimulatedClock(), bus=EventBus()).replay(
        instrument="XAU/USD", timeframe="5m", start=start, end=end
    )
    second = HistoricalReplayer(clock=SimulatedClock(), bus=EventBus()).replay(
        instrument="XAU/USD", timeframe="5m", start=start, end=end
    )

    assert first.events_emitted == second.events_emitted == 4
    assert first.candle_ids == second.candle_ids
    assert first.stream_fingerprint == second.stream_fingerprint


def test_replay_emits_candle_closed_in_ascending_close_time_order() -> None:
    start = datetime(2024, 1, 2, 1, 20, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 40, tzinfo=UTC)
    _prepare("XAU/USD", start, end)

    bus = EventBus()
    received: list[CandleClosed] = []
    bus.subscribe(CandleClosed, received.append)
    clock = SimulatedClock()

    HistoricalReplayer(clock=clock, bus=bus).replay(
        instrument="XAU/USD", timeframe="5m", start=start, end=end
    )

    assert len(received) == 4
    close_times = [event.close_time for event in received]
    assert close_times == sorted(close_times)
    assert clock.now() == close_times[-1]


def test_replay_advances_simulated_clock_to_each_candle_close_time() -> None:
    start = datetime(2024, 1, 2, 1, 40, tzinfo=UTC)
    end = datetime(2024, 1, 2, 1, 45, tzinfo=UTC)
    _prepare("XAU/USD", start, end)

    seen_clock_reads: list[datetime] = []

    def _handler(event: CandleClosed) -> None:
        seen_clock_reads.append(clock.now())

    clock = SimulatedClock()
    bus = EventBus()
    bus.subscribe(CandleClosed, _handler)

    HistoricalReplayer(clock=clock, bus=bus).replay(
        instrument="XAU/USD", timeframe="5m", start=start, end=end
    )

    assert seen_clock_reads == [end]  # exactly one 5m window in this range


def test_replay_over_empty_range_emits_nothing() -> None:
    result = HistoricalReplayer(clock=SimulatedClock(), bus=EventBus()).replay(
        instrument="XAU/USD-NEVER-BUILT",
        timeframe="5m",
        start=datetime(2020, 1, 1, tzinfo=UTC),
        end=datetime(2020, 1, 2, tzinfo=UTC),
    )
    assert result.events_emitted == 0
    assert result.candle_ids == ()
