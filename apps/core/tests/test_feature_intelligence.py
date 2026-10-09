"""Tests for the feature gates, Shapley attribution and reliability ranking.

Phase 9 says a feature cannot become ACTIVE unless it passes five gates,
with no exceptions. These tests are the "no exceptions" part: each gate is
checked in isolation, and a feature failing any one of them is refused
however good the rest look.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.feature import (
    FEATURE_GATES,
    MAX_SHAPLEY_FEATURES,
    STABILITY_MINIMUM,
    FeatureError,
    build_reliability,
    evaluate,
    rank_features,
    shapley_values,
    sign_stability,
)

PASSING: dict[str, object] = {
    "feature_id": "ft1_x",
    "tested_out_of_sample": True,
    "delta_log_loss": Decimal("0.01"),
    "empirical_p": Decimal("0.0005"),
    "family_alpha": Decimal("0.001"),
    "stability": Decimal("0.9"),
}


class TestGates:
    def test_a_fully_passing_feature_is_active(self) -> None:
        result = evaluate(**PASSING)  # type: ignore[arg-type]
        assert result.is_active
        assert set(result.passed) == set(FEATURE_GATES)

    @pytest.mark.parametrize(
        "override,gate",
        [
            ({"tested_out_of_sample": False}, "out_of_sample"),
            ({"delta_log_loss": Decimal(0)}, "beats_baseline"),
            ({"delta_log_loss": Decimal("-0.01")}, "beats_baseline"),
            ({"empirical_p": Decimal("0.2")}, "survives_permutation"),
            ({"empirical_p": Decimal("0.02")}, "survives_multiplicity"),
            ({"stability": Decimal("0.3")}, "survives_stability"),
        ],
    )
    def test_each_gate_can_fail_alone(
        self, override: dict[str, object], gate: str
    ) -> None:
        result = evaluate(**{**PASSING, **override})  # type: ignore[arg-type]
        assert not result.is_active
        assert gate in result.failed

    def test_beating_the_baseline_by_zero_is_not_beating_it(self) -> None:
        """Zero ties with doing nothing while carrying the cost of using a
        feature, so it is not an improvement."""
        result = evaluate(**{**PASSING, "delta_log_loss": Decimal(0)})  # type: ignore[arg-type]
        assert "beats_baseline" in result.failed

    def test_no_permutation_test_fails_two_gates_at_once(self) -> None:
        """An untested feature has not survived permutation OR multiplicity,
        and reporting only one would understate what is missing."""
        result = evaluate(**{**PASSING, "empirical_p": None})  # type: ignore[arg-type]
        assert {"survives_permutation", "survives_multiplicity"} <= set(result.failed)

    def test_the_stability_minimum_is_above_a_bare_majority(self) -> None:
        assert Decimal("0.5") < STABILITY_MINIMUM


class TestStability:
    def test_unanimous_agreement_is_one(self) -> None:
        assert sign_stability({"a": Decimal(1), "b": Decimal(2)}) == Decimal(1)

    def test_one_instrument_carrying_the_aggregate_scores_low(self) -> None:
        """M105's failure: one cell at z=67.83 against twelve near zero."""
        groups = {"eth": Decimal(100), **{f"x{i}": Decimal("-1") for i in range(12)}}
        assert sign_stability(groups) < STABILITY_MINIMUM

    def test_a_zero_aggregate_is_not_stable(self) -> None:
        assert sign_stability({"a": Decimal(1), "b": Decimal(-1)}) == Decimal(0)

    def test_no_groups_is_refused(self) -> None:
        with pytest.raises(FeatureError, match="at least one group"):
            sign_stability({})


