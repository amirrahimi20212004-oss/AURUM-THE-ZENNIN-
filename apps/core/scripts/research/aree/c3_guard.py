"""C3 (gold failed breakout) governance primitives: partitions and the
protected FX-fix mask. No market data, no outcomes.

* Partitions (proposed, `15-c3-preregistration.md` section 3):
  - DISCOVERY 2016-01-01 .. 2019-12-31 (SEEN by X06: exploratory only)
  - VALIDATION 2020-01-01 .. 2022-12-31 (SEEN by X06: exploratory only)
  - CONFIRMATION 2009-01-01 .. 2015-12-31: PROPOSED RESERVE R02. Refused
    here until an owner unlock exists (no unlock mechanism is implemented)
  - 2023-01 .. 2026-09 refused by lse.guard (global); >= 2026-10 FORWARD
* PROTECTED window (owner Decision 1: PEI-Q1 owns the 4pm London FX fix):
  15:30-16:30 Europe/London, every day, DST-aware. A 5m candle is masked
  if any part of [open, open + 5m) overlaps the window. Masked candles are
  withheld from every signal input. No trigger may be evaluated inside
  the window, and no position may be held into it.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import lse

LONDON = ZoneInfo("Europe/London")
MASK_START, MASK_END = time(15, 30), time(16, 30)
REGISTRY_MASK = "Europe/London 15:30-16:30"  # guard2 tod key this module enforces
BAR = timedelta(minutes=5)
PARTITIONS = {
    "discovery": (date(2016, 1, 1), date(2020, 1, 1)),
    "validation": (date(2020, 1, 1), date(2023, 1, 1)),
}
RESERVED_CONFIRMATION = (date(2009, 1, 1), date(2016, 1, 1))


def window_utc(day_london: date) -> tuple[datetime, datetime]:
    a = datetime.combine(day_london, MASK_START, LONDON).astimezone(UTC)
    b = datetime.combine(day_london, MASK_END, LONDON).astimezone(UTC)
    return a, b


def masked(bar_open_utc: datetime) -> bool:
    """True if [open, open + 5m) overlaps 15:30-16:30 London on that London date."""
    if bar_open_utc.tzinfo is None:
        raise ValueError("bar_open_utc must be timezone-aware UTC")
    end = bar_open_utc + BAR
    for d in {bar_open_utc.astimezone(LONDON).date(), end.astimezone(LONDON).date()}:
        a, b = window_utc(d)
        if bar_open_utc < b and end > a:
            return True
    return False


def must_be_flat_by(bar_open_utc: datetime) -> datetime | None:
    """If the NEXT bar is masked, a position must be closed at this bar's close."""
    nxt = bar_open_utc + BAR
    return nxt if masked(nxt) and not masked(bar_open_utc) else None


def check_partition(start: date, end: date, purpose: str) -> None:
    """Refuse the reserved confirmation set and anything the global guard refuses."""
    lo, hi = RESERVED_CONFIRMATION
    if start < hi and end > lo:
        raise lse.ForbiddenPartitionError(
            f"{start}..{end} overlaps the proposed C3 reserve {lo}..{hi} (owner unlock required)"
        )
    lse.guard(start, end)
    if purpose not in PARTITIONS:
        raise ValueError(f"unknown purpose {purpose}")
    p0, p1 = PARTITIONS[purpose]
    if start < p0 or end > p1:
        raise ValueError(f"{start}..{end} outside the {purpose} partition {p0}..{p1}")
