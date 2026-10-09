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
from datetime import datetime, timedelta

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


_MIN_CLOSE_TIME_STEP = timedelta(microseconds=1)
"""Smallest step that moves a keyset cursor strictly past a `close_time`
without risking skipping a distinct one — `TIMESTAMPTZ` resolves to
microseconds, so this is exactly one representable tick."""


@dataclass(frozen=True, slots=True)
class _QualityRegion:
    """One `data_quality_states` row, reduced to the fields the
    verification decision actually reads."""

    region_start: datetime
    region_end: datetime
    new_state: str


def _load_quality_regions(
    *, instrument: str, timeframe: str
) -> tuple[_QualityRegion, ...]:
    """Every L2 quality-state row for `instrument`/`timeframe`, **newest
    `occurred_at` first** — the same ordering the per-candle lookup this
    replaces applied via `ORDER BY occurred_at DESC LIMIT 1`, hoisted out
    of the row loop.

    Why batched: the old lookup issued one query *per served candle*, so
    a single warm-up read (`latest_candles(count=600)`) cost ~450 queries
    against what is, in practice, a table of a few dozen rows — measured
    at 3.2ms each, 87% of the call's total time, which put a full
    in-sample replay of `docs/14`'s strategy beyond 100 hours. Loading
    the regions once per `(instrument, timeframe)` per `MarketView` and
    resolving in memory is the identical decision, evaluated against one
    consistent snapshot instead of N independently-timed ones (strictly
    more determinism, P-01, never less).
    """
    with session_scope() as session:
        rows = (
            session.execute(
                select(DataQualityState)
                .where(
                    DataQualityState.instrument == instrument,
                    DataQualityState.layer == "L2",
                    DataQualityState.timeframe_or_resolution == timeframe,
                )
                .order_by(DataQualityState.occurred_at.desc())
            )
            .scalars()
            .all()
        )
    return tuple(
        _QualityRegion(
            region_start=row.region_start,
            region_end=row.region_end,
            new_state=row.new_state,
        )
        for row in rows
    )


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
        self._quality_regions: dict[tuple[str, str], tuple[_QualityRegion, ...]] = {}

    def _is_verified(
        self, *, instrument: str, timeframe: str, close_time: datetime
    ) -> bool:
        """`close_time`'s newest covering quality state is `verified`.

        Exactly the predicate the removed per-candle query expressed
        (`region_start < close_time <= region_end`, newest `occurred_at`
        wins, absent row means not verified); the regions are loaded once
        per `(instrument, timeframe)` and cached for this `MarketView`'s
        lifetime, which is one evaluation instant (P-02)."""
        key = (instrument, timeframe)
        regions = self._quality_regions.get(key)
        if regions is None:
            regions = _load_quality_regions(instrument=instrument, timeframe=timeframe)
            self._quality_regions[key] = regions
        for region in regions:  # newest first
            if region.region_start < close_time <= region.region_end:
                return region.new_state == "verified"
        return False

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
            if not self._is_verified(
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

    def latest_candles(
        self, *, instrument: str, timeframe: str, count: int
    ) -> tuple[ServedCandle, ...]:
        """The most recent `count` **verified** candles at or before
        `evaluation_time`, ascending — a count-bounded sibling of
        `candles()`, for callers whose requirement is a number of candles
        rather than a span of clock time.

        **Why this exists.** A warm-up requirement like `ema_close_1h`'s
        (`ema_period * burn_in_multiple` candles) is expressed in
        candles at both ends: `intelligence.engine` computes a count, and
        `intelligence.features.ema_close` gates on `len(candles)`.
        Converting that count into a clock-time span in between is only
        equivalent for an instrument trading 24/7. XAU/USD trades ~23h a
        day, five days a week, so a 600-hour span yields at most ~438
        hourly candles — measured across the whole corpus — and the
        warm-up could never complete regardless of how much history
        existed. Asking for a count directly removes the trading
        calendar from the question entirely.

        Returns fewer than `count` when the corpus cannot supply them —
        an honest short return, never padded or imputed (DOC-18 FE-P12).
        Verification is the *same* `_is_verified` newest-state-wins
        lookup `candles()` applies, called on the same rows, so the two
        methods can never disagree about what "verified" means.
        """
        if count <= 0:
            raise ValueError(f"count must be positive, got {count}")

        collected: list[Candle] = []
        # Keyset pagination on close_time, newest-first. A page is sized
        # to `count`, so the common case (every candle in range verified)
        # costs exactly one query; unverified rows cost one extra page
        # each rather than a widening guess.
        cursor = self._evaluation_time
        while len(collected) < count:
            with session_scope() as session:
                latest_versions = (
                    select(
                        Candle.close_time.label("close_time"),
                        func.max(Candle.candle_build_version).label("max_version"),
                    )
                    .where(
                        Candle.instrument == instrument,
                        Candle.timeframe == timeframe,
                        Candle.close_time <= cursor,
                    )
                    .group_by(Candle.close_time)
                    .subquery()
                )
                page = (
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
                            Candle.instrument == instrument,
                            Candle.timeframe == timeframe,
                        )
                        .order_by(Candle.close_time.desc())
                        .limit(count)
                    )
                    .scalars()
                    .all()
                )
            if not page:
                break
            for row in page:
                if not self._is_verified(
                    instrument=instrument,
                    timeframe=timeframe,
                    close_time=row.close_time,
                ):
                    continue
                collected.append(row)
                if len(collected) == count:
                    break
            if len(page) < count:
                # Corpus exhausted for this instrument/timeframe.
                break
            cursor = page[-1].close_time - _MIN_CLOSE_TIME_STEP

        served: list[ServedCandle] = []
        for row in reversed(collected):  # newest-first -> ascending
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
