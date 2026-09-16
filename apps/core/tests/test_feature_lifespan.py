"""Tests for feature evolution — birth, death, half-life and decay rate.

The module exists because every other gate in the platform answers "did
this work over the window tested" and none of them answers "does it still
work". So the tests that matter are the ones where a feature that passed
everything once must now be pronounced dead, and the one where a single
quiet period must *not* kill a feature that recovers.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.feature import (
    CONSECUTIVE_DEAD_PERIODS,
    FeatureError,
    FeaturePeriodScore,
    build_lifespan,
)

START = datetime(2022, 1, 1, tzinfo=UTC)
QUARTER = timedelta(days=91)


def _periods(
    values: list[str], ps: list[str], *, n: int = 500
) -> list[FeaturePeriodScore]:
    out: list[FeaturePeriodScore] = []
    for index, (value, p) in enumerate(zip(values, ps, strict=True)):
        start = START + QUARTER * index
        out.append(
            FeaturePeriodScore(
                period_start=start,
                period_end=start + QUARTER - timedelta(days=1),
                value=Decimal(value),
                empirical_p=Decimal(p),
                n=n,
            )
        )
    return out


def test_a_feature_that_stops_working_is_pronounced_dead() -> None:
    """The case the whole module exists for.

    Two years of a real, significant effect, then a year of nothing. Every
    gate in `governance` would still pass on the full window, because the
    window that proved the feature never moves.
    """
    scores = _periods(
        ["0.40", "0.38", "0.35", "0.30", "0.05", "0.02"],
        ["0.001", "0.002", "0.004", "0.01", "0.42", "0.71"],
    )
    life = build_lifespan("ft1_fading", scores)

    assert not life.is_alive
    assert life.death_date == START + QUARTER * 4
    assert life.birth_date == START
    assert life.periods_alive == 4
    assert life.periods_measured == 6
    assert "dead" in life.notes


def test_one_quiet_period_does_not_kill_a_feature_that_recovers() -> None:
    scores = _periods(
        ["0.40", "0.38", "0.10", "0.36", "0.35"],
        ["0.001", "0.002", "0.30", "0.004", "0.003"],
    )
    life = build_lifespan("ft1_dip", scores)
    assert life.is_alive
    assert life.death_date is None
    assert life.periods_alive == 4


def test_a_trailing_run_shorter_than_the_threshold_does_not_kill() -> None:
    scores = _periods(
        ["0.40", "0.38", "0.36", "0.10"],
        ["0.001", "0.002", "0.004", "0.30"],
    )
    life = build_lifespan("ft1_wobble", scores)
    assert CONSECUTIVE_DEAD_PERIODS == 2
    assert life.is_alive
    assert life.death_date is None


def test_half_life_is_read_off_the_periods_not_fitted() -> None:
    """Peak 0.40, halving to 0.20 between periods 2 and 3.

    Linear interpolation between the two bracketing periods: from 0.30 down
    to 0.10 is a span of 0.20, and the target 0.20 sits exactly halfway, so
    the crossing is 2.5 periods after the peak.
    """
    scores = _periods(
        ["0.40", "0.30", "0.10", "0.05"],
        ["0.001", "0.002", "0.01", "0.02"],
    )
    life = build_lifespan("ft1_halving", scores)
    assert life.peak_value == Decimal("0.40")
    assert life.half_life_periods == Decimal("1.5")
    assert life.half_life_days is not None


def test_a_feature_that_never_halves_reports_no_half_life() -> None:
    """`None` means "not within the measured history", which is a different
    claim from a long half-life."""
    scores = _periods(
        ["0.40", "0.39", "0.38", "0.37"],
        ["0.001", "0.002", "0.003", "0.004"],
    )
    life = build_lifespan("ft1_durable", scores)
    assert life.half_life_periods is None
    assert life.is_alive


def test_decay_rate_is_negative_while_fading_and_positive_while_growing() -> None:
    fading = build_lifespan(
        "ft1_down",
        _periods(["0.40", "0.20", "0.10"], ["0.001", "0.002", "0.003"]),
    )
    growing = build_lifespan(
        "ft1_up",
        _periods(["0.10", "0.20", "0.40"], ["0.003", "0.002", "0.001"]),
    )
    assert fading.decay_rate_per_period is not None
    assert growing.decay_rate_per_period is not None
    assert fading.decay_rate_per_period < 0
    assert growing.decay_rate_per_period > 0
    # A constant halving each period is a log ratio of ln(0.5).
    assert abs(fading.decay_rate_per_period - Decimal("-0.6931")) < Decimal("0.001")


def test_a_feature_that_never_passed_its_null_was_never_alive() -> None:
    scores = _periods(["0.01", "0.02", "0.01"], ["0.60", "0.55", "0.80"])
    life = build_lifespan("ft1_stillborn", scores)
    assert not life.is_alive
    assert life.periods_alive == 0
    assert life.death_date is None, "it cannot have died; it was never alive"
    assert "never alive" in life.notes


def test_one_period_cannot_show_decay() -> None:
    with pytest.raises(FeatureError, match="at least two measured periods"):
        build_lifespan("ft1_single", _periods(["0.40"], ["0.001"]))


def test_overlapping_periods_are_refused() -> None:
    """Overlapping windows double-count observations and flatten decay."""
    scores = _periods(["0.40", "0.30"], ["0.001", "0.002"])
    overlapping = [
        scores[0],
        FeaturePeriodScore(
            period_start=scores[0].period_start + timedelta(days=10),
            period_end=scores[1].period_end,
            value=Decimal("0.30"),
            empirical_p=Decimal("0.002"),
            n=500,
        ),
    ]
    with pytest.raises(FeatureError, match="periods overlap"):
        build_lifespan("ft1_overlap", overlapping)


def test_a_period_needs_a_null() -> None:
    with pytest.raises(FeatureError, match=r"outside \[0, 1\]"):
        FeaturePeriodScore(
            period_start=START,
            period_end=START + QUARTER,
            value=Decimal("0.4"),
            empirical_p=Decimal("1.4"),
            n=100,
        )


def test_a_period_cannot_end_before_it_starts() -> None:
    with pytest.raises(FeatureError, match="before it starts"):
        FeaturePeriodScore(
            period_start=START + QUARTER,
            period_end=START,
            value=Decimal("0.4"),
            empirical_p=Decimal("0.01"),
            n=100,
        )
