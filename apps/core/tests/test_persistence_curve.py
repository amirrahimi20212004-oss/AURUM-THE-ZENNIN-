"""Tests for the persistence curve and its status boundaries.

The curve is a ratio to a measured denominator, so the tests that carry
weight are the ones where the denominator is not trustworthy: a cell whose
reference horizon never beat its null has nothing to persist, and every
ratio on its curve is a ratio to noise. That case must come back DEAD with
no half-life rather than a smooth decay that happens to mean nothing.

The four statuses are decided entirely by which horizons beat their own
nulls, so each has a test that pins it to the nulls and not to a threshold.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.persistence import (
    PERSISTENCE_HORIZONS,
    MeasuredHorizon,
    PersistenceError,
    build_persistence_curve,
)

HORIZONS = [minutes for _label, minutes in PERSISTENCE_HORIZONS]


def _cell(excess_ratios: list[str], ps: list[str], *, n: int = 80, controls: int = 66):
    horizons = [
        MeasuredHorizon(
            horizon_minutes=minutes,
            excess_ratio=Decimal(ratio),
            empirical_p=Decimal(p),
            n=n,
        )
        for minutes, ratio, p in zip(HORIZONS, excess_ratios, ps, strict=True)
    ]
    return build_persistence_curve(
        horizons,
        cell="probe",
        source="s",
        instrument="EUR/USD",
        control_days=controls,
    )


DECAYING_RATIOS = ["4.0", "2.5", "1.8", "1.4", "1.2", "1.02", "0.99"]
DECAYING_PS = ["0.01", "0.01", "0.02", "0.04", "0.30", "0.60", "0.80"]


def test_persistence_is_one_at_the_reference_horizon() -> None:
    curve = _cell(DECAYING_RATIOS, DECAYING_PS)
    first = curve.point(1)
    assert first is not None
    assert first.persistence == Decimal(1)
    assert curve.reference_excess == Decimal("3.0")


def test_a_curve_with_no_established_reaction_is_dead() -> None:
    """**The test the module exists for.**

    The shape is a textbook decay — 4.0 falling smoothly to 1.0 — but the
    reference horizon never beat its null, so the 4.0 is noise and every
    ratio to it is a ratio to noise. Reporting a half-life here would be
    inventing a decay rate for a reaction that was never established.
    """
    curve = _cell(DECAYING_RATIOS, ["0.40", *DECAYING_PS[1:]])
    assert curve.status == "DEAD"
    assert curve.half_life_minutes is None
    assert all(p.persistence == Decimal(0) for p in curve.points)
    assert "ratio to noise" in curve.notes


def test_a_dead_reference_with_live_later_horizons_is_named_as_delayed() -> None:
    """A reaction that starts late is not an absent reaction.

    The four statuses the brief specifies cannot express it, so rather than
    invent a fifth the case is named explicitly — and
    `last_significant_minutes` keeps reporting the truth, because a DEAD
    record whose later horizons beat their nulls is the most interesting
    thing this curve can produce, not the least.
    """
    curve = _cell(DECAYING_RATIOS, ["0.40", *DECAYING_PS[1:]])
    assert curve.status == "DEAD"
    assert "DELAYED REACTION" in curve.notes
    assert curve.last_significant_minutes == 30


def test_a_dead_reference_with_nothing_later_is_simply_dead() -> None:
    curve = _cell(DECAYING_RATIOS, ["0.40", "0.5", "0.6", "0.7", "0.8", "0.9", "0.95"])
    assert curve.status == "DEAD"
    assert "DELAYED REACTION" not in curve.notes
    assert curve.last_significant_minutes is None


def test_a_reaction_significant_only_at_the_reference_is_absorbed() -> None:
    curve = _cell(
        DECAYING_RATIOS, ["0.01", "0.30", "0.40", "0.50", "0.60", "0.70", "0.80"]
    )
    assert curve.status == "ABSORBED"
    assert curve.last_significant_minutes == 1
    assert "before the reaction could be observed" in curve.notes


def test_a_reaction_significant_at_the_longest_horizon_is_persisting() -> None:
    curve = _cell(
        ["4.0", "3.5", "3.2", "3.0", "2.8", "2.6", "2.4"],
        ["0.01", "0.01", "0.01", "0.01", "0.01", "0.01", "0.02"],
    )
    assert curve.status == "PERSISTING"
    assert curve.last_significant_minutes == 1440


def test_a_reaction_that_fades_before_the_end_is_decaying() -> None:
    curve = _cell(DECAYING_RATIOS, DECAYING_PS)
    assert curve.status == "DECAYING"
    assert curve.last_significant_minutes == 30


def test_the_half_life_is_read_off_the_points_not_fitted() -> None:
    """Reference excess 3.0, so half is 1.5. Excess runs 3.0, 1.5 at 5m."""
    curve = _cell(["4.0", "2.5", "1.8", "1.4", "1.2", "1.02", "0.99"], DECAYING_PS)
    # excess: 3.0, 1.5, 0.8, 0.4 ... persistence: 1.0, 0.5, 0.267, 0.133
    assert curve.half_life_minutes == Decimal(5)


def test_a_curve_that_never_halves_reports_no_half_life() -> None:
    curve = _cell(
        ["4.0", "3.9", "3.8", "3.7", "3.6", "3.5", "3.4"],
        ["0.01", "0.01", "0.01", "0.01", "0.01", "0.01", "0.01"],
    )
    assert curve.status == "PERSISTING"
    assert curve.half_life_minutes is None


def test_negative_persistence_is_recorded_not_clipped() -> None:
    """A market quieter than an ordinary window after an event is a
    measurement, and flooring it at zero would hide it."""
    curve = _cell(["4.0", "2.0", "1.0", "0.7", "0.8", "0.9", "0.95"], DECAYING_PS)
    quiet = curve.point(30)
    assert quiet is not None
    assert quiet.persistence < 0


def test_the_p_floor_is_carried_so_reachability_can_be_judged() -> None:
    curve = _cell(DECAYING_RATIOS, DECAYING_PS, controls=66)
    assert curve.control_days == 66
    assert curve.p_floor == Decimal(1) / Decimal(67)


def test_one_horizon_is_a_reaction_not_a_curve() -> None:
    single = [
        MeasuredHorizon(
            horizon_minutes=1,
            excess_ratio=Decimal("4.0"),
            empirical_p=Decimal("0.01"),
            n=80,
        )
    ]
    with pytest.raises(PersistenceError, match="at least two horizons"):
        build_persistence_curve(
            single, cell="c", source="s", instrument="i", control_days=66
        )


def test_a_horizon_needs_a_null() -> None:
    with pytest.raises(PersistenceError, match=r"outside \[0, 1\]"):
        MeasuredHorizon(
            horizon_minutes=1,
            excess_ratio=Decimal("4.0"),
            empirical_p=Decimal("1.4"),
            n=80,
        )


def test_a_non_positive_horizon_is_refused() -> None:
    with pytest.raises(PersistenceError, match="must be positive"):
        MeasuredHorizon(
            horizon_minutes=0,
            excess_ratio=Decimal("4.0"),
            empirical_p=Decimal("0.01"),
            n=80,
        )


def test_duplicate_horizons_are_refused() -> None:
    doubled = [
        MeasuredHorizon(
            horizon_minutes=1,
            excess_ratio=Decimal("4.0"),
            empirical_p=Decimal("0.01"),
            n=80,
        ),
        MeasuredHorizon(
            horizon_minutes=1,
            excess_ratio=Decimal("2.0"),
            empirical_p=Decimal("0.01"),
            n=80,
        ),
    ]
    with pytest.raises(PersistenceError, match="duplicate horizons"):
        build_persistence_curve(
            doubled, cell="c", source="s", instrument="i", control_days=66
        )
