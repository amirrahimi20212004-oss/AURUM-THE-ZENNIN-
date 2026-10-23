"""S03 core: month-end last-hour index pressure. Definitions frozen by
docs/evidence/aree/14-s03-preregistration.md.

* Calendar: NYSE rule calendar (s02_data). E(m) is the last session of
  month m; E(m-1) the previous month's last session.
* Signal for a session d (d is not the month's first session):
      x(d) = ln TR_SPY[d-1]/TR_SPY[E(m-1)] - ln TR_TLT[d-1]/TR_TLT[E(m-1)]
  Daily total returns (distributions at ex-dates), read through
  s02_core.View truncated at d-1. Latest input: 16:00 ET on d-1.
* Outcome on session d for an intraday instrument:
      y(d) = ln close(15:59 bar) - ln open(15:00 bar)    [ET; bar = its start minute]
  Both bars must exist (vendor rows; nothing filled), and at least 55 of
  the 60 minutes 15:00-15:59 must exist. Otherwise d is dropped: an
  outcome-independent data rule, logged. Variant windows use the same rule
  over their own span.
* Event days: d = E(m). Control days: sessions 5 .. n(m)-4 of each month
  (1-based), i.e. not within 4 sessions of either month boundary.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

import s02_core as c2

MIN_WINDOW_COVERAGE = 0.9  # 55 of 60 minutes for the primary window


@dataclass(frozen=True)
class Day:
    i: int  # index in the session calendar
    month: str
    pos: int  # 1-based session number within the month
    n_month: int  # sessions in the month
    e_prev: int  # index of the previous month's last session
    quarter_end: bool

    @property
    def is_month_end(self) -> bool:
        return self.pos == self.n_month

    @property
    def is_control(self) -> bool:
        return 5 <= self.pos <= self.n_month - 4


def calendar_days(days: list[date]) -> list[Day]:
    by: dict[str, list[int]] = {}
    for i, d in enumerate(days):
        by.setdefault(f"{d.year}-{d.month:02d}", []).append(i)
    months = sorted(by)
    out = []
    for j in range(1, len(months)):
        m, idx = months[j], by[months[j]]
        e_prev = by[months[j - 1]][-1]
        for p, i in enumerate(idx, start=1):
            out.append(Day(i, m, p, len(idx), e_prev, int(m[5:]) in (3, 6, 9, 12)))
    return out


def signal(tr_eq: list[float], tr_bd: list[float], d: Day) -> float | None:
    """x(d). Reads only indices <= d.i - 1 (View-enforced)."""
    if d.i - 1 <= d.e_prev:
        return None  # first session of the month: no month-to-date history
    ve, vb = c2.View(tr_eq, d.i - 1), c2.View(tr_bd, d.i - 1)
    return math.log(ve[d.i - 1] / ve[d.e_prev]) - math.log(vb[d.i - 1] / vb[d.e_prev])


def window_return(
    bars: dict[int, tuple[float, ...]],
    start: int,
    end: int,
    min_cov: float = MIN_WINDOW_COVERAGE,
) -> float | None:
    """ln close(end) - ln open(start); minute indices from 09:30 ET; end inclusive."""
    if start not in bars or end not in bars:
        return None
    present = sum(1 for k in range(start, end + 1) if k in bars)
    if present < min_cov * (end - start + 1):
        return None
    return math.log(bars[end][3] / bars[start][0])


WINDOWS = {  # name: (start minute, end minute) from 09:30 ET
    "primary_1500_1559": (330, 389),
    "v_1530_1559": (360, 389),
    "v_1400_1559": (270, 389),
}


def series(
    days: list[Day],
    tr_eq: list[float],
    tr_bd: list[float],
    intraday: dict[str, dict[int, tuple[float, ...]]],
    cal: list[date],
    window: str = "primary_1500_1559",
    select: str = "month_end",
) -> list[tuple[Day, float, float]]:
    s, e = WINDOWS[window]
    out = []
    for d in days:
        if (select == "month_end" and not d.is_month_end) or (
            select == "control" and not d.is_control
        ):
            continue
        x = signal(tr_eq, tr_bd, d)
        if x is None:
            continue
        y = window_return(intraday.get(cal[d.i].isoformat(), {}), s, e)
        if y is None:
            continue
        out.append((d, x, y))
    return out


def by_month(rows: Iterable[tuple[Day, float]]) -> dict[str, float]:
    acc: dict[str, float] = {}
    for d, v in rows:
        acc[d.month] = acc.get(d.month, 0.0) + v
    return acc