class TestShapley:
    def test_values_sum_to_the_grand_coalition(self) -> None:
        """The efficiency axiom. If this fails the attribution is wrong."""
        value = {
            frozenset(): Decimal(0),
            frozenset({"a"}): Decimal("0.3"),
            frozenset({"b"}): Decimal("0.5"),
            frozenset({"a", "b"}): Decimal("1.0"),
        }
        out = shapley_values(["a", "b"], value)
        assert sum(out.values(), Decimal(0)) == Decimal("1.0")

    def test_a_useless_feature_gets_zero(self) -> None:
        """The null-player axiom."""
        value = {
            frozenset(): Decimal(0),
            frozenset({"a"}): Decimal("0.4"),
            frozenset({"dead"}): Decimal(0),
            frozenset({"a", "dead"}): Decimal("0.4"),
        }
        assert shapley_values(["a", "dead"], value)["dead"] == Decimal(0)

    def test_identical_features_get_identical_credit(self) -> None:
        """The symmetry axiom — and the case that matters in practice, since
        two correlated features must not have their shared contribution
        handed entirely to whichever was listed first."""
        value = {
            frozenset(): Decimal(0),
            frozenset({"a"}): Decimal("0.5"),
            frozenset({"b"}): Decimal("0.5"),
            frozenset({"a", "b"}): Decimal("0.5"),
        }
        out = shapley_values(["a", "b"], value)
        assert out["a"] == out["b"] == Decimal("0.25")

    def test_a_missing_coalition_is_refused(self) -> None:
        with pytest.raises(FeatureError, match="no value"):
            shapley_values(["a", "b"], {frozenset(): Decimal(0)})

    def test_too_many_features_is_refused_not_approximated(self) -> None:
        many = [f"f{i}" for i in range(MAX_SHAPLEY_FEATURES + 1)]
        with pytest.raises(FeatureError, match="refused above"):
            shapley_values(many, {})

    def test_duplicates_are_refused(self) -> None:
        with pytest.raises(FeatureError, match="duplicates"):
            shapley_values(["a", "a"], {})


class TestReliability:
    def _build(self, **kw: object):
        base: dict[str, object] = {
            "feature_id": "ft1_x",
            "forecasts_using": 100,
            "resolved": 100,
            "group_deltas": {"spy": Decimal(1), "tlt": Decimal(1)},
            "delta_log_loss": Decimal("0.01"),
            "delta_brier": Decimal("0.001"),
            "delta_calibration": Decimal("0.001"),
            "delta_ev_bps": Decimal(2),
            "skill_z": Decimal(3),
            "empirical_p": Decimal("0.0005"),
            "family_size": 21,
            "family_alpha": Decimal("0.001"),
            "effective_sample": 500,
            "information_gain": Decimal("0.01"),
            "recoverability": "NOVEL",
            "tested_out_of_sample": True,
        }
        base.update(kw)
        return build_reliability(**base)  # type: ignore[arg-type]

    def test_a_passing_novel_feature_is_active(self) -> None:
        assert self._build().status == "ACTIVE"

    def test_a_synthetic_feature_is_dead_whatever_its_gates(self) -> None:
        """M105 measured what price-derived information is worth. A
        synthetic feature is refused before the gates, not judged by them."""
        r = self._build(recoverability="SYNTHETIC")
        assert r.status == "DEAD"
        assert "recoverable_from_price" in r.failures

    def test_failing_only_multiplicity_is_a_candidate(self) -> None:
        r = self._build(empirical_p=Decimal("0.02"))
        assert r.status == "CANDIDATE"
        assert r.failures == ("survives_multiplicity",)

    def test_failing_anything_else_is_dead(self) -> None:
        assert self._build(delta_log_loss=Decimal("-0.01")).status == "DEAD"

    def test_an_unresolved_feature_is_untested(self) -> None:
        assert self._build(resolved=0).status == "UNTESTED"

    def test_ranking_puts_active_first_and_dead_last(self) -> None:
        ranked = rank_features(
            [
                self._build(feature_id="dead", delta_log_loss=Decimal("-1")),
                self._build(feature_id="active"),
                self._build(feature_id="cand", empirical_p=Decimal("0.02")),
            ]
        )
        assert [r.feature_id for r in ranked] == ["active", "cand", "dead"]

    def test_ranking_is_not_on_delta_log_loss(self) -> None:
        """A large improvement on a thin effective sample is the same
        coin-landed-twice the census was caught reporting."""
        ranked = rank_features(
            [
                self._build(
                    feature_id="thin",
                    delta_log_loss=Decimal("5"),
                    empirical_p=Decimal("0.0009"),
                    effective_sample=30,
                ),
                self._build(
                    feature_id="solid",
                    delta_log_loss=Decimal("0.001"),
                    empirical_p=Decimal("0.0001"),
                    effective_sample=5000,
                ),
            ]
        )
        assert ranked[0].feature_id == "solid"
