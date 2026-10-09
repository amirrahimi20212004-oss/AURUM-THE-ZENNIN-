"""Tests for the information and recoverability engines.

Both engines exist to survive one specific failure: an estimator that is
biased in the flattering direction. Estimated mutual information is never
zero on a finite sample, and conditional entropy collapses toward zero as
the conditioning set grows. A naive implementation of either would declare
every feature a discovery, and a naive implementation of the second would
declare every feature SYNTHETIC and stop the programme.

The tests that matter are therefore the ones using **independent** series:
the raw statistic must be positive (it always is), and the verdict must
still be negative.
"""

from __future__ import annotations

import random
from decimal import Decimal

import pytest

from aurum_core.feature import (
    MIN_SAMPLE,
    SYNTHETIC_THRESHOLD,
    InformationValueError,
    assess_information_value,
    assess_recoverability,
    conditional_entropy,
    entropy,
    mutual_information,
    quantile_bins,
)

SEED = 20260915


def _noise(n: int, *, seed: int = SEED) -> list[Decimal]:
    rng = random.Random(seed)
    return [Decimal(str(round(rng.gauss(0, 1), 6))) for _ in range(n)]


def _walk(n: int, *, seed: int = SEED) -> list[Decimal]:
    """An autocorrelated series — what real financial data looks like."""
    rng = random.Random(seed)
    out, level = [], 0.0
    for _ in range(n):
        level = 0.97 * level + rng.gauss(0, 1)
        out.append(Decimal(str(round(level, 6))))
    return out


class TestEntropy:
    def test_a_constant_series_has_zero_entropy(self) -> None:
        assert entropy([1] * 50) == Decimal(0)

    def test_a_uniform_binary_series_has_one_bit(self) -> None:
        assert abs(entropy([0, 1] * 50) - Decimal(1)) < Decimal("1e-9")

    def test_conditioning_on_itself_removes_all_uncertainty(self) -> None:
        labels = [0, 1, 2, 3] * 25
        assert conditional_entropy(labels, labels) < Decimal("1e-9")

    def test_mutual_information_with_itself_is_its_entropy(self) -> None:
        labels = [0, 1, 2, 3] * 25
        assert abs(mutual_information(labels, labels) - entropy(labels)) < Decimal(
            "1e-9"
        )

    def test_misaligned_series_are_refused(self) -> None:
        with pytest.raises(InformationValueError, match="lengths differ"):
            conditional_entropy([0, 1, 2], [0, 1])


class TestQuantileBins:
    def test_bins_are_equal_frequency(self) -> None:
        values = [Decimal(i) for i in range(100)]
        counts: dict[int, int] = {}
        for b in quantile_bins(values, bins=5):
            counts[b] = counts.get(b, 0) + 1
        assert set(counts.values()) == {20}

    def test_a_constant_series_collapses_to_one_bin(self) -> None:
        """Heavy ties give fewer occupied bins, which shows up honestly as
        lower entropy rather than as spurious structure."""
        assert len(set(quantile_bins([Decimal(7)] * 50))) == 1

    def test_fewer_than_two_bins_is_refused(self) -> None:
        with pytest.raises(InformationValueError, match="at least 2"):
            quantile_bins([Decimal(1)], bins=1)


