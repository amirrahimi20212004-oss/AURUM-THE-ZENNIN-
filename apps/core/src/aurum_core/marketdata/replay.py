"""Deterministic historical replay (docs/03 §5.1, §5.2; task scope item
7). Replays already-built L2 candles as `CandleClosed` events — the same
contract type live ingestion would eventually produce (docs/02 P-03: "the
same event types drive live and replay paths") — driven by
`SimulatedClock`, never the system clock.

`CandleClosed` is a source/context event (ADR-0006): it represents "a
candle closed," a market fact, not a judgement about whether that data is
trustworthy. This replayer therefore emits every built candle in range
regardless of integrity state — quality gating is a downstream concern
(`marketdata.market_view`/a future pipeline health gate), exactly
mirroring how live ingestion would emit `CandleClosed` before the
integrity service has necessarily classified it.

Determinism (docs/02 P-01, P-07): candle rows are immutable once built
(append-only); replaying the same stored range twice constructs the same
`CandleClosed` instances in the same order, so `serialize_event` output
and the aggregate `stream_fingerprint` below are byte-identical across
runs — proven by `test_marketdata_replay.py`.
"""

import hashlib
from dataclasses import dataclass
from datetime import datetime

from aurum_contracts import CandleClosed, CandleId, Price, serialize_event
from sqlalchemy import and_, func, select

from aurum_core.common.clock import SimulatedClock
from aurum_core.common.eventbus import EventBus
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import Candle


@dataclass(frozen=True, slots=True)
class ReplaySummary:
    events_emitted: int
    candle_ids: tuple[str, ...]
    stream_fingerprint: str


class HistoricalReplayer:
    """Advances `clock` to each candle's `close_time` and publishes
    `CandleClosed` on `bus`, in strict ascending `close_time` order —
    "replay ordering must be stable and reproducible" (task scope item
    7)."""

    def __init__(self, *, clock: SimulatedClock, bus: EventBus) -> None:
        self._clock = clock
        self._bus = bus

    def replay(
        self, *, instrument: str, timeframe: str, start: datetime, end: datetime
    ) -> ReplaySummary:
        with session_scope() as session:
            latest_versions = (
                select(
                    Candle.close_time.label("close_time"),
                    func.max(Candle.candle_build_version).label("max_version"),
                )
                .where(
                    Candle.instrument == instrument,
                    Candle.timeframe == timeframe,
                    Candle.close_time > start,
                    Candle.close_time <= end,
                )
                .group_by(Candle.close_time)
                .subquery()
            )
            rows = (
                session.execute(
                    select(Candle)
                    .join(
                        latest_versions,
                        and_(
                            Candle.close_time == latest_versions.c.close_time,
                            Candle.candle_build_version
                            == latest_versions.c.max_version,
                        ),
                    )
                    .where(
                        Candle.instrument == instrument, Candle.timeframe == timeframe
                    )
                    .order_by(Candle.close_time.asc())
                )
                .scalars()
                .all()
            )

        candle_ids: list[str] = []
        serialized: list[str] = []
        for row in rows:
            event = CandleClosed(
                candle_id=CandleId(row.candle_id),
                timeframe=row.timeframe,  # type: ignore[arg-type]
                open=Price(mantissa=row.open_mantissa, scale=row.open_scale),
                high=Price(mantissa=row.high_mantissa, scale=row.high_scale),
                low=Price(mantissa=row.low_mantissa, scale=row.low_scale),
                close=Price(mantissa=row.close_mantissa, scale=row.close_scale),
                close_time=row.close_time,
            )
            self._clock.advance_to(row.close_time)
            self._bus.publish(event)
            candle_ids.append(row.candle_id)
            serialized.append(serialize_event(event))

        stream_fingerprint = hashlib.sha256(
            "\n".join(serialized).encode("utf-8")
        ).hexdigest()
        return ReplaySummary(
            events_emitted=len(candle_ids),
            candle_ids=tuple(candle_ids),
            stream_fingerprint=stream_fingerprint,
        )
