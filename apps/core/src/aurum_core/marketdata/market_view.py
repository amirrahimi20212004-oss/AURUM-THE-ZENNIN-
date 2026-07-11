"""MarketView (docs/03 §6) — the minimum read-only market-data access
surface required this milestone.

Behavioural contract implemented here (docs/03 §6 bullets):
- Constructed with an immutable `evaluation_time` (never mutated after).
- Serves only candles with `close_time <= evaluation_time` — enforced by
  the SQL predicate itself (`Candle.close_time <= evaluation_time`), not
  by application-level filtering of an unbounded fetch: there is no code
  path in this class that can return a row failing that predicate, which
  is what "physically prevent" means here.
- Serves only `verified` data (docs/04 §4) — resolved via
  `marketdata.integrity`'s latest-state-per-region lookup, the same
  mechanism the integrity service itself writes.
- No vendor identifiers, no mode flag, no wall clock, no mutation: every
  return value is an immutable `ServedCandle`; there is no method that
  exposes a `Session`/`Engine`/vendor field, and nothing here ever calls
  `datetime.now()`.
- Every construction/query records the exact source candle IDs served —
  `source_candle_ids()` — for the reproducibility fingerprint (docs/04
  §9).

**Not implemented, by explicit task instruction ("Do not add feature or
strategy methods"):** no indicator/feature access, no session-level
accessors, no `PartialCandleView` (live-forming candles don't exist yet
in this milestone — historical/replay only; that type is deferred to
whenever live ingestion exists, matching the same "no placeholder" M1
convention).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_contracts import CandleId, Price
from sqlalchemy import and_, func, select

from aurum_core.common.time import require_utc
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import Candle, DataQualityState


@dataclass(frozen=True, slots=True)
class ServedCandle:
    candle_id: str
    instrument: str
    timeframe: str
    open: Price
    high: Price
    low: Price
    close: Price
    open_time: datetime
    close_time: datetime


def _is_verified(*, instrument: str, timeframe: str, close_time: datetime) -> bool:
    with session_scope() as session:
        row = session.execute(
            select(DataQualityState)
            .where(
                DataQualityState.instrument == instrument,
                DataQualityState.layer == "L2",
                DataQualityState.timeframe_or_resolution == timeframe,
                DataQualityState.region_start < close_time,
                DataQualityState.region_end >= close_time,
            )
            .order_by(DataQualityState.occurred_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        return row is not None and row.new_state == "verified"


class MarketView:
    """One evaluation instant's worth of read-only market data access.
    Framework-constructed only — nothing in this class lets a caller
    change `evaluation_time` after construction (P-02: the time bound is
    fixed at creation, not a mutable filter callers could widen later).
    """

    def __init__(self, *, evaluation_time: datetime) -> None:
        require_utc(evaluation_time, field_name="evaluation_time")
        self._evaluation_time = evaluation_time
        self._served_candle_ids: list[str] = []

    @property
    def evaluation_time(self) -> datetime:
        return self._evaluation_time

    def candles(
        self, *, instrument: str, timeframe: str, start: datetime
    ) -> tuple[ServedCandle, ...]:
        """Verified candles with `start < close_time <= evaluation_time`,
        ascending — the current (latest-build-version) row per
        `close_time` slot, never a stale pre-rebuild row and never a row
        past `evaluation_time` (docs/03 §6). `start` is exclusive,
        consistent with every other close_time-keyed range query in
        `marketdata` (`integrity.py`'s checks, `replay.py`): a candle
        closing exactly at `start` belongs to the *preceding* window, not
        this one."""
        require_utc(start, field_name="start")
        if start >= self._evaluation_time:
            return ()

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
                    Candle.close_time <= self._evaluation_time,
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

        served: list[ServedCandle] = []
        for row in rows:
            # Physical enforcement, restated: this assertion can never
            # fire given the WHERE clause above — it documents the
            # invariant rather than substituting for it.
            assert row.close_time <= self._evaluation_time
            if not _is_verified(
                instrument=instrument, timeframe=timeframe, close_time=row.close_time
            ):
                continue
            served.append(
                ServedCandle(
                    candle_id=row.candle_id,
                    instrument=row.instrument,
                    timeframe=row.timeframe,
                    open=Price(mantissa=row.open_mantissa, scale=row.open_scale),
                    high=Price(mantissa=row.high_mantissa, scale=row.high_scale),
                    low=Price(mantissa=row.low_mantissa, scale=row.low_scale),
                    close=Price(mantissa=row.close_mantissa, scale=row.close_scale),
                    open_time=row.open_time,
                    close_time=row.close_time,
                )
            )
            self._served_candle_ids.append(row.candle_id)
        return tuple(served)

    def source_candle_ids(self) -> tuple[CandleId, ...]:
        """Every candle ID served by this instance so far, in serving
        order — becomes part of the reproducibility fingerprint's
        `source_candle_ids` (docs/04 §9)."""
        return tuple(CandleId(candle_id) for candle_id in self._served_candle_ids)


def build_market_view(*, evaluation_time: datetime) -> MarketView:
    """The one documented construction path (docs/03 §6: "Constructed by
    `pipeline` (or the backtester through the same factory)"). A plain
    constructor call today — kept as a named factory function so
    `pipeline`/`research` have one stable import regardless of how
    construction grows later (e.g. dataset-manifest scoping)."""
    return MarketView(evaluation_time=evaluation_time)
