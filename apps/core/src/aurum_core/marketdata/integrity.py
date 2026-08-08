"""Data integrity checks (docs/04 §4, §11; task scope item 5).

Each check is a pure, deterministic function over already-persisted rows
— same data in, same finding out, every time (docs/02 P-01). The
orchestrator (`run_integrity_checks`) composes the L2-layer checks that
determine whether a candle region may become `verified` (the state
`marketdata.market_view.MarketView` actually gates on); the remaining
checks (out-of-order arrivals at L0, vendor precision drift at L1,
staleness, UTC/timeframe validators) are independently callable and
independently tested, for a caller/future orchestrator to combine as
needed.

**"Gaps caused by expected market closure versus unexplained gaps"
(docs/07 §12) — partially implemented (Milestone 68).** Originally a
documented blocker here (`docs/07-sessions-and-time.md` did not exist
yet at Milestone 2; B-08 was unresolved). docs/07 now exists and §12
defines the classification rule in priority order: (1) `EXPECTED_
CLOSURE` for a gap entirely inside the weekly closure window (§2/§3,
`[Friday 22:00 UTC, Sunday 22:00 UTC]`) — implemented below
(`check_missing_intervals`'s `_is_within_weekly_closure`), since §3
itself names this module as the rule's intended owner; (2)
`EXPECTED_CLOSURE` (holiday) — still not implemented, §10 remains
unresolved (no confirmed holiday calendar source exists; inventing one
would still be exactly the "guessing a session boundary" this module
always prohibited); (3) `UNEXPLAINED_GAP` otherwise — the original,
still-correct fail-closed default for everything (1)/(2) don't cover,
including any other intraday closure (e.g. a recurring daily
maintenance pause) with no confirmed calendar source of its own.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal, cast

from aurum_contracts import DataQualityChanged, Price
from sqlalchemy import select

from aurum_core.common.eventbus import EventBus
from aurum_core.common.time import require_utc
from aurum_core.marketdata.adapters.base import SUPPORTED_TIMEFRAMES
from aurum_core.marketdata.candles import TIMEFRAME_SECONDS
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.identity import compute_data_region_ref
from aurum_core.marketdata.instrument_registry import try_get_instrument_metadata
from aurum_core.marketdata.models import Candle, DataQualityState, NormalisedBar, RawBar
from aurum_core.marketdata.session_calendars import (
    SessionCalendar,
    get_session_calendar,
    is_within_daily_closure,
    is_within_weekly_closure,
)

_QualityState = Literal["verified", "suspect", "bad"]

MISSING_INTERVAL = "MISSING_INTERVAL"
DUPLICATE_CANDLE = "DUPLICATE_CANDLE"
INVALID_OHLC = "INVALID_OHLC"
OUT_OF_ORDER_ARRIVAL = "OUT_OF_ORDER_ARRIVAL"
STALE_DATA = "STALE_DATA"
NON_UTC_TIMESTAMP = "NON_UTC_TIMESTAMP"
UNSUPPORTED_TIMEFRAME = "UNSUPPORTED_TIMEFRAME"
VENDOR_PRECISION_INCONSISTENCY = "VENDOR_PRECISION_INCONSISTENCY"
SYNTHETIC_SOURCE_EXCLUDED_FROM_VERIFIED = "SYNTHETIC_SOURCE_EXCLUDED_FROM_VERIFIED"

_CHECK_NAME = "integrity_scan"


@dataclass(frozen=True, slots=True)
class IntegrityFinding:
    check_name: str
    passed: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IntegrityReport:
    data_region: str
    previous_state: str
    new_state: str
    reasons: tuple[str, ...]
    transitioned: bool


def check_unsupported_timeframe(timeframe: str) -> IntegrityFinding:
    if timeframe in SUPPORTED_TIMEFRAMES:
        return IntegrityFinding(UNSUPPORTED_TIMEFRAME, passed=True, reasons=())
    return IntegrityFinding(
        UNSUPPORTED_TIMEFRAME,
        passed=False,
        reasons=(f"{timeframe!r} is not in {SUPPORTED_TIMEFRAMES}",),
    )


def validate_utc_timestamp(value: datetime) -> IntegrityFinding:
    try:
        require_utc(value, field_name="value")
    except ValueError as exc:
        return IntegrityFinding(NON_UTC_TIMESTAMP, passed=False, reasons=(str(exc),))
    return IntegrityFinding(NON_UTC_TIMESTAMP, passed=True, reasons=())


def _is_within_weekly_closure(instant: datetime) -> bool:
    """docs/07 §2/§3: `[Friday 22:00 UTC, Sunday 22:00 UTC]` is
    *expected closure*, not a data gap — the one `EXPECTED_CLOSURE`
    category docs/07 §12 authorizes this module to apply today (holiday/
    half-day closures remain explicitly unresolved, docs/07 §10, and
    correctly stay fail-closed as `UNEXPLAINED_GAP` below — inventing a
    holiday calendar is exactly the "guessing a session boundary" this
    module's own header once flagged as prohibited, and remains so).

    A separate, minimal re-implementation of `intelligence.sessions.
    is_weekend_closure`'s identical boundary, not an import of it:
    `marketdata` may not import `intelligence` (import-linter contract,
    docs/03) — docs/07 §3 itself names `marketdata.integrity` as this
    rule's intended owner, so the boundary is restated here rather than
    imported across a layer this platform deliberately keeps one-way."""
    weekday = instant.weekday()  # Monday=0 ... Sunday=6
    if weekday == 4:  # Friday
        return instant.hour >= 22
    if weekday == 5:  # Saturday
        return True
    if weekday == 6:  # Sunday
        return instant.hour < 22
    return False


def _resolve_session_calendar(instrument: str) -> SessionCalendar | None:
    """docs/07 §3a: an instrument's declared session calendar, or `None`.

    `None` — no metadata registered, no `session_calendar_ref`, or an
    unrecognised ref — always means "keep docs/07 §2's fixed-UTC
    default," which is the fail-closed direction: more gaps stay
    `UNEXPLAINED_GAP`, never fewer.
    """
    metadata = try_get_instrument_metadata(instrument)
    if metadata is None:
        return None
    return get_session_calendar(metadata.session_calendar_ref)


def _is_expected_closure(
    slot: datetime, *, duration: timedelta, calendar: SessionCalendar | None
) -> bool:
    """docs/07 §12 categories (1) and (2), in priority order.

    Without a declared calendar this is exactly `_is_within_weekly_
    closure` — the pre-Milestone-73 behaviour, unchanged for every
    instrument that has not opted in (e.g. EUR/USD, interbank FX, which
    genuinely does trade continuously on weekdays).
    """
    if calendar is None:
        return _is_within_weekly_closure(slot)
    # (1) weekly closure, resolved wholly in the calendar's own timezone
    #     rather than docs/07 §2's fixed-UTC instants (§2 amendment).
    if is_within_weekly_closure(calendar, slot=slot, duration=duration):
        return True
    # (2) recurring venue daily closure.
    return is_within_daily_closure(calendar, slot=slot, duration=duration)


def check_missing_intervals(
    *, instrument: str, timeframe: str, start: datetime, end: datetime
) -> IntegrityFinding:
    """docs/07 §12: a missing interval entirely inside the weekly
    closure window is `EXPECTED_CLOSURE`, not counted as missing; every
    other gap remains `UNEXPLAINED_GAP`, exactly as before this
    document existed (Milestone 2's original, still-correct fail-closed
    default for anything docs/07 doesn't yet resolve — e.g. holidays,
    §10, or any other intraday closure with no confirmed calendar
    source).

    Compares actual expected-slot identity against actual present
    `close_time`s, not raw counts (Milestone 68 fix): a real candle
    that happens to fall inside the declared closure window (docs/07
    §2's own disclosed "immaterial ~1h DST discrepancy" between the
    fixed-UTC weekly boundary and a vendor's true daylight-time close)
    must not silently cancel out a genuinely missing slot elsewhere
    through pure count arithmetic — the original count-only comparison
    could do exactly that, undetected until exercised against real,
    multi-week, gap-containing data (Milestone 68)."""
    duration = timedelta(seconds=TIMEFRAME_SECONDS[timeframe])
    expected_slots = {
        start + duration * i for i in range(1, int((end - start) / duration) + 1)
    }
    with session_scope() as session:
        present = set(
            session.execute(
                select(Candle.close_time).where(
                    Candle.instrument == instrument,
                    Candle.timeframe == timeframe,
                    Candle.close_time > start,
                    Candle.close_time <= end,
                )
            )
            .scalars()
            .all()
        )
    missing_slots = expected_slots - present
    calendar = _resolve_session_calendar(instrument)
    unexplained = {
        slot
        for slot in missing_slots
        if not _is_expected_closure(slot, duration=duration, calendar=calendar)
    }
    if not unexplained:
        return IntegrityFinding(MISSING_INTERVAL, passed=True, reasons=())
    return IntegrityFinding(
        MISSING_INTERVAL,
        passed=False,
        reasons=(
            f"{len(unexplained)} of {len(expected_slots)} expected {timeframe} "
            f"candle(s) missing ({len(missing_slots) - len(unexplained)} "
            "additional gap slot(s) excluded as docs/07 §12 EXPECTED_CLOSURE)",
        ),
    )


def check_duplicate_candles(
    *, instrument: str, timeframe: str, start: datetime, end: datetime
) -> IntegrityFinding:
    with session_scope() as session:
        rows = session.execute(
            select(Candle.close_time, Candle.candle_build_version).where(
                Candle.instrument == instrument,
                Candle.timeframe == timeframe,
                Candle.close_time > start,
                Candle.close_time <= end,
            )
        ).all()
    seen: set[tuple[datetime, str]] = set()
    duplicates: set[tuple[datetime, str]] = set()
    for close_time, build_version in rows:
        key = (close_time, build_version)
        if key in seen:
            duplicates.add(key)
        seen.add(key)
    if not duplicates:
        return IntegrityFinding(DUPLICATE_CANDLE, passed=True, reasons=())
    return IntegrityFinding(
        DUPLICATE_CANDLE,
        passed=False,
        reasons=tuple(
            f"duplicate candle at close_time={ct.isoformat()} " f"build_version={bv!r}"
            for ct, bv in sorted(duplicates)
        ),
    )


def check_invalid_ohlc_candles(
    *, instrument: str, timeframe: str, start: datetime, end: datetime
) -> IntegrityFinding:
    """Defensive re-check of already-stored L2 rows — normalisation
    already validates OHLC (docs/03 §5.2's `CandleClosed` post_init would
    also reject it), so a finding here indicates corruption after the
    fact, not a normal ingestion-time rejection."""
    with session_scope() as session:
        candles = (
            session.execute(
                select(Candle).where(
                    Candle.instrument == instrument,
                    Candle.timeframe == timeframe,
                    Candle.close_time > start,
                    Candle.close_time <= end,
                )
            )
            .scalars()
            .all()
        )
    bad: list[str] = []
    for candle in candles:
        open_p = Price(mantissa=candle.open_mantissa, scale=candle.open_scale)
        high_p = Price(mantissa=candle.high_mantissa, scale=candle.high_scale)
        low_p = Price(mantissa=candle.low_mantissa, scale=candle.low_scale)
        close_p = Price(mantissa=candle.close_mantissa, scale=candle.close_scale)
        common_scale = max(open_p.scale, high_p.scale, low_p.scale, close_p.scale)
        values = [
            p.rescaled_mantissa(common_scale) for p in (open_p, high_p, low_p, close_p)
        ]
        if max(values) != values[1] or min(values) != values[2]:
            bad.append(f"candle_id={candle.candle_id!r}")
    if not bad:
        return IntegrityFinding(INVALID_OHLC, passed=True, reasons=())
    return IntegrityFinding(INVALID_OHLC, passed=False, reasons=tuple(bad))


def check_out_of_order_arrivals(
    *, instrument: str, resolution: str, start: datetime, end: datetime
) -> IntegrityFinding:
    """Docs/04 §3: "raw history reflects reality including vendor
    misbehaviour" — arrivals are never reordered, only *detected* here:
    a bar whose `id` (insertion/arrival order) is lower than a
    previously-arrived bar's, yet whose `vendor_open_time` is later, or
    vice-versa, indicates the vendor delivered out of chronological
    order."""
    with session_scope() as session:
        rows = session.execute(
            select(RawBar.id, RawBar.vendor_open_time)
            .where(
                RawBar.instrument == instrument,
                RawBar.resolution == resolution,
                RawBar.vendor_open_time >= start,
                RawBar.vendor_open_time < end,
            )
            .order_by(RawBar.id)
        ).all()
    violations: list[str] = []
    last_open_time: datetime | None = None
    for row_id, open_time in rows:
        if last_open_time is not None and open_time < last_open_time:
            violations.append(
                f"raw_bars.id={row_id} arrived after a bar with a later "
                f"open_time ({last_open_time.isoformat()} -> "
                f"{open_time.isoformat()})"
            )
        last_open_time = open_time
    if not violations:
        return IntegrityFinding(OUT_OF_ORDER_ARRIVAL, passed=True, reasons=())
    return IntegrityFinding(
        OUT_OF_ORDER_ARRIVAL, passed=False, reasons=tuple(violations)
    )


def check_vendor_precision_inconsistency(
    *, instrument: str, resolution: str, start: datetime, end: datetime
) -> IntegrityFinding:
    """A vendor that reports 2dp prices and then, mid-stream, starts
    reporting 3dp (or vice versa) for the same instrument/resolution is a
    precision-convention change worth flagging — purely mechanical,
    observed from the data itself, no vendor knowledge assumed."""
    with session_scope() as session:
        rows = session.execute(
            select(NormalisedBar.open_time, NormalisedBar.close_scale)
            .where(
                NormalisedBar.instrument == instrument,
                NormalisedBar.resolution == resolution,
                NormalisedBar.open_time >= start,
                NormalisedBar.open_time < end,
            )
            .order_by(NormalisedBar.open_time)
        ).all()
    if not rows:
        return IntegrityFinding(VENDOR_PRECISION_INCONSISTENCY, passed=True, reasons=())
    scales = {scale for _, scale in rows}
    if len(scales) <= 1:
        return IntegrityFinding(VENDOR_PRECISION_INCONSISTENCY, passed=True, reasons=())
    transitions = [
        f"scale changed to {scale} at open_time={open_time.isoformat()}"
        for open_time, scale in rows
    ]
    return IntegrityFinding(
        VENDOR_PRECISION_INCONSISTENCY,
        passed=False,
        reasons=(
            f"observed scales {sorted(scales)} within one range",
            *transitions[:5],
        ),
    )


def check_stale_data(
    *, instrument: str, timeframe: str, as_of: datetime, max_age_multiplier: int = 3
) -> IntegrityFinding:
    """Stale if the most recent candle closes more than
    `max_age_multiplier` timeframe-cadences before `as_of` — purely
    mechanical (timeframe cadence), no session/market-hours knowledge
    required (unlike the closure-vs-unexplained distinction above)."""
    max_age = timedelta(seconds=TIMEFRAME_SECONDS[timeframe] * max_age_multiplier)
    with session_scope() as session:
        latest = session.execute(
            select(Candle.close_time)
            .where(Candle.instrument == instrument, Candle.timeframe == timeframe)
            .order_by(Candle.close_time.desc())
            .limit(1)
        ).scalar_one_or_none()
    if latest is None:
        return IntegrityFinding(
            STALE_DATA, passed=False, reasons=("no candles at all",)
        )
    age = as_of - latest
    if age <= max_age:
        return IntegrityFinding(STALE_DATA, passed=True, reasons=())
    return IntegrityFinding(
        STALE_DATA,
        passed=False,
        reasons=(
            f"latest candle closed {latest.isoformat()}, {age} before as_of "
            f"({as_of.isoformat()}), exceeding {max_age_multiplier}x "
            f"{timeframe} cadence ({max_age})",
        ),
    )


def _latest_state(
    *, instrument: str, layer: str, timeframe_or_resolution: str, at_instant: datetime
) -> str:
    with session_scope() as session:
        row = session.execute(
            select(DataQualityState)
            .where(
                DataQualityState.instrument == instrument,
                DataQualityState.layer == layer,
                DataQualityState.timeframe_or_resolution == timeframe_or_resolution,
                DataQualityState.region_start <= at_instant,
                DataQualityState.region_end >= at_instant,
            )
            .order_by(DataQualityState.occurred_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        return row.new_state if row is not None else "unknown"


def run_integrity_checks(
    *,
    instrument: str,
    timeframe: str,
    start: datetime,
    end: datetime,
    bus: EventBus | None = None,
) -> IntegrityReport:
    """Composes the L2-layer checks into one `verified`/`suspect`/`bad`
    determination for `[start, end)` and, only on an actual state
    transition, persists a `data_quality_states` row and (if `bus` is
    given) publishes `DataQualityChanged` — the same event contract
    live and replay paths share (docs/02 P-03)."""
    with session_scope() as session:
        any_synthetic = (
            session.execute(
                select(Candle.is_synthetic)
                .where(
                    Candle.instrument == instrument,
                    Candle.timeframe == timeframe,
                    Candle.close_time > start,
                    Candle.close_time <= end,
                )
                .limit(1000)
            )
            .scalars()
            .all()
        )

    findings = [
        check_missing_intervals(
            instrument=instrument, timeframe=timeframe, start=start, end=end
        ),
        check_duplicate_candles(
            instrument=instrument, timeframe=timeframe, start=start, end=end
        ),
        check_invalid_ohlc_candles(
            instrument=instrument, timeframe=timeframe, start=start, end=end
        ),
    ]
    reasons: list[str] = [
        reason
        for finding in findings
        if not finding.passed
        for reason in finding.reasons
    ]
    new_state: _QualityState
    if any(not finding.passed for finding in findings):
        new_state = "bad"
    elif any_synthetic and any(any_synthetic):
        new_state = "suspect"
        reasons = [SYNTHETIC_SOURCE_EXCLUDED_FROM_VERIFIED, *reasons]
    else:
        new_state = "verified"
        reasons = reasons or ["ALL_CHECKS_PASSED"]

    data_region = compute_data_region_ref(
        instrument=instrument,
        layer="L2",
        timeframe_or_resolution=timeframe,
        region_start=start,
        region_end=end,
    )
    previous_state = _latest_state(
        instrument=instrument,
        layer="L2",
        timeframe_or_resolution=timeframe,
        at_instant=end,
    )

    transitioned = previous_state != new_state
    if transitioned:
        occurred_at = datetime.now(UTC)
        with session_scope() as session:
            session.add(
                DataQualityState(
                    data_region=data_region,
                    instrument=instrument,
                    layer="L2",
                    timeframe_or_resolution=timeframe,
                    region_start=start,
                    region_end=end,
                    previous_state=previous_state,
                    new_state=new_state,
                    reasons=reasons,
                    check_name=_CHECK_NAME,
                    occurred_at=occurred_at,
                )
            )
        # `DataQualityChanged.previous_state` is one of the three real
        # integrity states (docs/04 §4) — it has no "never checked"
        # value. A genesis classification (`previous_state == "unknown"`,
        # no prior recorded state for this region) is written to
        # `data_quality_states` above for audit purposes but is not an
        # "old -> new state" transition in the docs/03 §5.2 sense, so no
        # event is published for it; only a real verified/suspect/bad ->
        # verified/suspect/bad change publishes `DataQualityChanged`.
        if bus is not None and previous_state != "unknown":
            # previous_state is guaranteed to be a real _QualityState here:
            # `_latest_state` only ever returns "unknown" (excluded by the
            # guard above) or a value this same function previously wrote
            # to `new_state` (a `_QualityState`) — `data_quality_states`
            # has no other writer.
            bus.publish(
                DataQualityChanged(
                    data_region=data_region,
                    layer="L2",
                    previous_state=cast(_QualityState, previous_state),
                    new_state=new_state,
                    reasons=tuple(reasons),
                    occurred_at=occurred_at,
                )
            )

    return IntegrityReport(
        data_region=data_region,
        previous_state=previous_state,
        new_state=new_state,
        reasons=tuple(reasons),
        transitioned=transitioned,
    )
