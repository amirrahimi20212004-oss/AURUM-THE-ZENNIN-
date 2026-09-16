"""Tests for the event-study reaction and decay engines.

The engines exist to survive three failures that produce a convincing
reaction curve out of nothing, so the tests that matter are the negative
ones: a placebo must come back with a large p and no half-life, an event
arriving while the market is shut must be refused rather than recorded as a
zero move, and a permanent repricing must not be reported as decay.

Every series here is deterministic. A seeded generator would still be
reproducible, but a fixed linear congruential walk makes the expected
numbers readable from the test itself.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.diffusion import (
    HORIZONS,
    MIN_EVENTS,
    DiffusionError,
    InformationEvent,
    bar_spacing_minutes,
    build_decay_profile,
    compute_event_id,
    measure_reaction,
)

START = datetime(2024, 1, 1, tzinfo=UTC)
BARS = 20000


def _walk(
    n: int,
    *,
    jump_after: frozenset[int] = frozenset(),
    jump_bps: Decimal = Decimal(100),
) -> list[tuple[datetime, Decimal]]:
    """A deterministic random walk of roughly +/-10 bp steps."""
    out: list[tuple[datetime, Decimal]] = []
    price = Decimal(100)
    state = 12345
    for index in range(n):
        state = (1103515245 * state + 12345) % (2**31)
        step = (Decimal(state % 2001) - Decimal(1000)) / Decimal(1000000)
        price += price * step
        if index in jump_after:
            price += price * jump_bps / Decimal(10000)
        out.append((START + timedelta(minutes=index), price))
    return out


def _events(
    offsets: list[int], *, source: str = "probe", instrument: str = "US_CPI"
) -> list[InformationEvent]:
    events: list[InformationEvent] = []
    for offset in offsets:
        when = START + timedelta(minutes=offset)
        events.append(
            InformationEvent(
                event_id=compute_event_id(
                    source=source,
                    event_time=when,
                    instrument=instrument,
                    category="ECONOMIC_RELEASE",
                ),
                source=source,
                event_time=when,
                instrument=instrument,
                category="ECONOMIC_RELEASE",
                magnitude=Decimal(1),
                surprise=None,
                confidence=Decimal(1),
            )
        )
    return events


EVENT_OFFSETS = list(range(500, 12000, 250))


def test_bar_spacing_is_measured_not_assumed() -> None:
    hourly = [(START + timedelta(hours=i), Decimal(100)) for i in range(50)]
    assert bar_spacing_minutes([t for t, _ in hourly]) == 60


def test_out_of_order_bars_are_refused() -> None:
    bars = _walk(100)
    swapped = [*bars[:50], bars[51], bars[50], *bars[52:]]
    with pytest.raises(DiffusionError, match="not strictly increasing"):
        bar_spacing_minutes([t for t, _ in swapped])


def test_a_real_jump_shows_as_excess_at_the_shortest_horizon() -> None:
    series = _walk(BARS, jump_after=frozenset(o + 1 for o in EVENT_OFFSETS))
    curve = measure_reaction(_events(EVENT_OFFSETS), series, instrument="X")

    assert curve.event_count == len(EVENT_OFFSETS)
    assert curve.dropped_events == 0
    assert curve.bar_spacing_minutes == 1
    assert curve.empirical_p == Decimal(1) / Decimal(201)

    one_minute = curve.point("1m")
    assert one_minute is not None
    assert one_minute.excess_ratio > 10
    # The 100 bp jump is recovered net of drift, not merely detected.
    assert Decimal(95) < one_minute.signed_excess_bps < Decimal(105)


def test_a_placebo_is_not_significant_and_has_no_half_life() -> None:
    """The same events against a series they had no effect on.

    The curve-level p is the gate precisely because a seven-horizon scan
    produces a per-horizon p below 0.05 on noise about a third of the time.
    """
    curve = measure_reaction(_events(EVENT_OFFSETS), _walk(BARS), instrument="X")
    assert curve.empirical_p > Decimal("0.05")

    for point in curve.points:
        assert Decimal("0.7") < point.excess_ratio < Decimal("1.4")

    profile = build_decay_profile(curve)
    assert profile.half_life_minutes is None
    assert profile.absorption_minutes is None


def test_events_arriving_while_the_market_is_shut_are_dropped() -> None:
    """The single largest source of false instantaneous absorption.

    Bars exist only in the first twenty minutes of each hour. Events landing
    in the other forty have no live anchor, and treating the previous close
    as one would record a zero move for every one of them.
    """
    series = [(t, p) for t, p in _walk(BARS) if t.minute < 20]
    dense = list(range(500, 12000, 43))

    in_session = [o for o in dense if (START + timedelta(minutes=o)).minute < 20]
    curve = measure_reaction(_events(in_session), series, instrument="X")
    assert curve.event_count == len(in_session)
    assert curve.dropped_events == 0

    while_shut = [o for o in dense if (START + timedelta(minutes=o)).minute >= 20]
    with pytest.raises(DiffusionError, match="not trading"):
        measure_reaction(_events(while_shut), series, instrument="X")


def test_a_permanent_repricing_is_not_reported_as_a_reversal() -> None:
    """Absorption and reversal are different claims.

    A one-off jump that never comes back stops being *detectable* within
    hours, because the baseline window grows around a fixed displacement.
    The drift-adjusted signed response is what says the move is still there,
    and it must not decay with the excess ratio.
    """
    series = _walk(BARS, jump_after=frozenset(o + 1 for o in EVENT_OFFSETS))
    profile = build_decay_profile(
        measure_reaction(_events(EVENT_OFFSETS), series, instrument="X")
    )

    assert profile.peak_horizon_minutes == 1
    assert profile.absorption_minutes is not None
    assert profile.half_life_minutes is not None
    assert not profile.reverted
    assert profile.signed_at_longest_bps > profile.signed_at_peak_bps / 2


def test_a_reversal_is_reported_as_one() -> None:
    """The same jump, fully undone fifteen minutes later."""
    series = _walk(BARS, jump_after=frozenset(o + 1 for o in EVENT_OFFSETS))
    undo = {o + 16 for o in EVENT_OFFSETS}
    adjustment = Decimal(1)
    reverting: list[tuple[datetime, Decimal]] = []
    for index, (when, price) in enumerate(series):
        if index in undo:
            adjustment /= Decimal(1) + Decimal(100) / Decimal(10000)
        reverting.append((when, price * adjustment))

    profile = build_decay_profile(
        measure_reaction(_events(EVENT_OFFSETS), reverting, instrument="X")
    )
    assert profile.peak_horizon_minutes == 1
    assert profile.reverted
    assert profile.signed_at_longest_bps < profile.signed_at_peak_bps


def test_every_horizon_shares_one_event_sample() -> None:
    series = _walk(BARS)
    curve = measure_reaction(_events(EVENT_OFFSETS), series, instrument="X")
    assert len({point.n for point in curve.points}) == 1
    assert {point.horizon for point in curve.points} == {h for h, _ in HORIZONS}


def test_events_too_close_to_the_end_of_the_series_are_dropped() -> None:
    """A 5-day horizon needs 7,200 minutes of series after the event."""
    series = _walk(BARS)
    late = list(range(BARS - 7000, BARS - 100, 50))
    with pytest.raises(DiffusionError, match="MIN_EVENTS"):
        measure_reaction(_events(late), series, instrument="X")


def test_too_few_events_is_refused_rather_than_reported() -> None:
    series = _walk(BARS)
    with pytest.raises(DiffusionError, match=f"MIN_EVENTS={MIN_EVENTS}"):
        measure_reaction(_events(EVENT_OFFSETS[:5]), series, instrument="X")


def test_a_curve_carries_one_source_and_one_category() -> None:
    series = _walk(BARS)
    mixed = _events(EVENT_OFFSETS[:25], source="a") + _events(
        EVENT_OFFSETS[25:], source="b"
    )
    with pytest.raises(DiffusionError, match="one source and one category"):
        measure_reaction(mixed, series, instrument="X")


def test_an_event_id_must_match_its_content() -> None:
    with pytest.raises(DiffusionError, match="does not match its content"):
        InformationEvent(
            event_id="ev1_deadbeef",
            source="probe",
            event_time=START,
            instrument="US_CPI",
            category="ECONOMIC_RELEASE",
            magnitude=Decimal(1),
            surprise=None,
            confidence=Decimal(1),
        )


def test_the_same_release_collides_rather_than_double_counting() -> None:
    """Identity excludes magnitude, so a revision is the same event."""
    first = compute_event_id(
        source="s", event_time=START, instrument="i", category="ECONOMIC_RELEASE"
    )
    second = compute_event_id(
        source="s", event_time=START, instrument="i", category="ECONOMIC_RELEASE"
    )
    assert first == second
    assert first.startswith("ev1_")


def test_decay_needs_per_horizon_nulls() -> None:
    series = _walk(BARS)
    curve = measure_reaction(_events(EVENT_OFFSETS), series, instrument="X")
    stripped = type(curve)(
        source=curve.source,
        instrument=curve.instrument,
        category=curve.category,
        event_count=curve.event_count,
        dropped_events=curve.dropped_events,
        bar_spacing_minutes=curve.bar_spacing_minutes,
        points=tuple(
            type(p)(
                horizon=p.horizon,
                horizon_minutes=p.horizon_minutes,
                mean_abs_move_bps=p.mean_abs_move_bps,
                mean_signed_move_bps=p.mean_signed_move_bps,
                baseline_abs_move_bps=p.baseline_abs_move_bps,
                baseline_signed_move_bps=p.baseline_signed_move_bps,
                excess_ratio=p.excess_ratio,
                n=p.n,
                empirical_p=None,
            )
            for p in curve.points
        ),
        empirical_p=curve.empirical_p,
    )
    with pytest.raises(DiffusionError, match="per-horizon"):
        build_decay_profile(stripped)


PRE_EVENT_HORIZONS: tuple[tuple[str, int], ...] = (
    ("-60m", -60),
    ("-15m", -15),
    ("-5m", -5),
)


# Deliberately irregular. Perfectly periodic events are a bad fixture for a
# rotation null: if the events repeat every 250 minutes and the effect does
# too, then *every* rotation offset preserves that phase relationship, and
# roughly a quarter of them realign the rotated events with the effect. The
# null is right to report that — a periodic event series really could line
# up with a periodic effect by chance — but real releases are not periodic,
# so a periodic fixture tests the wrong thing.
JITTERED_OFFSETS = [500 + (i * 241) + (i * i * 7) % 113 for i in range(46)]


def test_negative_horizons_measure_the_window_before_an_event() -> None:
    """The pre-event test, which is what separates a source that informs the
    market from one the market front-ran.

    The jump is placed *before* each event. A source whose reaction is
    already complete at the moment it is published is reporting, not
    informing, and only a backward-looking window can say so.
    """
    before = _walk(BARS, jump_after=frozenset(o - 30 for o in JITTERED_OFFSETS))
    curve = measure_reaction(
        _events(JITTERED_OFFSETS), before, instrument="X", horizons=PRE_EVENT_HORIZONS
    )
    assert curve.empirical_p is not None
    assert curve.empirical_p < Decimal("0.05")
    hour_before = curve.point("-60m")
    assert hour_before is not None
    assert hour_before.excess_ratio > 1

    # The same window on a series the events had no effect on stays flat.
    quiet = measure_reaction(
        _events(JITTERED_OFFSETS),
        _walk(BARS),
        instrument="X",
        horizons=PRE_EVENT_HORIZONS,
    )
    assert quiet.empirical_p is not None
    assert quiet.empirical_p > Decimal("0.05")


def test_an_event_too_close_to_the_start_cannot_be_looked_back_from() -> None:
    """Reading one hour before the second bar of the series would index
    `prices[-1]` — the *last* price — and report a two-year move as an
    hourly one."""
    series = _walk(BARS)
    early = list(range(2, 30))
    with pytest.raises(DiffusionError, match="MIN_EVENTS"):
        measure_reaction(
            _events(early), series, instrument="X", horizons=PRE_EVENT_HORIZONS
        )


def test_too_few_rotations_is_refused() -> None:
    series = _walk(BARS)
    with pytest.raises(DiffusionError, match="at least 20 rotations"):
        measure_reaction(_events(EVENT_OFFSETS), series, instrument="X", rotations=8)
