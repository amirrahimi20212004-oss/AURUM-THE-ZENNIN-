"""Tests for the information register and its governance rules.

The register exists to stop two things: a source entering the platform on
the strength of documentation rather than a successful call, and a source
entering without a named way to find out whether it was worth adding. Both
have happened. M103 concluded participant data was unobservable after
probing five endpoints and not reading `/meta`, which advertises COT,
economic calendar, insider trades and options flow — all of which M106 then
verified by calling them.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.information_registry import (
    REFERENCE_HISTORY_DAYS,
    InformationAssessment,
    InformationCapability,
    InformationGap,
    InformationRegistryError,
    InformationSource,
    ResolutionPath,
    assess,
    check_integration,
    rank,
    require_integrable,
)

PLAN = ResolutionPath(
    forecast_question="P(SPY up over 5d | 10y-2y slope change)",
    resolving_observation="SPY close at t+5",
    baseline="climatology/2.0",
    horizon="5d",
)


def _source(**kw: object) -> InformationSource:
    base: dict[str, object] = {
        "source_id": "sovereign_yields",
        "name": "Sovereign Yields",
        "vendor": "London Strategic Edge",
        "category": "YIELD_CURVES",
        "asset_classes": ("rates",),
        "history_available": "2010-01-01",
        "history_days": 6100,
        "live_available": True,
        "rows": 11_126_482,
        "coverage": 88,
        "latency": "daily",
        "cost": "included",
        "endpoint": "/series",
        "verified": True,
    }
    base.update(kw)
    return InformationSource(**base)  # type: ignore[arg-type]


class TestRecordsRefuseTheUnfalsifiable:
    def test_a_resolution_path_needs_every_field(self) -> None:
        for missing in (
            "forecast_question",
            "resolving_observation",
            "baseline",
            "horizon",
        ):
            kw = {
                "forecast_question": "q",
                "resolving_observation": "o",
                "baseline": "b",
                "horizon": "h",
            }
            kw[missing] = "   "
            with pytest.raises(InformationRegistryError, match=missing):
                ResolutionPath(**kw)  # type: ignore[arg-type]

    def test_verified_without_an_endpoint_is_refused(self) -> None:
        """Verification means a call succeeded, so the call must be named."""
        with pytest.raises(InformationRegistryError, match="verified with no endpoint"):
            _source(endpoint="")

    def test_a_gap_must_state_a_reason(self) -> None:
        with pytest.raises(InformationRegistryError, match="must state a reason"):
            InformationGap(category="ORDER_FLOW", status="UNOBSERVABLE", reason="")


class TestGovernance:
    def test_a_fully_qualified_source_is_permitted(self) -> None:
        verdict = check_integration(_source(), PLAN, registered=True)
        assert verdict.permitted
        assert verdict.failures == ()

    def test_no_source_means_no_feature(self) -> None:
        verdict = check_integration(None, PLAN, registered=True)
        assert not verdict.permitted
        assert "no source" in verdict.failures[0]

    def test_an_unregistered_source_is_refused(self) -> None:
        verdict = check_integration(_source(), PLAN, registered=False)
        assert not verdict.permitted
        assert any("registry entry" in f for f in verdict.failures)

    def test_an_unverified_source_is_refused(self) -> None:
        """Documentation is not availability. This is the M103 failure."""
        verdict = check_integration(
            _source(verified=False, endpoint=""), PLAN, registered=True
        )
        assert not verdict.permitted
        assert any("not verified" in f for f in verdict.failures)

    def test_a_source_without_a_validation_plan_is_refused(self) -> None:
        verdict = check_integration(_source(), None, registered=True)
        assert not verdict.permitted
        assert any("validation plan" in f for f in verdict.failures)

    def test_a_source_with_no_observations_is_refused(self) -> None:
        verdict = check_integration(_source(rows=0), PLAN, registered=True)
        assert not verdict.permitted
        assert any("no observations" in f for f in verdict.failures)

    def test_every_failure_is_reported_not_just_the_first(self) -> None:
        verdict = check_integration(
            _source(verified=False, endpoint="", rows=0), None, registered=False
        )
        assert len(verdict.failures) == 4

    def test_require_integrable_raises_with_the_reasons(self) -> None:
        with pytest.raises(InformationRegistryError, match="validation plan"):
            require_integrable(_source(), None, registered=True)

    def test_require_integrable_is_silent_when_every_rule_passes(self) -> None:
        require_integrable(_source(), PLAN, registered=True)


class TestScoring:
    def test_an_unused_source_scores_full_novelty(self) -> None:
        a = assess(
            _source(),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=252,
        )
        assert a.novelty_score == Decimal(1)

    def test_a_used_source_scores_no_novelty(self) -> None:
        a = assess(
            _source(),
            referenced_in_repo=True,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=252,
        )
        assert a.novelty_score == Decimal(0)

    def test_a_price_derived_source_loses_half_its_forecast_prior(self) -> None:
        """M105 exhausted daily OHLC. A source derived from it is SYNTHETIC,
        and the census already measured what synthetic information is worth."""
        independent = assess(
            _source(),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=252,
        )
        derived = assess(
            _source(),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=False,
            observations_per_year=252,
        )
        assert independent.forecast_value_score == Decimal(1)
        assert derived.forecast_value_score == Decimal("0.5")

    def test_no_resolution_path_halves_the_forecast_prior(self) -> None:
        a = assess(
            _source(),
            referenced_in_repo=False,
            resolution=None,
            independent_of_price=True,
            observations_per_year=252,
        )
        assert a.forecast_value_score == Decimal("0.5")

    def test_an_unverified_source_scores_zero_availability_and_full_cost(self) -> None:
        a = assess(
            _source(verified=False, endpoint=""),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=252,
        )
        assert a.availability_score == Decimal(0)
        assert a.implementation_cost == Decimal(1)

    def test_an_annual_series_validates_far_more_slowly_than_a_daily_one(self) -> None:
        """A source needing decades to accumulate a testable sample is worth
        less than one testable today, whatever its prior."""
        annual = assess(
            _source(),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=1,
        )
        daily = assess(
            _source(),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=252,
        )
        assert daily.validation_speed > annual.validation_speed * 100

    def test_history_saturates_rather_than_growing_without_bound(self) -> None:
        ten = assess(
            _source(history_days=REFERENCE_HISTORY_DAYS),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=252,
        )
        fifty = assess(
            _source(history_days=REFERENCE_HISTORY_DAYS * 5),
            referenced_in_repo=False,
            resolution=PLAN,
            independent_of_price=True,
            observations_per_year=252,
        )
        assert ten.availability_score == fifty.availability_score

    def test_negative_observation_frequency_is_refused(self) -> None:
        with pytest.raises(InformationRegistryError, match="must not be negative"):
            assess(
                _source(),
                referenced_in_repo=False,
                resolution=PLAN,
                independent_of_price=True,
                observations_per_year=-1,
            )


class TestPriorityScore:
    def _a(self, **kw: object) -> InformationAssessment:
        base: dict[str, object] = {
            "source_id": "s",
            "novelty_score": Decimal(1),
            "availability_score": Decimal(1),
            "quality_score": Decimal(1),
            "forecast_value_score": Decimal(1),
            "implementation_cost": Decimal(0),
            "validation_speed": Decimal(1),
        }
        base.update(kw)
        return InformationAssessment(**base)  # type: ignore[arg-type]

    def test_cost_reduces_the_score(self) -> None:
        free = self._a(implementation_cost=Decimal(0))
        costly = self._a(implementation_cost=Decimal(1))
        assert free.priority_score > costly.priority_score

    def test_the_weights_are_equal_and_visibly_so(self) -> None:
        """Each gain component contributes the same amount, so no coefficient
        was chosen to produce a preferred ordering."""
        baseline = self._a(
            **{
                k: Decimal(0)
                for k in (
                    "novelty_score",
                    "availability_score",
                    "quality_score",
                    "forecast_value_score",
                    "validation_speed",
                )
            }
        )
        deltas = set()
        for field_name in (
            "novelty_score",
            "availability_score",
            "quality_score",
            "forecast_value_score",
            "validation_speed",
        ):
            bumped = self._a(
                **{
                    k: Decimal(0)
                    for k in (
                        "novelty_score",
                        "availability_score",
                        "quality_score",
                        "forecast_value_score",
                        "validation_speed",
                    )
                }
                | {field_name: Decimal(1)}
            )
            deltas.add(bumped.priority_score - baseline.priority_score)
        assert len(deltas) == 1

    def test_ranking_numbers_from_one_and_is_deterministic(self) -> None:
        ranked = rank(
            [
                self._a(source_id="b", novelty_score=Decimal(0)),
                self._a(source_id="a"),
                self._a(source_id="c", quality_score=Decimal("0.5")),
            ]
        )
        assert [r.priority_rank for r in ranked] == [1, 2, 3]
        assert ranked[0].source_id == "a"
        assert [r.source_id for r in ranked] == [
            r.source_id for r in rank(list(reversed(list(ranked))))
        ]


class TestCapability:
    def test_breadth_counts_the_layers_a_source_can_feed(self) -> None:
        c = InformationCapability(
            source_id="options_flow",
            supports_forecasting=True,
            supports_regime_detection=True,
            supports_participant_analysis=True,
            supports_execution=True,
            supports_portfolio=False,
        )
        assert c.breadth == 4
