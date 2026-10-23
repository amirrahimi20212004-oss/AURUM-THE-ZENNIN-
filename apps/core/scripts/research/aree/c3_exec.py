"""C3 execution model on 5m OHLC (owner decisions G1, G2, G3; 2026-10-23).

This is a 5-MINUTE OHLC SIMULATION, NOT tick-accurate execution evidence.
Intrabar order is unknown and resolved conservatively.

Conventions:
* Entry (G3): the candidate's own entry price (DOC-24 E-01: trigger close
  +/- 0.10 ATR), at the trigger close time `t`, or the first bar's open if
  that is WORSE (never better), plus half the round-trip spread against
  the trade. Exposure starts with the bar that opens at `t`. R is in
  planned risk |entry - stop|.
* Stop (G3, conservative):
  - triggered when the bar trades at or through the stop;
  - if the bar OPENS beyond the stop, the fill is the open (worse), never
    the unavailable stop price;
  - otherwise the fill is the stop;
  - then half the spread plus the stop-slippage scenario.
* Target (conservative): filled only if the bar trades strictly beyond the
  target (a touch is not enough). The fill is the target, never a better
  open.
* Ambiguous bar (stop and target both reachable): the STOP.
* FX-fix mask (G2): no entry if the bar after `t` is masked (it could not
  be held). An open position is closed at the close of the last bar before
  the mask (`MASK_FLAT`). A candidate is not traded (`MASK_SIGNAL`) if its
  level candle is masked or if its formation span (sweep -> trigger) overlaps
  the mask. Prices are never withheld from signal inputs, so no
  false session extremes are created.
* Data gaps: a forced exit fires if the mask or the 16:55 ET deadline
  falls anywhere between two consecutive bars, not only on a bar that
  exists, so a gap can never carry a position through either.
* Variants (G1):
  - CANONICAL: DOC-24 exits only (stop, target), plus the mask. It may
    hold overnight; research-only.
  - INTRADAY_1655: as CANONICAL, plus flat at the close of the bar ending
    16:55 ET. No entries from 16:55 ET until the 18:00 ET session open.
    Trading day = 18:00 ET -> 16:55 ET, so no position ever crosses the
    17:00 ET daily break.
* End of data: exit at the last close (`END_OF_DATA`), reported separately.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import c3_guard

ET = ZoneInfo("America/New_York")
FLAT_ET = time(16, 55)
REOPEN_ET = time(18, 0)
MEASURED_ET = (time(9, 30), time(16, 0))  # P831 measured window (NY day)
BAR = timedelta(minutes=5)
VARIANTS = ("CANONICAL", "INTRADAY_1655")


@dataclass(frozen=True)
class Bar:
    open_time: datetime
    o: float
    h: float
    lo: float
    c: float


@dataclass(frozen=True)
class Cost:
    name: str
    rt_bp_measured: float  # round trip, bp, inside the NY measured window
    unmeasured_mult: float  # multiplier outside it (UNMEASURED hours)
    stop_slip_bp: float


COSTS = {
    "gross": Cost("gross", 0.0, 1.0, 0.0),
    "base": Cost("base", 0.27 + 0.28, 1.0, 0.0),  # P831 spread + FTMO commission
    "conservative": Cost("conservative", 0.55, 3.0, 0.5),
    "stress": Cost("stress", 0.55, 6.0, 2.0),
}


@dataclass(frozen=True)
class Fill:
    status: str  # TRADED | MASK_NO_ENTRY | MASK_SIGNAL | TIME_NO_ENTRY | NO_NEXT_BAR | DEGENERATE
    direction: int = 0
    entry_time: datetime | None = None
    entry: float = 0.0
    exit_time: datetime | None = None
    exit: float = 0.0
    reason: str = ""
    risk: float = 0.0
    r: float = 0.0
    crossed_1700_et: bool = False


def _rt_bp(c: Cost, t: datetime) -> float:
    lt = t.astimezone(ET).time()
    inside = MEASURED_ET[0] <= lt < MEASURED_ET[1]
    return c.rt_bp_measured * (1.0 if inside else c.unmeasured_mult)


def in_no_entry_window(t: datetime) -> bool:
    """16:55 ET <= local time < 18:00 ET."""
    lt = t.astimezone(ET).time()
    return FLAT_ET <= lt < REOPEN_ET


def flat_deadline(t: datetime) -> datetime:
    """The first 16:55 ET strictly after `t` (INTRADAY_1655 exit deadline)."""
    lt = t.astimezone(ET)
    d = datetime.combine(lt.date(), FLAT_ET, tzinfo=ET)
    if d <= lt:
        d = datetime.combine(lt.date() + timedelta(days=1), FLAT_ET, tzinfo=ET)
    return d.astimezone(UTC)


def held_across_1700_et(entry_time: datetime, exit_time: datetime) -> bool:
    """True if a 17:00 ET instant lies strictly inside (entry, exit)."""
    d = entry_time.astimezone(ET).date()
    while True:
        x = datetime.combine(d, time(17, 0), tzinfo=ET).astimezone(UTC)
        if x >= exit_time:
            return False
        if x > entry_time:
            return True
        d += timedelta(days=1)


def mask_between(a: datetime, b: datetime) -> bool:
    """True if any 5m grid bar opening in [a, b] is masked (covers data gaps)."""
    x = a
    while x <= b:
        if c3_guard.masked(x):
            return True
        x += BAR
    return False


def signal_masked(trace_open_times: list[datetime]) -> bool:
    """`trace_open_times` = the candidate's source candles, level candle first.

    True if the level candle is masked, or if any bar in the FORMATION span
    (earliest of sweep/rejection/retest/trigger -> trigger, gaps included)
    is masked: a setup may not form across the fix window.
    """
    if not trace_open_times:
        return False
    if c3_guard.masked(trace_open_times[0]):
        return True
    rest = trace_open_times[1:]
    return bool(rest) and mask_between(min(rest), max(rest))


def entry_status(*, t: datetime, trace_open_times: list[datetime], variant: str) -> str:
    """Pre-entry eligibility from the candidate alone (no later price)."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant}")
    if signal_masked(trace_open_times):
        return "MASK_SIGNAL"
    if c3_guard.masked(t):
        return "MASK_NO_ENTRY"
    if variant == "INTRADAY_1655" and (
        in_no_entry_window(t) or t + BAR > flat_deadline(t)
    ):
        return "TIME_NO_ENTRY"
    return "ELIGIBLE"


