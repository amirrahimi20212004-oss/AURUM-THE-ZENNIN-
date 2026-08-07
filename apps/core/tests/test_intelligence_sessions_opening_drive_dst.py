"""T-PROP: comprehensive DST-transition coverage for
`intelligence.sessions.opening_drive_active_session_utc` (docs/07 §16,
Milestone 66's formalization of `docs/25` §5.1 OW-01).

Every transition date is *discovered* directly from the IANA tz database
via `zoneinfo` — never hand-computed "last Sunday of March"-style
calendar arithmetic, which risks exactly the kind of hand-rolled-offset
bug `docs/07` §8 warns against — across every year in the research period
(PD-04: 2018-01-01 onward, through the current year). No `hypothesis`
(PBT-library) dependency is introduced: this codebase's own T-PROP
convention (`docs/02` §4, `test_intelligence_sessions.py`) is enumeration
over concrete, real inputs with asserted invariants, not generator-based
testing — this file follows that established convention at a
comprehensive (every transition date, not a few hand-picked examples)
scale, precisely what this milestone's own instructions ask for.
"""

from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from aurum_core.intelligence.sessions import (
    london_session_window_utc,
    new_york_session_window_utc,
    opening_drive_active_session_utc,
)

LONDON_TZ = ZoneInfo("Europe/London")
NEW_YORK_TZ = ZoneInfo("America/New_York")

_RESEARCH_PERIOD_START_YEAR = 2018  # PD-04
_RESEARCH_PERIOD_END_YEAR = 2027  # comfortably past "today"


def _utc_offset_at_local_noon(local_date: date, tz: ZoneInfo) -> timedelta:
    instant = datetime(
        local_date.year, local_date.month, local_date.day, 12, 0, tzinfo=tz
    )
    offset = instant.utcoffset()
    assert offset is not None
    return offset


def _find_dst_transition_dates(tz: ZoneInfo, year: int) -> list[date]:
    """Every calendar date within `year` on which `tz`'s UTC offset (at
    local noon, safely away from the transition instant itself) differs
    from the previous day's — discovered by scanning the real tz
    database, not derived from a "which Sunday" rule."""
    transitions: list[date] = []
    current = date(year, 1, 1)
    previous_offset = _utc_offset_at_local_noon(date(year - 1, 12, 31), tz)
    end = date(year, 12, 31)
    while current <= end:
        offset = _utc_offset_at_local_noon(current, tz)
        if offset != previous_offset:
            transitions.append(current)
        previous_offset = offset
        current += timedelta(days=1)
    return transitions


def _all_transitions() -> list[tuple[str, date]]:
    pairs: list[tuple[str, date]] = []
    for year in range(_RESEARCH_PERIOD_START_YEAR, _RESEARCH_PERIOD_END_YEAR + 1):
        for label, tz in (("london", LONDON_TZ), ("new_york", NEW_YORK_TZ)):
            for transition_date in _find_dst_transition_dates(tz, year):
                pairs.append((label, transition_date))
    return pairs


ALL_TRANSITIONS = _all_transitions()

# Sanity on the discovery mechanism itself: UK has exactly 2 transitions/year
# (BST start + end), US has exactly 2/year (EDT start + end), across 10
# years (2018-2027) -> 40 total, unconditionally, regardless of which
# specific dates the tz database resolves them to.
_EXPECTED_TRANSITION_COUNT = (
    _RESEARCH_PERIOD_END_YEAR - _RESEARCH_PERIOD_START_YEAR + 1
) * 4


def test_transition_discovery_finds_exactly_two_per_zone_per_year() -> None:
    assert len(ALL_TRANSITIONS) == _EXPECTED_TRANSITION_COUNT


def _instants_around(transition_date: date) -> Iterator[datetime]:
    """A spread of UTC evaluation instants spanning the day before, the
    day of, and the day after `transition_date` — including session-open
    boundary-adjacent times (~08:00 local) and off-hour times, so both
    "does a session-open decision change correctly" and "does an
    arbitrary instant still resolve safely" get covered."""
    base = datetime(
        transition_date.year, transition_date.month, transition_date.day, tzinfo=UTC
    )
    for day_offset in (-1, 0, 1):
        for hour in (0, 6, 7, 8, 9, 12, 16, 17, 21, 22, 23):
            yield base + timedelta(days=day_offset, hours=hour)


@pytest.mark.parametrize(
    "zone_label,transition_date",
    ALL_TRANSITIONS,
    ids=[f"{label}-{d.isoformat()}" for label, d in ALL_TRANSITIONS],
)
def test_active_session_never_opens_in_the_future(
    zone_label: str, transition_date: date
) -> None:
    """Look-ahead safety (P-02 spirit): the selected session's own open
    instant must never be after the evaluation instant, on either side
    of every DST transition in the research period."""
    for instant in _instants_around(transition_date):
        _kind, open_instant = opening_drive_active_session_utc(instant)
        assert open_instant <= instant


