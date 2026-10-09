"""Tests for the significance apparatus.

This module exists to stop a search from lying, so its tests are mostly
attempts to make it lie: combine correlated evidence as though it were
independent, judge a family by its winners, or read a p-value without the
family size that makes it interpretable.

`TestStouffer` carries the regression for a real defect. The first version
of `stouffer_z` took a flat list of z-scores and an `independent_groups`
count, summed every z and divided by the square root of the group count —
inflating the result by exactly `len(zs) / groups`. On nine cells in three
instruments that is a factor of three, and on the first M104 run it turned
per-cell z-scores near -3 into a combined -22.6 and promoted six drivers to
SUPPORTED. Two survived once it was fixed.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.causal_discovery import (
    DEFAULT_ALPHA,
    SignificanceError,
    assess_family,
    bonferroni_alpha,
    normal_cdf,
    stouffer_z,
    two_sided_p,
)


class TestNormalCdf:
    def test_zero_is_a_half(self) -> None:
        assert abs(normal_cdf(Decimal(0)) - Decimal("0.5")) < Decimal("1e-9")

    def test_symmetry(self) -> None:
        for z in ("0.5", "1.0", "1.96", "3.0"):
            lo = normal_cdf(Decimal(f"-{z}"))
            hi = normal_cdf(Decimal(z))
            assert abs((lo + hi) - Decimal(1)) < Decimal("1e-9")

    def test_known_landmarks(self) -> None:
        """Textbook values, so a broken erf cannot pass silently."""
        assert abs(normal_cdf(Decimal("1.959964")) - Decimal("0.975")) < Decimal("1e-6")
        assert abs(normal_cdf(Decimal("1")) - Decimal("0.841345")) < Decimal("1e-6")

    def test_monotonic(self) -> None:
        values = [normal_cdf(Decimal(str(z / 4))) for z in range(-12, 13)]
        assert values == sorted(values)


class TestTwoSidedP:
    def test_the_conventional_threshold(self) -> None:
        assert abs(two_sided_p(Decimal("1.959964")) - Decimal("0.05")) < Decimal("1e-6")

    def test_zero_z_is_certainty_of_nothing(self) -> None:
        assert abs(two_sided_p(Decimal(0)) - Decimal(1)) < Decimal("1e-9")

    def test_sign_is_discarded(self) -> None:
        """Two-sided throughout: a driver preceding losses is as much a
        finding as one preceding gains, and direction travels on the z."""
        assert two_sided_p(Decimal("-2.5")) == two_sided_p(Decimal("2.5"))


class TestStouffer:
    def test_correlated_cells_within_a_group_are_averaged_not_summed(self) -> None:
        """The regression test for the 3x inflation defect."""
        groups = {inst: [Decimal(-3)] * 3 for inst in ("a", "b", "c")}
        combined = stouffer_z(groups)
        expected = Decimal(-9) / Decimal(str(3**0.5))
        assert abs(combined - expected) < Decimal("1e-6")
        assert abs(combined) < Decimal(6), "a 3x inflation would give ~15.6"

    def test_one_cell_per_group_is_plain_stouffer(self) -> None:
        combined = stouffer_z({"a": [Decimal(2)], "b": [Decimal(2)], "c": [Decimal(2)]})
        assert abs(combined - Decimal(6) / Decimal(str(3**0.5))) < Decimal("1e-6")

    def test_adding_horizons_to_one_instrument_does_not_raise_significance(
        self,
    ) -> None:
        """The decisive property. Looking at the same instrument through more
        horizons is not more evidence, and must not read as more."""
        one = stouffer_z({"eurusd": [Decimal(-3)]})
        three = stouffer_z({"eurusd": [Decimal(-3), Decimal(-3), Decimal(-3)]})
        assert one == three

    def test_more_instruments_does_raise_significance(self) -> None:
        one = stouffer_z({"a": [Decimal(2)]})
        four = stouffer_z({k: [Decimal(2)] for k in "abcd"})
        assert abs(four) > abs(one)

    def test_an_empty_group_is_refused(self) -> None:
        """An empty group would shrink the divisor and inflate the result."""
        with pytest.raises(SignificanceError, match="no z-scores"):
            stouffer_z({"a": [Decimal(1)], "b": []})

    def test_no_groups_is_refused(self) -> None:
        with pytest.raises(SignificanceError, match="empty set"):
            stouffer_z({})


class TestBonferroni:
    def test_alpha_is_divided_by_the_family(self) -> None:
        assert bonferroni_alpha(alpha=Decimal("0.05"), family_size=52) == Decimal(
            "0.05"
        ) / Decimal(52)

    def test_a_single_test_is_not_adjusted_against_itself(self) -> None:
        assert bonferroni_alpha(alpha=Decimal("0.05"), family_size=1) == Decimal("0.05")

    def test_family_size_is_clamped_at_one(self) -> None:
        assert bonferroni_alpha(alpha=Decimal("0.05"), family_size=0) == Decimal("0.05")

    def test_an_impossible_alpha_is_refused(self) -> None:
        with pytest.raises(SignificanceError, match="must lie in"):
            bonferroni_alpha(alpha=Decimal(0), family_size=10)


class TestAssessFamily:
    def test_a_lone_strong_result_survives_both(self) -> None:
        verdict = assess_family(
            {"real": Decimal("0.0001"), **{f"n{i}": Decimal("0.7") for i in range(10)}}
        )
        assert "real" in verdict.survives_bonferroni
        assert "real" in verdict.survives_bh

    def test_a_marginal_result_in_a_large_family_survives_neither(self) -> None:
        """z = 2.44 in a family of 84 — M102's 'winner', judged properly."""
        family = {f"n{i}": Decimal("0.6") for i in range(83)}
        family["m102_winner"] = two_sided_p(Decimal("2.44"))
        verdict = assess_family(family)
        assert "m102_winner" not in verdict.survives_bonferroni
        assert "m102_winner" not in verdict.survives_bh

    def test_bh_is_looser_than_bonferroni(self) -> None:
        family = {f"d{i}": Decimal("0.004") for i in range(20)}
        verdict = assess_family(family)
        assert len(verdict.survives_bh) >= len(verdict.survives_bonferroni)
        assert set(verdict.survives_bonferroni) <= set(verdict.survives_bh)

    def test_expected_false_positives_is_reported(self) -> None:
        verdict = assess_family({f"d{i}": Decimal("0.5") for i in range(84)})
        assert verdict.expected_false_positives == Decimal(84) * DEFAULT_ALPHA

    def test_shrinking_the_family_loosens_every_threshold(self) -> None:
        """Reporting only the promising tests is the easiest way to fabricate
        a discovery, and it is undetectable from the output — so the
        behaviour is pinned here instead."""
        honest = assess_family(
            {"a": Decimal("0.004"), **{f"n{i}": Decimal("0.9") for i in range(30)}}
        )
        cherry_picked = assess_family({"a": Decimal("0.004")})
        assert "a" not in honest.survives_bonferroni
        assert "a" in cherry_picked.survives_bonferroni

    def test_an_out_of_range_p_is_refused(self) -> None:
        with pytest.raises(SignificanceError, match="outside"):
            assess_family({"a": Decimal("1.5")})

    def test_an_empty_family_is_refused(self) -> None:
        with pytest.raises(SignificanceError, match="empty family"):
            assess_family({})
