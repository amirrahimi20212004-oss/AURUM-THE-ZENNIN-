"""`run_replay` — wires `marketdata.HistoricalReplayer` to an already-
constructed `UltronCoordinator` over one `EventBus`.

Lives in `pipeline`, not `research`, because it touches
`marketdata.HistoricalReplayer` directly and docs/03 §4 does not permit
`research` to import `marketdata` (only `intelligence` may, and only
`pipeline`/`intelligence` may reach it directly) — `research.backtest`
calls this function instead of constructing the replayer itself, the
same "research reaches the module through the permitted intermediary"
pattern `intelligence.snapshots` established in Milestone 3.
"""

from datetime import datetime

from aurum_contracts import CandleClosed

from aurum_core.common.clock import SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.marketdata import HistoricalReplayer, ReplaySummary
from aurum_core.pipeline.coordinator import UltronCoordinator


def run_replay(
    *,
    instrument: str,
    timeframe: str,
    start: datetime,
    end: datetime,
    clock: SimulatedClock,
    bus: EventBus,
    coordinator: UltronCoordinator,
) -> ReplaySummary:
    """Subscribes `coordinator.handle_candle_closed` to `CandleClosed`
    on `bus`, then replays `[start, end]` — any other handler already
    subscribed to `bus` (e.g. `research.execution.ExecutionSimulator`)
    receives the identical event stream, in the identical order."""

    def _dispatch(event: CandleClosed) -> None:
        coordinator.handle_candle_closed(event)

    bus.subscribe(CandleClosed, _dispatch)
    replayer = HistoricalReplayer(clock=clock, bus=bus)
    return replayer.replay(
        instrument=instrument, timeframe=timeframe, start=start, end=end
    )