@pytest.mark.parametrize(
    "zone_label,transition_date",
    ALL_TRANSITIONS,
    ids=[f"{label}-{d.isoformat()}" for label, d in ALL_TRANSITIONS],
)
def test_active_session_is_deterministic_across_transitions(
    zone_label: str, transition_date: date
) -> None:
    for instant in _instants_around(transition_date):
        first = opening_drive_active_session_utc(instant)
        second = opening_drive_active_session_utc(instant)
        assert first == second


def _session_opens_near(
    window_fn: Callable[[datetime], tuple[datetime, datetime]], instant: datetime
) -> set[datetime]:
    """Every `window_fn` session-open instant for the 4 UTC calendar
    dates surrounding `instant` (2 before, 1 after) — built from explicit
    UTC calendar dates at local noon (safely clear of any transition
    instant), never by subtracting a fixed UTC duration from `instant`
    and re-deriving a date from that (the fixed-UTC-subtraction
    anti-pattern this milestone's production fix,
    `intelligence.sessions._most_recent_session_open`, removed —
    deliberately not reintroduced here even as a test-only convenience)."""
    base_date = instant.astimezone(UTC).date()
    opens = set()
    for offset in (-2, -1, 0, 1):
        d = base_date + timedelta(days=offset)
        probe = datetime(d.year, d.month, d.day, 12, tzinfo=UTC)
        opens.add(window_fn(probe)[0])
    return opens


@pytest.mark.parametrize(
    "zone_label,transition_date",
    ALL_TRANSITIONS,
    ids=[f"{label}-{d.isoformat()}" for label, d in ALL_TRANSITIONS],
)
def test_active_session_open_matches_a_real_session_window_start(
    zone_label: str, transition_date: date
) -> None:
    """The returned open instant must be constructed from the
    already-approved §4/§5 primitives — one of the nearby London/New
    York session-open instants — never an independently computed value,
    on both sides of every DST transition."""
    for instant in _instants_around(transition_date):
        kind, open_instant = opening_drive_active_session_utc(instant)
        london_opens = _session_opens_near(london_session_window_utc, instant)
        ny_opens = _session_opens_near(new_york_session_window_utc, instant)
        assert open_instant in (london_opens | ny_opens)
        if kind == "london":
            assert open_instant in london_opens
        else:
            assert open_instant in ny_opens


@pytest.mark.parametrize(
    "zone_label,transition_date",
    ALL_TRANSITIONS,
    ids=[f"{label}-{d.isoformat()}" for label, d in ALL_TRANSITIONS],
)
def test_selected_session_open_exactly_matches_at_the_open_instant(
    zone_label: str, transition_date: date
) -> None:
    """Half-open-interval correctness at the exact session-open instant,
    on both sides of every DST transition: evaluating exactly *at* a
    session's own open instant must select that session, with that exact
    open instant (never the previous day's)."""
    for day_offset in (-1, 0, 1):
        check_date = transition_date + timedelta(days=day_offset)
        london_open, _ = london_session_window_utc(
            datetime(check_date.year, check_date.month, check_date.day, 12, tzinfo=UTC)
        )
        kind, open_instant = opening_drive_active_session_utc(london_open)
        assert kind == "london"
        assert open_instant == london_open

        ny_open, _ = new_york_session_window_utc(
            datetime(check_date.year, check_date.month, check_date.day, 12, tzinfo=UTC)
        )
        kind, open_instant = opening_drive_active_session_utc(ny_open)
        assert kind == "new_york"
        assert open_instant == ny_open


@pytest.mark.parametrize(
    "zone_label,transition_date",
    ALL_TRANSITIONS,
    ids=[f"{label}-{d.isoformat()}" for label, d in ALL_TRANSITIONS],
)
def test_active_session_change_only_at_a_real_session_open(
    zone_label: str, transition_date: date
) -> None:
    """DST-correctness invariant: stepping the evaluation instant forward
    minute-by-minute across a transition, the selected session may only
    ever change *at* a genuine London or New York session-open instant —
    never merely because the DST offset itself shifted (DST transitions
    occur at 01:00/02:00 local, never at an 08:00 session-open instant,
    so a transition alone must never by itself flip the selection)."""
    window_start = datetime(
        transition_date.year,
        transition_date.month,
        transition_date.day,
        0,
        0,
        tzinfo=UTC,
    ) - timedelta(hours=6)
    window_end = window_start + timedelta(hours=36)

    real_open_instants: set[datetime] = set()
    probe = window_start - timedelta(days=1)
    while probe <= window_end + timedelta(days=1):
        real_open_instants.add(london_session_window_utc(probe)[0])
        real_open_instants.add(new_york_session_window_utc(probe)[0])
        probe += timedelta(days=1)

    previous = opening_drive_active_session_utc(window_start)
    instant = window_start + timedelta(minutes=15)
    while instant <= window_end:
        current = opening_drive_active_session_utc(instant)
        if current != previous:
            # The change must be attributable to a session opening within
            # the last 15 minutes (this loop's own step size) at or before
            # `instant` -- i.e. a real open instant lies in (instant -
            # 15m, instant].
            assert any(
                instant - timedelta(minutes=15) < open_instant <= instant
                for open_instant in real_open_instants
            ), (
                f"active session changed at {instant.isoformat()} without a "
                f"real session-open instant nearby (transition {zone_label} "
                f"{transition_date.isoformat()})"
            )
        previous = current
        instant += timedelta(minutes=15)