def simulate(
    *,
    direction: int,
    entry: float,
    stop: float,
    target: float,
    t: datetime,
    bars: list[Bar],
    start_idx: int,
    trace_open_times: list[datetime],
    variant: str,
    cost: Cost,
) -> Fill:
    """`bars[start_idx]` must be the bar opening at `t` (the first exposure bar).

    R is measured in PLANNED risk |entry - stop| (ex ante, fixed). The entry
    fill is the worse of the candidate entry and the first bar's open.
    """
    pre = entry_status(t=t, trace_open_times=trace_open_times, variant=variant)
    if pre != "ELIGIBLE":
        return Fill(pre)
    if start_idx >= len(bars) or bars[start_idx].open_time != t:
        return Fill("NO_NEXT_BAR")
    deadline = flat_deadline(t)
    risk = abs(entry - stop)
    if risk <= 0:
        return Fill("DEGENERATE")
    o0 = bars[start_idx].o
    raw = max(entry, o0) if direction > 0 else min(entry, o0)
    e = raw + direction * _rt_bp(cost, t) * 1e-4 * raw / 2

    def done(exit_time: datetime, px: float, reason: str) -> Fill:
        return Fill(
            "TRADED",
            direction,
            t,
            e,
            exit_time,
            px,
            reason,
            risk,
            (px - e) * direction / risk,
            held_across_1700_et(t, exit_time),
        )

    prev_close: float | None = None
    prev_t: datetime | None = None
    for j in range(start_idx, len(bars)):
        b = bars[j]
        # forced exits BEFORE bar b, at the previous bar's close (a real price)
        if prev_close is not None and prev_t is not None:
            reason = None
            if mask_between(prev_t, b.open_time):
                reason = "MASK_FLAT"
            elif variant == "INTRADAY_1655" and b.open_time + BAR > deadline:
                reason = "TIME_1655"
            if reason:
                return done(
                    prev_t,
                    prev_close
                    - direction * _rt_bp(cost, prev_t) * 1e-4 * prev_close / 2,
                    reason,
                )
        half = _rt_bp(cost, b.open_time) * 1e-4 * b.o / 2
        slip = cost.stop_slip_bp * 1e-4 * b.o
        stop_hit = b.lo <= stop if direction > 0 else b.h >= stop
        tgt_hit = b.h > target if direction > 0 else b.lo < target
        if stop_hit:  # also wins an ambiguous bar
            fill = min(stop, b.o) if direction > 0 else max(stop, b.o)
            return done(b.open_time + BAR, fill - direction * (half + slip), "STOP")
        if tgt_hit:
            return done(b.open_time + BAR, target - direction * half, "TARGET")
        prev_close, prev_t = b.c, b.open_time + BAR
    if prev_close is None or prev_t is None:
        return Fill("NO_NEXT_BAR")
    return done(prev_t, prev_close, "END_OF_DATA")
