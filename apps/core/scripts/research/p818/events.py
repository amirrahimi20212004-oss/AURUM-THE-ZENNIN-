"""P818 Phase 8 — calendar structure, separated by how well it is known.

Three tiers, kept apart on purpose.

**Deterministic.** Weekday, week of month, month, quarter, the first
Friday, the third Friday, quarterly triple witching. These are
arithmetic on a date and cannot be wrong.

**Derived from the panel.** Turn of month and holiday weeks are defined
on *trading* days, which the session list knows and a calendar does
not: the turn of the month is the last two and first three sessions the
instrument actually traded, and a holiday week is one with fewer than
five. Deriving them from the data rather than from a holiday table
means they are right for every instrument, including the ones whose
holidays are not American.

**Compiled, and therefore fallible.** FOMC statement days come from the
published schedule and are typed out below. A wrong date here dilutes
an effect rather than inventing one — a non-event day labelled as an
event adds noise to the event bucket and pulls its mean toward the
overall mean — so the failure mode is a false negative, which is the
right way round. CPI is worse: the release moves within a week and is
not a fixed weekday, so it is represented as a *window* rather than a
date and labelled as one. An effect found on a window is an effect on
eight days of the month, and is reported that way.
"""

from __future__ import annotations

from datetime import date

# Statement days, from the published FOMC calendar. 2020 includes the
# two unscheduled inter-meeting cuts, which are genuinely event days
# and would otherwise sit in the control bucket.
FOMC = {
    2016: "01-27 03-16 04-27 06-15 07-27 09-21 11-02 12-14",
    2017: "02-01 03-15 05-03 06-14 07-26 09-20 11-01 12-13",
    2018: "01-31 03-21 05-02 06-13 08-01 09-26 11-08 12-19",
    2019: "01-30 03-20 05-01 06-19 07-31 09-18 10-30 12-11",
    2020: "01-29 03-03 03-15 03-18 04-29 06-10 07-29 09-16 11-05 12-16",
    2021: "01-27 03-17 04-28 06-16 07-28 09-22 11-03 12-15",
    2022: "01-26 03-16 05-04 06-15 07-27 09-21 11-02 12-14",
    2023: "02-01 03-22 05-03 06-14 07-26 09-20 11-01 12-13",
    2024: "01-31 03-20 05-01 06-12 07-31 09-18 11-07 12-18",
    2025: "01-29 03-19 05-07 06-18 07-30 09-17 10-29 12-10",
    2026: "01-28 03-18 04-29 06-17 07-29 09-16 11-04 12-16",
}
FOMC_DAYS = frozenset(f"{y}-{d}" for y, s in FOMC.items() for d in s.split())

# The CPI release window: the eighth to the fifteenth of the month,
# which contains every release in the sample and roughly a third of
# the month's sessions. A window, not a date, and never called one.
CPI_WINDOW = (8, 15)


def _nth_weekday(y: int, m: int, weekday: int, n: int) -> date:
    d = date(y, m, 1)
    shift = (weekday - d.weekday()) % 7
    return date(y, m, 1 + shift + 7 * (n - 1))


def deterministic(day: str) -> dict:
    y, m, d = int(day[:4]), int(day[5:7]), int(day[8:10])
    dt = date(y, m, d)
    nfp = _nth_weekday(y, m, 4, 1)
    opex = _nth_weekday(y, m, 4, 3)
    return {
        "cal_weekday": dt.weekday(),
        "cal_month": m,
        "cal_quarter": (m - 1) // 3 + 1,
        "cal_week_of_month": (d - 1) // 7 + 1,
        "cal_nfp": 1 if dt == nfp else 0,
        "cal_nfp_week": 1 if abs((dt - nfp).days) <= 2 else 0,
        "cal_opex": 1 if dt == opex else 0,
        "cal_opex_week": 1 if abs((dt - opex).days) <= 4 else 0,
        "cal_triple_witching": 1 if (m in (3, 6, 9, 12) and dt == opex) else 0,
        "cal_quarter_end_month": 1 if m in (3, 6, 9, 12) else 0,
        "cal_fomc": 1 if day in FOMC_DAYS else 0,
        "cal_cpi_window": 1 if CPI_WINDOW[0] <= d <= CPI_WINDOW[1] else 0,
    }


def panel_derived(days: list[str]) -> dict[str, dict]:
    """Turn of month and holiday weeks, on trading days rather than dates.

    Both need the whole session list, so they are computed once per
    instrument rather than per session. Neither looks forward in a way
    that matters: an instrument's trading calendar is published in
    advance, so knowing on Monday that Thursday is a holiday is not
    hindsight, it is the exchange notice.
    """
    by_month: dict[str, list[str]] = {}
    by_week: dict[tuple[int, int], list[str]] = {}
    for d in days:
        by_month.setdefault(d[:7], []).append(d)
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        iso = date(y, m, dd).isocalendar()
        by_week.setdefault((iso[0], iso[1]), []).append(d)

    tom: set[str] = set()
    for ds in by_month.values():
        ds.sort()
        tom.update(ds[:3])
        tom.update(ds[-2:])
    short_weeks = {k for k, v in by_week.items() if len(v) < 5}

    out: dict[str, dict] = {}
    for d in days:
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        iso = date(y, m, dd).isocalendar()
        ds = by_month[d[:7]]
        out[d] = {
            "cal_turn_of_month": 1 if d in tom else 0,
            "cal_holiday_week": 1 if (iso[0], iso[1]) in short_weeks else 0,
            "cal_session_of_month": ds.index(d) + 1,
            "cal_sessions_in_week": len(by_week[(iso[0], iso[1])]),
        }
    return out


NAMES = ("cal_weekday", "cal_month", "cal_quarter", "cal_week_of_month",
         "cal_nfp", "cal_nfp_week", "cal_opex", "cal_opex_week",
         "cal_triple_witching", "cal_quarter_end_month", "cal_fomc",
         "cal_cpi_window", "cal_turn_of_month", "cal_holiday_week",
         "cal_session_of_month", "cal_sessions_in_week")
