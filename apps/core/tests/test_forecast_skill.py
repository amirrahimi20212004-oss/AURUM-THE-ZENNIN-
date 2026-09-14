"""Tests for paired baseline-superiority testing.

`compare_skill` is the function that decides whether a producer earned the
word "better". These tests pin the ways it could be made to say yes when it
should say no: unpaired windows, a producer graded against itself, a
duplicated window counted twice, a margin that is real but not significant,
and a significant margin in the wrong direction.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.forecast import (
    MIN_PAIRS_FOR_SKILL,
    SKILL_SIGNIFICANCE_Z,
    LossPair,
    SkillError,
    compare_skill,
    rank_by_skill,
)

ARGS = {
    "producer": "candidate/1.0",
    "baseline_id": "climatology/2.0",
    "instrument": "EUR/USD",
    "horizon": "5d",
    "metric": "log_loss",
}


def _pairs(
    n: int, *, producer: float, baseline: float, spread: float = 0.0
) -> list[LossPair]:
    """`n` paired windows. `spread` alternates the per-window difference so
    the deltas have variance without changing their mean."""
    out = []
    for i in range(n):
        wobble = spread if i % 2 == 0 else -spread
        out.append(
            LossPair(
                resolution_key=f"k{i}",
                producer_loss=Decimal(str(producer + wobble)),
                baseline_loss=Decimal(str(baseline)),
            )
        )
    return out


class TestRefusals:
    def test_a_producer_cannot_be_compared_against_itself(self) -> None:
        with pytest.raises(SkillError, match="against itself"):
            compare_skill(
                _pairs(50, producer=0.9, baseline=0.9),
                **{**ARGS, "baseline_id": ARGS["producer"]},
            )

    def test_duplicate_windows_are_refused(self) -> None:
        """The same window twice would be counted as independent evidence."""
        pairs = _pairs(40, producer=0.8, baseline=0.9)
        pairs.append(pairs[0])
        with pytest.raises(SkillError, match="not unique"):
            compare_skill(pairs, **ARGS)

    def test_no_windows_is_refused(self) -> None:
        with pytest.raises(SkillError, match="no paired windows"):
            compare_skill([], **ARGS)

    def test_overlap_below_one_is_refused(self) -> None:
        with pytest.raises(SkillError, match="overlap must be at least 1"):
            compare_skill(_pairs(40, producer=0.8, baseline=0.9), **ARGS, overlap=0)


class TestDirection:
    def test_lower_producer_loss_is_positive_skill(self) -> None:
        """Losses are lower-is-better, so the producer being better must
        come out positive. A sign error here would invert every verdict."""
        c = compare_skill(
            _pairs(400, producer=0.80, baseline=0.90, spread=0.02), **ARGS
        )
        assert c.mean_delta > 0
        assert c.skill_score > 0
        assert c.skill_z > 0

    def test_higher_producer_loss_is_negative_skill(self) -> None:
        c = compare_skill(
            _pairs(400, producer=0.95, baseline=0.90, spread=0.02), **ARGS
        )
        assert c.mean_delta < 0
        assert c.skill_score < 0
        assert not c.beats_baseline

    def test_a_significant_margin_in_the_wrong_direction_never_beats(self) -> None:
        """|z| is large, but the producer is worse. `beats_baseline` is a
        conjunction, not a significance test on its own."""
        c = compare_skill(
            _pairs(2000, producer=0.95, baseline=0.90, spread=0.01), **ARGS
        )
        assert abs(c.skill_z) > SKILL_SIGNIFICANCE_Z
        assert c.mean_delta < 0
        assert c.beats_baseline is False
        assert c.verdict == "NO_SKILL"


class TestSignificance:
    def test_a_real_margin_on_too_few_windows_is_insufficient(self) -> None:
        c = compare_skill(
            _pairs(MIN_PAIRS_FOR_SKILL - 1, producer=0.5, baseline=0.9, spread=0.01),
            **ARGS,
        )
        assert c.mean_delta > 0
        assert c.verdict == "INSUFFICIENT"

    def test_a_tiny_margin_against_large_variance_does_not_beat(self) -> None:
        c = compare_skill(
            _pairs(400, producer=0.8999, baseline=0.9, spread=0.5), **ARGS
        )
        assert c.mean_delta > 0
        assert abs(c.skill_z) < SKILL_SIGNIFICANCE_Z
        assert c.beats_baseline is False
        assert c.verdict == "NO_SKILL"

    def test_overlap_correction_shrinks_the_effective_sample_and_the_z(self) -> None:
        pairs = _pairs(500, producer=0.88, baseline=0.90, spread=0.05)
        independent = compare_skill(pairs, **ARGS, overlap=1)
        overlapped = compare_skill(pairs, **ARGS, overlap=5)
        assert independent.n == overlapped.n == 500
        assert overlapped.effective_n == 100
        assert independent.mean_delta == overlapped.mean_delta
        assert abs(overlapped.skill_z) < abs(independent.skill_z)

    def test_a_producer_cannot_gain_skill_by_forecasting_more_often(self) -> None:
        """Doubling the emission rate at a fixed horizon doubles both the
        window count and the overlap, so z is unchanged.

        The two z values are not bit-identical: the variance estimate
        carries a Bessel correction that divides by `n - 1`, and n differs.
        The invariant is that the *significance* does not grow — without
        the overlap correction the same data would report z larger by
        `sqrt(2)`, which is the whole failure this guards against.
        """
        coarse = compare_skill(
            _pairs(500, producer=0.895, baseline=0.90, spread=0.1), **ARGS, overlap=5
        )
        fine = compare_skill(
            _pairs(1000, producer=0.895, baseline=0.90, spread=0.1), **ARGS, overlap=10
        )
        assert coarse.effective_n == fine.effective_n == 100
        ratio = fine.skill_z / coarse.skill_z
        assert Decimal("0.99") < ratio < Decimal("1.01")

        uncorrected = compare_skill(
            _pairs(1000, producer=0.895, baseline=0.90, spread=0.1), **ARGS, overlap=5
        )
        assert uncorrected.skill_z > coarse.skill_z * Decimal(
            "1.3"
        ), "without the matching overlap the same edge would look more significant"


class TestMeasurements:
    def test_identical_losses_give_exactly_zero_skill(self) -> None:
        c = compare_skill(_pairs(200, producer=0.9, baseline=0.9), **ARGS)
        assert c.mean_delta == Decimal(0)
        assert c.skill_score == Decimal(0)
        assert c.skill_z == Decimal(0)
        assert not c.beats_baseline

    def test_skill_score_is_the_conventional_ratio(self) -> None:
        c = compare_skill(_pairs(200, producer=0.45, baseline=0.90), **ARGS)
        assert c.skill_score == Decimal("0.5")

    def test_ranking_is_on_significance_not_raw_margin(self) -> None:
        big_thin = compare_skill(
            _pairs(40, producer=0.5, baseline=0.9, spread=0.45),
            **{**ARGS, "producer": "thin"},
            overlap=5,
        )
        small_solid = compare_skill(
            _pairs(4000, producer=0.88, baseline=0.9, spread=0.02),
            **{**ARGS, "producer": "solid"},
            overlap=5,
        )
        ranked = rank_by_skill([big_thin, small_solid])
        assert ranked[0].producer == "solid"
        assert (
            ranked[0].mean_delta < ranked[1].mean_delta
        ), "the lower-ranked comparison has the larger raw margin"