class TestInformationValueAgainstItsNull:
    def test_raw_mutual_information_is_positive_even_for_independent_series(
        self,
    ) -> None:
        """The bias this whole module is built around. If this test ever
        fails, the estimator changed and the nulls must be re-examined."""
        a, b = _noise(500, seed=1), _noise(500, seed=2)
        assert mutual_information(quantile_bins(a), quantile_bins(b)) > 0

    def test_independent_series_are_not_reported_informative(self) -> None:
        a, b = _noise(500, seed=1), _noise(500, seed=2)
        report = assess_information_value(
            a, b, source="test", feature_id="ft1_x", rotations=200
        )
        assert report.mutual_information > 0, "the raw estimate is biased up"
        assert not report.is_informative, "but the verdict must be negative"
        assert report.confidence == "NOT_SUPPORTED"

    def test_a_copy_of_the_target_is_reported_informative(self) -> None:
        target = _walk(500)
        report = assess_information_value(
            target, target, source="test", feature_id="ft1_x", rotations=200
        )
        assert report.is_informative
        assert report.novelty > 0
        assert report.empirical_p <= Decimal("0.05")

    def test_the_null_median_is_where_the_bias_sits(self) -> None:
        a, b = _noise(400, seed=3), _noise(400, seed=4)
        report = assess_information_value(
            a, b, source="test", feature_id="ft1_x", rotations=200
        )
        assert report.null_median > 0
        assert abs(report.mutual_information - report.null_median) < report.null_median

    def test_overlap_shrinks_the_effective_sample(self) -> None:
        a, b = _noise(500, seed=5), _noise(500, seed=6)
        one = assess_information_value(a, b, source="t", feature_id="f", rotations=50)
        five = assess_information_value(
            a, b, source="t", feature_id="f", rotations=50, overlap=5
        )
        assert one.effective_sample_size == 500
        assert five.effective_sample_size == 100

    def test_too_few_observations_is_refused(self) -> None:
        with pytest.raises(InformationValueError, match="MIN_SAMPLE"):
            assess_information_value(
                _noise(MIN_SAMPLE - 1),
                _noise(MIN_SAMPLE - 1),
                source="t",
                feature_id="f",
            )

    def test_too_few_rotations_is_refused(self) -> None:
        """Below 20 rotations an empirical p of 0.05 is not expressible."""
        with pytest.raises(InformationValueError, match="at least 20 rotations"):
            assess_information_value(
                _noise(200), _noise(200), source="t", feature_id="f", rotations=5
            )

    def test_misaligned_feature_and_target_are_refused(self) -> None:
        with pytest.raises(InformationValueError, match="misaligned"):
            assess_information_value(
                _noise(200), _noise(199), source="t", feature_id="f"
            )


class TestRecoverability:
    def test_a_pure_price_transform_is_synthetic(self) -> None:
        price = _walk(600)
        derived = [p * Decimal(3) + Decimal(1) for p in price]
        report = assess_recoverability(
            derived, {"ret_1d": price}, feature_id="ft1_x", rotations=200
        )
        assert report.verdict == "SYNTHETIC"
        assert report.excess >= SYNTHETIC_THRESHOLD

    def test_an_independent_series_is_novel(self) -> None:
        report = assess_recoverability(
            _walk(600, seed=11),
            {"ret_1d": _walk(600, seed=12)},
            feature_id="ft1_x",
            rotations=200,
        )
        assert report.verdict == "NOVEL"
        assert report.empirical_p > Decimal("0.05")

    def test_many_predictors_do_not_make_an_independent_feature_synthetic(
        self,
    ) -> None:
        """The dimensionality trap. Jointly binning several predictors
        collapses conditional entropy whether or not price explains
        anything; the null carries the same bias and cancels it."""
        feature = _walk(600, seed=21)
        predictors = {f"p{i}": _walk(600, seed=30 + i) for i in range(3)}
        report = assess_recoverability(
            feature, predictors, feature_id="ft1_x", rotations=200
        )
        assert report.price_explains_feature > Decimal(
            "0.3"
        ), "the raw reconstruction is inflated by sparsity"
        assert report.verdict == "NOVEL", "but the verdict is not fooled"
        assert report.joint_cells > 50

    def test_no_predictors_is_refused(self) -> None:
        """With none, every feature would be trivially NOVEL."""
        with pytest.raises(InformationValueError, match="at least one price predictor"):
            assess_recoverability(_walk(200), {}, feature_id="ft1_x")

    def test_a_constant_feature_is_unknown(self) -> None:
        report = assess_recoverability(
            [Decimal(1)] * 300, {"ret_1d": _walk(300)}, feature_id="ft1_x", rotations=50
        )
        assert report.verdict == "UNKNOWN"
        assert "no entropy" in report.reason

    def test_misaligned_predictors_are_refused(self) -> None:
        with pytest.raises(InformationValueError, match="different lengths"):
            assess_recoverability(
                _walk(300),
                {"a": _walk(300), "b": _walk(299)},
                feature_id="ft1_x",
                rotations=50,
            )
