"""Tests for driver assessment, pairs, and the records they produce.

The theme is the same throughout: a discovery search is judged by the
family it ran, not by the candidate it liked.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.causal_discovery import (
    MIN_OCCURRENCES,
    MIN_PAIR_OCCURRENCES,
    CausalDiscoveryError,
    CausalObservation,
    CellEvidence,
    Driver,
    ForecastCondition,
    Hypothesis,
    assess_drivers,
    build_pairs,
    pair_family_size,
    top_negative,
    top_positive,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _cell(
    instrument: str, z: float, *, n: int = 2000, horizon: str = "5d"
) -> CellEvidence:
    return CellEvidence(
        cell_id=f"{instrument}:{horizon}",
        instrument=instrument,
        sample_count=n,
        win_rate=Decimal("0.5"),
        lift=Decimal(str(z / 100)),
        brier=Decimal("0.55"),
        log_loss=Decimal("0.95"),
        z_score=Decimal(str(z)),
    )


def _nine(z: float, *, n: int = 2000) -> list[CellEvidence]:
    return [
        _cell(inst, z, n=n // 9, horizon=h)
        for inst in ("EUR/USD", "GBP/USD", "BTC/USD")
        for h in ("1d", "3d", "5d")
    ]


class TestRecordsRefuseTheUnfalsifiable:
    def test_a_driver_needs_something_that_computes_it(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="observable_via"):
            Driver(driver_id="d", name="n", description="x", observable_via="  ")

    def test_a_hypothesis_without_a_horizon_cannot_be_stored(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="horizon"):
            Hypothesis(
                hypothesis_id="h",
                driver_id="d",
                instrument="EUR/USD",
                horizon="",
                baseline_id="climatology/2.0",
                created_at=NOW,
            )

    def test_a_hypothesis_without_a_baseline_cannot_be_stored(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="baseline_id"):
            Hypothesis(
                hypothesis_id="h",
                driver_id="d",
                instrument="EUR/USD",
                horizon="5d",
                baseline_id="",
                created_at=NOW,
            )

    def test_an_observation_must_reference_its_forecast(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="resolution path"):
            CausalObservation(
                observation_id="o",
                hypothesis_id="h",
                condition_present=True,
                forecast_id="",
                resolution_outcome="up",
                observed_up=True,
                sequence=1,
            )

    def test_a_condition_needs_a_definition(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="definition"):
            ForecastCondition(condition_id="c", definition="")


class TestAssessDrivers:
    def test_the_family_size_travels_on_every_record(self) -> None:
        results = assess_drivers({f"d{i}": _nine(0.5) for i in range(7)})
        assert all(r.family_size == 7 for r in results)

    def test_pairs_widen_the_family_and_tighten_the_bar(self) -> None:
        # z = 1.70 per cell combines to 2.944 -> p = 0.00324, which sits
        # between Bonferroni at 6 tests (0.00833) and at 46 (0.00109).
        drivers = {"strong": _nine(1.70), **{f"n{i}": _nine(0.2) for i in range(5)}}
        alone = assess_drivers(drivers)
        with_pairs = assess_drivers(
            drivers, extra_family={f"p{i}": Decimal("0.9") for i in range(40)}
        )
        assert alone[0].family_size == 6
        assert with_pairs[0].family_size == 46
        assert {r.driver_id: r.p_value for r in alone} == {
            r.driver_id: r.p_value for r in with_pairs
        }, "the evidence is unchanged"
        strong_alone = next(r for r in alone if r.driver_id == "strong")
        strong_paired = next(r for r in with_pairs if r.driver_id == "strong")
        assert strong_alone.survives_bonferroni
        assert not strong_paired.survives_bonferroni, "46 tests is a stricter bar"

    def test_a_name_in_both_the_drivers_and_the_extra_family_is_refused(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="both"):
            assess_drivers({"d": _nine(1.0)}, extra_family={"d": Decimal("0.5")})

    def test_too_few_occurrences_is_insufficient_however_strong(self) -> None:
        results = assess_drivers({"thin": _nine(9.0, n=MIN_OCCURRENCES - 9)})
        assert results[0].status == "INSUFFICIENT"

    def test_candidate_sits_between_bh_and_bonferroni(self) -> None:
        """A driver that survives BH but not Bonferroni is not a finding,
        and has its own state so nobody rounds it into one."""
        # z = 1.34 per cell combines to 2.321 -> p = 0.0203: above
        # Bonferroni at 12 tests (0.00417), below BH's threshold.
        family = {f"d{i}": _nine(1.34) for i in range(12)}
        results = assess_drivers(family)
        statuses = {r.status for r in results}
        assert "CANDIDATE" in statuses
        assert "SUPPORTED" not in statuses

    def test_an_empty_driver_set_is_refused(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="empty set"):
            assess_drivers({})

    def test_a_driver_with_no_cells_is_refused_not_dropped(self) -> None:
        """Silently dropping it would shrink the family."""
        with pytest.raises(CausalDiscoveryError, match="no cells"):
            assess_drivers({"a": _nine(1.0), "b": []})

    def test_independent_groups_counts_instruments_not_cells(self) -> None:
        results = assess_drivers({"d": _nine(1.0)})
        assert results[0].cell_count == 9
        assert results[0].independent_groups == 3

    def test_direction_carries_the_sign_the_p_discards(self) -> None:
        results = assess_drivers({"up": _nine(4.0), "down": _nine(-4.0)})
        by_id = {r.driver_id: r for r in results}
        assert by_id["up"].direction == "positive"
        assert by_id["down"].direction == "negative"
        assert abs(by_id["up"].p_value - by_id["down"].p_value) < Decimal("1e-9")


class TestRanking:
    def test_negatives_are_reported_as_prominently_as_positives(self) -> None:
        results = assess_drivers(
            {"up": _nine(5.0), "down": _nine(-5.0), "flat": _nine(0.0)}
        )
        assert [d.driver_id for d in top_positive(results)] == ["up"]
        assert [d.driver_id for d in top_negative(results)] == ["down"]


class TestPairs:
    def test_pair_family_size_is_quadratic(self) -> None:
        assert pair_family_size(11) == 55
        assert pair_family_size(1) == 0

    def test_a_pair_riding_one_driver_shows_no_excess(self) -> None:
        n = 400
        presence = {"strong": [True] * n, "passenger": [True] * n}
        outcomes = [i % 10 < 7 for i in range(n)]
        pairs = build_pairs(
            presence,
            outcomes,
            baseline_rate=Decimal("0.5"),
            driver_lifts={"strong": Decimal("0.2"), "passenger": Decimal(0)},
        )
        assert len(pairs) == 1
        assert pairs[0].excess_over_marginals <= Decimal(0)

    def test_rare_pairs_are_not_judged(self) -> None:
        n = MIN_PAIR_OCCURRENCES - 1
        presence = {"a": [True] * n, "b": [True] * n}
        assert (
            build_pairs(
                presence, [True] * n, baseline_rate=Decimal("0.5"), driver_lifts={}
            )
            == ()
        )

    def test_a_misaligned_presence_series_is_refused(self) -> None:
        with pytest.raises(CausalDiscoveryError, match="misaligned"):
            build_pairs(
                {"a": [True] * 200, "b": [True] * 199},
                [True] * 200,
                baseline_rate=Decimal("0.5"),
                driver_lifts={},
            )

    def test_overlap_shrinks_the_pair_effective_sample(self) -> None:
        n = 500
        presence = {"a": [True] * n, "b": [True] * n}
        outcomes = [i % 2 == 0 for i in range(n)]
        independent = build_pairs(
            presence, outcomes, baseline_rate=Decimal("0.4"), driver_lifts={}, overlap=1
        )[0]
        overlapped = build_pairs(
            presence, outcomes, baseline_rate=Decimal("0.4"), driver_lifts={}, overlap=5
        )[0]
        assert independent.co_occurrences == overlapped.co_occurrences == n
        assert overlapped.effective_sample == n // 5
        assert abs(overlapped.z_score) < abs(independent.z_score)
