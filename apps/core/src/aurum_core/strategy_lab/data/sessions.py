"""DST-correct session calendars for the lab, following DOC-07.

Every window is defined in local civil time and resolved through the
IANA tz database, never as a fixed UTC offset. The resolution is
vectorised per UTC hour: both America/New_York and Europe/London change
offset only on whole UTC hours, so computing the offset once per
distinct hour is exact, and costs ~50k zoneinfo lookups for six years of
1-minute bars instead of ~2 million.

Session windows (DOC-07 §4-§7, plus the directive's cash opens):

* `asia`        00:00-08:00 Europe/London
* `london`      08:00-16:30 Europe/London
* `new_york`    08:00-17:00 America/New_York
* `ny_cash`     09:30-16:00 America/New_York (US equity-index cash session)
* `ftse_cash`   08:00-16:30 Europe/London (LSE cash session)

The trading day ends at 17:00 America/New_York (DOC-07 §9 daily-candle
convention), so "previous day" for a futures-style instrument means the
previous 17:00-to-17:00 New York day, not the UTC calendar day — unless
an experiment explicitly selects `day_boundary="utc"`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from typing import Literal
from zoneinfo import ZoneInfo

import numpy as np

from aurum_core.strategy_lab.data.bars import (
    NS_PER_SECOND,
    BarSeries,
    BoolArray,
    IntArray,
)

NEW_YORK = "America/New_York"
LONDON = "Europe/London"
NS_PER_MINUTE = 60 * NS_PER_SECOND
NS_PER_HOUR = 60 * NS_PER_MINUTE
NS_PER_DAY = 24 * NS_PER_HOUR

SessionName = Literal["asia", "london", "new_york", "ny_cash", "ftse_cash"]
DayBoundary = Literal["ny_17", "utc", "london_midnight"]


@dataclass(frozen=True, slots=True)
class SessionWindow:
    name: str
    zone: str
    start_minute: int
    end_minute: int


SESSIONS: dict[str, SessionWindow] = {
    "asia": SessionWindow("asia", LONDON, 0, 8 * 60),
    "london": SessionWindow("london", LONDON, 8 * 60, 16 * 60 + 30),
    "new_york": SessionWindow("new_york", NEW_YORK, 8 * 60, 17 * 60),
    "ny_cash": SessionWindow("ny_cash", NEW_YORK, 9 * 60 + 30, 16 * 60),
    "ftse_cash": SessionWindow("ftse_cash", LONDON, 8 * 60, 16 * 60 + 30),
}


@lru_cache(maxsize=200_000)
def _offset_seconds(zone: str, utc_hour: int) -> int:
    instant = datetime.fromtimestamp(utc_hour * 3600, tz=UTC)
    offset = instant.astimezone(ZoneInfo(zone)).utcoffset()
    assert offset is not None
    return int(offset.total_seconds())


def local_ns(open_ns: IntArray, zone: str) -> IntArray:
    """UTC epoch ns shifted to local wall-clock ns (for arithmetic on
    minutes-of-day and dates only; the result is not an instant)."""
    hours = open_ns // np.int64(NS_PER_HOUR)
    unique, inverse = np.unique(hours, return_inverse=True)
    offsets = np.fromiter(
        (_offset_seconds(zone, int(h)) for h in unique),
        dtype=np.int64,
        count=len(unique),
    )
    return open_ns + offsets[inverse] * np.int64(NS_PER_SECOND)


@dataclass(frozen=True, slots=True)
class CalendarFeatures:
    """Per-bar calendar facts, all computable at the bar's own open time."""

    ny_minute: IntArray
    """Minutes since local midnight in New York at bar open."""
    london_minute: IntArray
    ny_date: IntArray
    """Days since the epoch of the New York local date."""
    london_date: IntArray
    ny_weekday: IntArray
    """Monday=0 ... Sunday=6, New York local."""
    london_weekday: IntArray
    trading_day: IntArray
    """17:00 New York trading-day id (DOC-07 §9)."""
    utc_date: IntArray


def calendar_features(bars: BarSeries) -> CalendarFeatures:
    ny = local_ns(bars.open_ns, NEW_YORK)
    ldn = local_ns(bars.open_ns, LONDON)
    day = np.int64(NS_PER_DAY)
    ny_date = ny // day
    ldn_date = ldn // day
    # Epoch day 0 (1970-01-01) was a Thursday: weekday index 3.
    return CalendarFeatures(
        ny_minute=((ny % day) // np.int64(NS_PER_MINUTE)).astype(np.int64),
        london_minute=((ldn % day) // np.int64(NS_PER_MINUTE)).astype(np.int64),
        ny_date=ny_date.astype(np.int64),
        london_date=ldn_date.astype(np.int64),
        ny_weekday=((ny_date + 3) % 7).astype(np.int64),
        london_weekday=((ldn_date + 3) % 7).astype(np.int64),
        trading_day=((ny + np.int64(7 * NS_PER_HOUR)) // day).astype(np.int64),
        utc_date=(bars.open_ns // day).astype(np.int64),
    )


def day_ids(cal: CalendarFeatures, boundary: DayBoundary) -> IntArray:
    if boundary == "ny_17":
        return cal.trading_day
    if boundary == "utc":
        return cal.utc_date
    return cal.london_date


def in_session(cal: CalendarFeatures, session: str) -> BoolArray:
    window = SESSIONS[session]
    minute = cal.ny_minute if window.zone == NEW_YORK else cal.london_minute
    weekday = cal.ny_weekday if window.zone == NEW_YORK else cal.london_weekday
    result: BoolArray = (
        (minute >= window.start_minute) & (minute < window.end_minute) & (weekday < 5)
    )
    return result


def session_dates(cal: CalendarFeatures, session: str) -> IntArray:
    window = SESSIONS[session]
    return cal.ny_date if window.zone == NEW_YORK else cal.london_date


def session_label(cal: CalendarFeatures) -> list[str]:
    """One label per bar for breakdown reporting: the first matching of
    london/new_york overlap, london, new_york, asia, else `off_hours`."""
    ldn = in_session(cal, "london")
    nyk = in_session(cal, "new_york")
    asia = in_session(cal, "asia")
    labels: list[str] = []
    for a, b, c in zip(ldn.tolist(), nyk.tolist(), asia.tolist(), strict=True):
        if a and b:
            labels.append("london_ny_overlap")
        elif a:
            labels.append("london")
        elif b:
            labels.append("new_york")
        elif c:
            labels.append("asia")
        else:
            labels.append("off_hours")
    return labels