# ---------------------------------------------------------------------------
# Named UK/US divergence-window dates (explicit, concrete-value assertions,
# not just invariants) -- periods where London and New York switch DST on
# different dates.
# ---------------------------------------------------------------------------


def test_march_divergence_window_us_started_uk_has_not() -> None:
    """2026-03-09: US DST already started (2nd Sunday, 2026-03-08), UK's
    hasn't (last Sunday is 2026-03-29) -> US is UTC-4, UK is UTC+0. New
    York's 08:00-local open is 12:00 UTC; London's is 08:00 UTC. At
    13:00 UTC (after both have opened), New York -- the later opener --
    is active."""
    instant = datetime(2026, 3, 9, 13, 0, tzinfo=UTC)
    kind, open_instant = opening_drive_active_session_utc(instant)
    assert kind == "new_york"
    assert open_instant == datetime(2026, 3, 9, 12, 0, tzinfo=UTC)

    # Before New York opens (11:00 UTC) but after London has (08:00 UTC):
    # London is active.
    kind, open_instant = opening_drive_active_session_utc(
        datetime(2026, 3, 9, 11, 0, tzinfo=UTC)
    )
    assert kind == "london"
    assert open_instant == datetime(2026, 3, 9, 8, 0, tzinfo=UTC)


def test_late_october_divergence_window_uk_ended_us_has_not() -> None:
    """UK's BST ends earlier (last Sunday in October, 2026-10-25) than
    US's EDT (first Sunday in November, 2026-11-01). For the intervening
    week, UK is back to UTC+0 (GMT) while US is still on UTC-4 (EDT) — a
    4-hour gap instead of the usual 5, the mirror-image divergence window
    to March's (US-transitions-first) case above."""
    instant = datetime(2026, 10, 28, 13, 0, tzinfo=UTC)
    london_start, _ = london_session_window_utc(instant)
    ny_start, _ = new_york_session_window_utc(instant)
    assert london_start == datetime(2026, 10, 28, 8, 0, tzinfo=UTC)  # UK on GMT
    assert ny_start == datetime(2026, 10, 28, 12, 0, tzinfo=UTC)  # US still EDT

    kind, open_instant = opening_drive_active_session_utc(instant)
    assert kind == "new_york"
    assert open_instant == ny_start


# ---------------------------------------------------------------------------
# Boundary conditions immediately before/after a transition.
# ---------------------------------------------------------------------------


def test_uk_spring_forward_boundary_2026() -> None:
    """2026-03-29 (last Sunday in March): UK BST begins. The day before,
    London's local-clock 08:00 open is 08:00 UTC (GMT); the day of and
    after, it is 07:00 UTC (BST) -- exactly a one-hour shift, at the
    correct date, with no manual offset table."""
    before = london_session_window_utc(datetime(2026, 3, 28, 12, tzinfo=UTC))[0]
    on = london_session_window_utc(datetime(2026, 3, 29, 12, tzinfo=UTC))[0]
    after = london_session_window_utc(datetime(2026, 3, 30, 12, tzinfo=UTC))[0]
    assert before == datetime(2026, 3, 28, 8, 0, tzinfo=UTC)
    assert on == datetime(2026, 3, 29, 7, 0, tzinfo=UTC)
    assert after == datetime(2026, 3, 30, 7, 0, tzinfo=UTC)


def test_us_fall_back_boundary_2026() -> None:
    """2026-11-01 (1st Sunday in November): US EDT ends. The day before,
    New York's local-clock 08:00 open is 12:00 UTC (EDT); the day of and
    after, it is 13:00 UTC (EST)."""
    before = new_york_session_window_utc(datetime(2026, 10, 31, 15, tzinfo=UTC))[0]
    on = new_york_session_window_utc(datetime(2026, 11, 1, 15, tzinfo=UTC))[0]
    after = new_york_session_window_utc(datetime(2026, 11, 2, 15, tzinfo=UTC))[0]
    assert before == datetime(2026, 10, 31, 12, 0, tzinfo=UTC)
    assert on == datetime(2026, 11, 1, 13, 0, tzinfo=UTC)
    assert after == datetime(2026, 11, 2, 13, 0, tzinfo=UTC)


def test_active_session_naive_datetime_rejected() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        opening_drive_active_session_utc(datetime(2026, 3, 29, 9, 0))
