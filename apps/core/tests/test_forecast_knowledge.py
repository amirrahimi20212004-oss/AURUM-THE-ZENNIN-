"""Tests for the knowledge registry.

This module has already been wrong once in the way that matters most: it
labelled two noise cells `ACTIVE` because it computed significance on raw
counts of overlapping windows. The regression tests for that failure are in
`TestSignificanceGate`, and they pin the numbers actually observed on LSE
data rather than synthetic stand-ins, so the gate cannot be loosened
without a test naming the exact cells it would re-admit.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.forecast import (
    DECAY_TRIGGER,
    MIN_SAMPLE_FOR_STATUS,
    RECENT_WINDOW,
    SIGNIFICANCE_Z,
    ConditionOutcome,
    build_entry,
    rank_entries,
)


def _cell(
    n: int,
    entry_hits: int,
    baseline_hits: int,
    *,
    edge: Decimal = Decimal("0.6"),
    condition: str = "c",
    start: int = 0,
) -> list[ConditionOutcome]:
    """`n` outcomes in which the entry is right `entry_hits` times and the
    baseline `baseline_hits` times.

    Both are spread evenly through the sequence rather than front-loaded, so
    the recent window reflects the lifetime rate unless a test deliberately
    appends a different one. `went_up` alternates, and each forecast's
    direction is set to hit or miss as required — controlling the two hit
    rates independently, which a single shared `went_up` rate cannot do.

    `edge` is how far from 0.5 the entry's probability sits: it changes the
    calibration error without changing any hit.
    """
    out: list[ConditionOutcome] = []
    for i in range(n):
        entry_hit = ((i + 1) * entry_hits) // n > (i * entry_hits) // n
        base_hit = ((i + 1) * baseline_hits) // n > (i * baseline_hits) // n
        went_up = i % 2 == 0
        out.append(
            ConditionOutcome(
                condition=condition,
                instrument="EUR/USD",
                horizon="5d",
                predicted_up=edge if went_up == entry_hit else Decimal(1) - edge,
                baseline_up=(Decimal("0.6") if went_up == base_hit else Decimal("0.4")),
                went_up=went_up,
                sequence=start + i,
            )
        )
    return out


def _abstaining(n: int, *, start: int = 0) -> list[ConditionOutcome]:
    return [
        ConditionOutcome(
            condition="c",
            instrument="EUR/USD",
            horizon="5d",
            predicted_up=Decimal("0.5"),
            baseline_up=Decimal("0.6"),
            went_up=i % 2 == 0,
            sequence=start + i,
        )
        for i in range(n)
    ]


class TestInputValidation:
    def test_no_outcomes_raises(self) -> None:
        with pytest.raises(ValueError, match="no outcomes"):
            build_entry([])

    def test_mixed_conditions_raise(self) -> None:
        mixed = _cell(10, 5, 5, condition="a") + _cell(
            10, 5, 5, condition="b", start=10
        )
        with pytest.raises(ValueError, match="span several conditions"):
            build_entry(mixed)

    def test_overlap_below_one_raises(self) -> None:
        with pytest.raises(ValueError, match="overlap must be at least 1"):
            build_entry(_cell(40, 30, 20), overlap=0)


class TestStatus:
    def test_small_sample_is_insufficient_however_good_it_looks(self) -> None:
        entry = build_entry(
            _cell(MIN_SAMPLE_FOR_STATUS - 1, MIN_SAMPLE_FOR_STATUS - 1, 0)
        )
        assert entry.hit_rate == Decimal(1)
        assert entry.status == "INSUFFICIENT"

    def test_total_abstention_is_insufficient_not_dead(self) -> None:
        """A producer that expressed no view has not been refuted. Marking it
        DEAD would confuse silence with failure."""
        entry = build_entry(_abstaining(200))
        assert entry.abstention_rate == Decimal(1)
        assert entry.status == "INSUFFICIENT"

    def test_negative_lift_is_dead(self) -> None:
        entry = build_entry(_cell(400, 100, 200), overlap=1)
        assert entry.lifetime_lift < 0
        assert entry.status == "DEAD"

    def test_large_significant_lift_is_active(self) -> None:
        entry = build_entry(_cell(400, 340, 200), overlap=1)
        assert entry.lifetime_lift > 0
        assert entry.lift_z > SIGNIFICANCE_Z
        assert entry.status == "ACTIVE"

    def test_recent_collapse_marks_decaying(self) -> None:
        """Lifetime lift stays strong and significant; the most recent window
        cuts it to well under half."""
        entry = build_entry(
            _cell(600, 540, 300) + _cell(RECENT_WINDOW, 34, 30, start=600),
            overlap=1,
        )
        assert entry.recent_sample == RECENT_WINDOW
        assert entry.recent_lift is not None
        assert entry.recent_lift > 0
        assert entry.recent_lift < entry.lifetime_lift * DECAY_TRIGGER
        assert entry.status == "DECAYING"

    def test_recent_lift_gone_negative_is_dead_not_decaying(self) -> None:
        entry = build_entry(
            _cell(600, 560, 300) + _cell(RECENT_WINDOW, 0, 30, start=600),
            overlap=1,
        )
        assert entry.recent_lift is not None and entry.recent_lift < 0
        assert entry.status == "DEAD"


class TestSignificanceGate:
    """Regression tests for the failure that produced this gate."""

    def test_overlap_correction_shrinks_the_effective_sample(self) -> None:
        raw = _cell(3493, 1800, 1746)
        independent = build_entry(raw, overlap=1)
        overlapped = build_entry(raw, overlap=5)
        assert independent.sample_size == overlapped.sample_size == 3493
        assert overlapped.effective_sample == 3493 // 5
        assert independent.lifetime_lift == overlapped.lifetime_lift
        assert abs(overlapped.lift_z) < abs(independent.lift_z)

    def test_the_gbp_usd_persistence_cell_is_dead(self) -> None:
        """Observed on LSE data: n=3493, lift +0.0106 -> z=0.56 at 5-day
        overlap. The registry called this ACTIVE before the gate existed."""
        entry = build_entry(_cell(3493, 1783, 1746), overlap=5)
        assert entry.lifetime_lift > 0, "the lift really is positive"
        assert round(entry.lifetime_lift, 4) == Decimal("0.0106")
        assert abs(entry.lift_z) < SIGNIFICANCE_Z
        assert entry.status == "DEAD"

    def test_the_gbp_usd_regime_cell_is_dead(self) -> None:
        """Observed: n=2158, lift +0.0329 -> z=1.37 at 5-day overlap. The
        largest lift the platform has produced, and still noise."""
        entry = build_entry(_cell(2158, 1150, 1079), overlap=5)
        assert round(entry.lifetime_lift, 4) == Decimal("0.0329")
        assert abs(entry.lift_z) < SIGNIFICANCE_Z
        assert entry.status == "DEAD"

    def test_the_same_lift_survives_on_a_large_enough_independent_sample(
        self,
    ) -> None:
        """The gate rejects weak evidence, not small effects. The very same
        0.0329 lift becomes ACTIVE once enough independent observations
        support it — which is why the gate is on z and not on lift."""
        entry = build_entry(_cell(40_000, 21_316, 20_000), overlap=5)
        assert round(entry.lifetime_lift, 4) == Decimal("0.0329")
        assert entry.lift_z > SIGNIFICANCE_Z
        assert entry.status == "ACTIVE"

    def test_a_forecaster_cannot_reach_active_by_emitting_more_often(self) -> None:
        """Doubling the emission rate at a fixed horizon doubles the raw count
        and the overlap together, so z is unchanged. Without this, any dead
        cell could be resurrected by sampling more finely."""
        coarse = build_entry(_cell(1000, 515, 500), overlap=5)
        fine = build_entry(_cell(2000, 1030, 1000), overlap=10)
        assert coarse.sample_size * 2 == fine.sample_size
        assert coarse.effective_sample == fine.effective_sample
        assert coarse.lift_z == fine.lift_z
        assert coarse.status == fine.status == "DEAD"


class TestMeasurements:
    def test_abstentions_are_reported_not_netted_out(self) -> None:
        entry = build_entry(_cell(100, 60, 50) + _abstaining(100, start=100), overlap=1)
        assert entry.abstention_rate == Decimal("0.5")
        assert entry.sample_size == 200

    def test_calibration_error_is_zero_for_a_perfect_forecaster(self) -> None:
        entry = build_entry(_cell(50, 50, 25, edge=Decimal(1)), overlap=1)
        assert entry.mean_abs_calibration_error == Decimal(0)

    def test_calibration_error_is_one_for_a_perfectly_wrong_forecaster(self) -> None:
        entry = build_entry(_cell(50, 0, 25, edge=Decimal(1)), overlap=1)
        assert entry.mean_abs_calibration_error == Decimal(1)

    def test_recent_window_is_absent_below_its_length(self) -> None:
        entry = build_entry(_cell(RECENT_WINDOW - 1, 40, 30), overlap=1)
        assert entry.recent_lift is None
        assert entry.recent_sample == 0

    def test_entries_are_reproducible_from_the_same_records(self) -> None:
        outcomes = _cell(500, 300, 250)
        assert build_entry(outcomes, overlap=5) == build_entry(
            list(reversed(outcomes)), overlap=5
        )


class TestRanking:
    def test_ranking_is_on_significance_not_raw_lift(self) -> None:
        """A huge lift on a handful of observations must not outrank a modest
        lift on a large one."""
        ranked = rank_entries(
            [
                build_entry(_cell(40, 40, 20, condition="lucky"), overlap=5),
                build_entry(
                    _cell(40_000, 21_000, 20_000, condition="solid"), overlap=5
                ),
            ]
        )
        assert (
            ranked[0].lifetime_lift < ranked[1].lifetime_lift
        ), "the lower-ranked entry has the larger raw lift"
        assert [e.condition for e in ranked] == ["solid", "lucky"]

    def test_calibration_breaks_ties_on_z_and_effective_sample(self) -> None:
        """Identical hit records, different sharpness. The better-calibrated
        entry wins."""
        sharp = build_entry(
            _cell(1000, 600, 500, edge=Decimal("0.9"), condition="sharp"), overlap=5
        )
        vague = build_entry(
            _cell(1000, 600, 500, edge=Decimal("0.6"), condition="vague"), overlap=5
        )
        assert sharp.lift_z == vague.lift_z
        assert sharp.effective_sample == vague.effective_sample
        assert sharp.mean_abs_calibration_error < vague.mean_abs_calibration_error
        assert [e.condition for e in rank_entries([vague, sharp])] == ["sharp", "vague"]


class TestBaselineGate:
    """The platform's rule is beat the baseline AND pass significance.

    These pin the second half, added after the M102 battery produced two
    cells whose hit-rate lift was large and significant while their whole
    distribution scored *worse* than the baseline they were supposed to
    beat. A registry that reports those as ACTIVE is reporting half a rule.
    """

    def test_a_significant_lift_is_dead_if_the_baseline_was_not_beaten(self) -> None:
        outcomes = _cell(4000, 2400, 2000)
        without = build_entry(outcomes, overlap=5)
        assert without.lift_z > SIGNIFICANCE_Z
        assert without.status == "ACTIVE", "the lift alone would pass"

        with_gate = build_entry(outcomes, overlap=5, baseline_beaten=False)
        assert with_gate.lift_z == without.lift_z, "the measurement is unchanged"
        assert with_gate.status == "DEAD", "the verdict is not"
        assert with_gate.baseline_beaten is False

    def test_beating_the_baseline_does_not_rescue_an_insignificant_lift(self) -> None:
        """The gate only ever subtracts. A producer that beat its baseline
        on the proper score but shows no significant directional lift is
        still not ACTIVE on the lift measure."""
        entry = build_entry(_cell(3493, 1783, 1746), overlap=5, baseline_beaten=True)
        assert abs(entry.lift_z) < SIGNIFICANCE_Z
        assert entry.status == "DEAD"

    def test_no_comparison_supplied_leaves_the_verdict_on_lift_alone(self) -> None:
        entry = build_entry(_cell(4000, 2400, 2000), overlap=5)
        assert entry.baseline_beaten is None
        assert entry.status == "ACTIVE"

    def test_the_gbp_usd_1d_volatility_expansion_cell_is_dead(self) -> None:
        """Observed in the M102 battery: lift +0.0751 at z=6.20, and a
        paired log-loss skill_z of only 1.52 against climatology. The
        directional hit rate flattered a producer the proper score refused."""
        n = 3600
        hits = int(n * (Decimal("0.5") + Decimal("0.0751") / 2))
        entry = build_entry(_cell(n, hits, n // 2), overlap=1, baseline_beaten=False)
        assert entry.lift_z > SIGNIFICANCE_Z, "the lift really is significant"
        assert entry.status == "DEAD"
