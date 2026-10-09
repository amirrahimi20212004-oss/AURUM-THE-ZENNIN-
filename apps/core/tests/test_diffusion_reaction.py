"""Tests for the event-study reaction and decay engines.

The engines exist to survive failures that produce a convincing reaction
curve when nothing happened, so the negative tests carry the weight: a
placebo must come back with a large p and no half-life, an event arriving
while the market is shut must be refused rather than recorded as a zero
move, a permanent repricing must not be reported as decay, and — the one
that invalidated an earlier design — **an event at a busy time of day must
not be significant merely for being at a busy time of day.**

The fixture is therefore a series with a real intraday volatility profile
and real days, not a flat walk. That is what the day-shift null needs to be
testable at all: its whole premise is that 08:30 is compared against 08:30.

Everything is deterministic. A fixed linear congruential walk keeps the
expected numbers readable from the test itself.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.diffusion import (
    MIN_EVENTS,
    DiffusionError,
    InformationEvent,
    bar_spacing_minutes,
    build_decay_profile,
    compute_event_id,
    measure_reaction,
)

START = datetime(2024, 1, 1, tzinfo=UTC)
SPACING = 15
BARS_PER_DAY = 24 * 60 // SPACING
DAYS = 150
BARS = DAYS * BARS_PER_DAY

HORIZONS: tuple[tuple[str, int], ...] = (
    ("15m", 15),
    ("1h", 60),
    ("4h", 240),
    ("1d", 1440),
    ("5d", 7200),
)
PRE_EVENT_HORIZONS: tuple[tuple[str, int], ...] = (
    ("-4h", -240),
    ("-1h", -60),
    ("-15m", -15),
)

BUSY_MINUTE = 13 * 60 + 30
"""13:30 UTC. The fixture makes this the most volatile minute of every day,
exactly as the US macro release hour is in real data."""


def _walk(
    *,
    jump_after: frozenset[datetime] = frozenset(),
    jump_bps: Decimal = Decimal(100),
    busy_multiplier: int = 8,
) -> list[tuple[datetime, Decimal]]:
    """A deterministic walk whose volatility peaks at `BUSY_MINUTE` daily."""
    out: list[tuple[datetime, Decimal]] = []
    price = Decimal(100)
    state = 12345
    for index in range(BARS):
        when = START + timedelta(minutes=SPACING * index)
        state = (1103515245 * state + 12345) % (2**31)
        step = (Decimal(state % 2001) - Decimal(1000)) / Decimal(1000000)
        minute_of_day = when.hour * 60 + when.minute
        if abs(minute_of_day - BUSY_MINUTE) <= 60:
            step *= busy_multiplier
        price += price * step
        if when in jump_after:
            price += price * jump_bps / Decimal(10000)
        out.append((when, price))
    return out


def _event_times(*, every: int = 3, at_minute: int = BUSY_MINUTE) -> list[datetime]:
    """One event at the same clock time, every `every` days."""
    base = START + timedelta(minutes=at_minute)
    return [base + timedelta(days=d) for d in range(5, DAYS - 10, every)]


def _events(when: list[datetime], *, source: str = "probe") -> list[InformationEvent]:
    return [
        InformationEvent(
            event_id=compute_event_id(
                source=source,
                event_time=t,
                instrument="US",
                category="ECONOMIC_RELEASE",
            ),
            source=source,
            event_time=t,
            instrument="US",
            category="ECONOMIC_RELEASE",
            magnitude=Decimal(1),
            surprise=None,
            confidence=Decimal(1),
        )
        for t in when
    ]


def _measure(series, when, **kwargs):  # type: ignore[no-untyped-def]
    kwargs.setdefault("horizons", HORIZONS)
    kwargs.setdefault("rotations", 40)
    return measure_reaction(_events(when), series, instrument="X", **kwargs)


def test_bar_spacing_is_measured_not_assumed() -> None:
    hourly = [(START + timedelta(hours=i), Decimal(100)) for i in range(50)]
    assert bar_spacing_minutes([t for t, _ in hourly]) == 60


def test_out_of_order_bars_are_refused() -> None:
    bars = _walk()[:100]
    swapped = [*bars[:50], bars[51], bars[50], *bars[52:]]
    with pytest.raises(DiffusionError, match="not strictly increasing"):
        bar_spacing_minutes([t for t, _ in swapped])


def test_a_busy_time_of_day_is_not_mistaken_for_a_reaction() -> None:
    """**The test that invalidated the previous design.**

    Events sit at the most volatile minute of every day and carry no
    information whatsoever. Against an all-hours baseline — which averages
    in the quiet overnight — the event window is many times larger and every
    one of these comes back significant. Against the same clock time on
    other days, there is nothing there, which is the truth.
    """
    when = _event_times()
    curve = _measure(_walk(), when)

    assert curve.empirical_p is not None
    assert curve.empirical_p > Decimal("0.05")
    for point in curve.points:
        assert Decimal("0.5") < point.excess_ratio < Decimal("2.0"), point.horizon

    profile = build_decay_profile(curve)
    assert profile.half_life_minutes is None
    assert profile.absorption_minutes is None


def test_the_all_hours_baseline_this_replaces_would_have_been_fooled() -> None:
    """Quantifies the bias the day-shift null removes.

    The same placebo events, measured against the mean move over *every*
    bar rather than the same clock time on other days. The ratio is far
    above 1 on information that does not exist.
    """
    series = _walk()
    when = _event_times()
    curve = _measure(series, when)
    point = curve.point("15m")
    assert point is not None

    prices = [p for _, p in series]
    total = Decimal(0)
    for index in range(len(prices) - 1):
        total += abs(prices[index + 1] - prices[index]) / prices[index]
    all_hours = total / Decimal(len(prices) - 1) * Decimal(10000)

    naive_ratio = point.mean_abs_move_bps / all_hours
    assert naive_ratio > 3, "the fixture must reproduce the bias to test it"
    assert point.excess_ratio < Decimal("2.0"), "the day-shift null removes it"


def test_a_real_jump_is_still_found() -> None:
    """The null must not be so conservative that nothing survives it."""
    when = _event_times()
    series = _walk(
        jump_after=frozenset(t + timedelta(minutes=SPACING) for t in when),
        jump_bps=Decimal(400),
    )
    curve = _measure(series, when)

    assert curve.empirical_p is not None
    assert curve.empirical_p <= Decimal("0.05")
    shortest = curve.point("15m")
    assert shortest is not None
    assert shortest.excess_ratio > Decimal("1.5")
    assert shortest.signed_excess_bps > Decimal(200)


def test_a_release_day_is_never_a_control_for_a_release_day() -> None:
    """Daily events leave no event-free day to shift onto, and the engine
    refuses rather than building a null out of other release days."""
    daily = _event_times(every=1)
    with pytest.raises(DiffusionError, match="event-free tradeable days"):
        _measure(_walk(), daily)


def test_relocation_is_reported_so_a_weak_null_is_visible() -> None:
    curve = _measure(_walk(), _event_times(every=4))
    assert curve.rotations_used >= 20
    assert Decimal(0) < curve.relocation_fraction <= Decimal(1)


def test_events_arriving_while_the_market_is_shut_are_dropped() -> None:
    """The largest source of false instantaneous absorption.

    Bars exist only between 13:00 and 17:00 UTC. Events at 20:00 have no
    live anchor, and treating the previous close as one would record a zero
    move for every one of them.
    """
    series = [(t, p) for t, p in _walk() if 13 <= t.hour < 17]
    in_session = _event_times(at_minute=14 * 60)
    curve = _measure(series, in_session)
    assert curve.dropped_events == 0

    while_shut = _event_times(at_minute=20 * 60)
    with pytest.raises(DiffusionError, match="not trading"):
        _measure(series, while_shut)


def test_a_permanent_repricing_is_not_reported_as_a_reversal() -> None:
    """Absorption and reversal are different claims. A jump that never comes
    back stops being *detectable* long before it stops being true, and the
    drift-adjusted signed response is what says so."""
    when = _event_times()
    series = _walk(
        jump_after=frozenset(t + timedelta(minutes=SPACING) for t in when),
        jump_bps=Decimal(400),
    )
    profile = build_decay_profile(_measure(series, when))
    assert not profile.reverted
    assert profile.signed_at_longest_bps > profile.signed_at_peak_bps / 2


def test_a_reversal_is_reported_as_one() -> None:
    when = _event_times()
    series = _walk(
        jump_after=frozenset(t + timedelta(minutes=SPACING) for t in when),
        jump_bps=Decimal(400),
    )
    undo = {t + timedelta(minutes=SPACING * 5) for t in when}
    adjustment = Decimal(1)
    reverting: list[tuple[datetime, Decimal]] = []
    for moment, price in series:
        if moment in undo:
            adjustment /= Decimal(1) + Decimal(400) / Decimal(10000)
        reverting.append((moment, price * adjustment))

    profile = build_decay_profile(_measure(reverting, when))
    assert profile.reverted
    assert profile.signed_at_longest_bps < profile.signed_at_peak_bps


def test_every_horizon_shares_one_event_sample() -> None:
    curve = _measure(_walk(), _event_times())
    assert len({point.n for point in curve.points}) == 1
    assert {p.horizon for p in curve.points} == {h for h, _ in HORIZONS}


def test_negative_horizons_measure_the_window_before_an_event() -> None:
    """The pre-event test, which separates a source that informs the market
    from one the market front-ran."""
    when = _event_times()
    before = _walk(
        jump_after=frozenset(t - timedelta(minutes=SPACING * 2) for t in when),
        jump_bps=Decimal(400),
    )
    curve = _measure(before, when, horizons=PRE_EVENT_HORIZONS)
    assert curve.empirical_p is not None
    assert curve.empirical_p <= Decimal("0.05")

    quiet = _measure(_walk(), when, horizons=PRE_EVENT_HORIZONS)
    assert quiet.empirical_p is not None
    assert quiet.empirical_p > Decimal("0.05")


def test_too_few_events_is_refused_rather_than_reported() -> None:
    with pytest.raises(DiffusionError, match=f"MIN_EVENTS={MIN_EVENTS}"):
        _measure(_walk(), _event_times()[:5])


def test_a_curve_carries_one_source_and_one_category() -> None:
    when = _event_times()
    mixed = _events(when[:20], source="a") + _events(when[20:], source="b")
    with pytest.raises(DiffusionError, match="one source and one category"):
        measure_reaction(mixed, _walk(), instrument="X", horizons=HORIZONS)


def test_an_event_id_must_match_its_content() -> None:
    with pytest.raises(DiffusionError, match="does not match its content"):
        InformationEvent(
            event_id="ev1_deadbeef",
            source="probe",
            event_time=START,
            instrument="US",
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
    curve = _measure(_walk(), _event_times())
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
        rotations_used=curve.rotations_used,
        relocation_fraction=curve.relocation_fraction,
    )
    with pytest.raises(DiffusionError, match="per-horizon"):
        build_decay_profile(stripped)


def test_too_few_placements_is_refused() -> None:
    with pytest.raises(DiffusionError, match="at least 20 day-shift"):
        _measure(_walk(), _event_times(), rotations=8)
