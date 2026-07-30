"""Robustness Testing (`docs/75` §7, ADR-0059) -- proof every dimension
is reused from `research.validation_science.robustness`/
`.scientific_tests`, never recomputed, including the `None`-on-empty
guard this milestone adds around Monte Carlo reshuffling."""

from decimal import Decimal

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import monte_carlo_trade_order_drawdown
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.robustness import (
    compute_all_robustness_scores,
)
from aurum_core.research.validation_science.scientific_tests import (
    run_edge_decay_estimation,
    run_regime_segmentation,
    run_structural_break_detection,
)
from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.robustness import run_robustness_testing
from support.validation_intelligence_fixtures import D, make_hypothesis, make_series

_HYP = make_hypothesis()
_ALTERNATING: list[str | None] = [str(v) for v in ([1, -1] * 10)]


def _evidence(
    magnitudes: list[str | None],
    *,
    regime: str | None = "trending",
    asset: str | None = "BTC/USD",
) -> ValidationEvidenceInput:
    return build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(magnitudes, regime=regime, asset=asset),
    ).evidence


# --- reuse proofs --------------------------------------------------------------


def test_assessment_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    assert result.assessment == compute_all_robustness_scores(evidence)


def test_monte_carlo_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_robustness_testing(evidence, rng=SeededRng(seed=3), trial_count=50)
    expected = monte_carlo_trade_order_drawdown(
        evidence.in_sample_returns, rng=SeededRng(seed=3), trial_count=50
    )
    assert result.monte_carlo == expected


def test_regime_segmentation_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING, regime="trending")
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    expected = run_regime_segmentation(
        evidence.in_sample_returns, regime_labels=evidence.regime_labels
    )
    assert result.regime_segmentation == expected


def test_structural_break_equals_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_robustness_testing(
        evidence, rng=SeededRng(seed=1), structural_break_threshold=D("0.5")
    )
    expected = run_structural_break_detection(
        evidence.in_sample_returns, threshold=D("0.5")
    )
    assert result.structural_break == expected


def test_edge_decay_equals_the_shipped_computation() -> None:
    evidence = build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(_ALTERNATING),
        baseline_health_score=D("0.9"),
        current_health_score=D("0.7"),
        edge_age_days=60,
    ).evidence
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    expected = run_edge_decay_estimation(
        baseline_health_score=D("0.9"), current_health_score=D("0.7"), edge_age_days=60
    )
    assert result.edge_decay == expected


# --- the empty-evidence guard this milestone adds -----------------------------------


def test_monte_carlo_is_none_for_empty_evidence() -> None:
    """`monte_carlo_trade_order_drawdown` itself refuses an empty
    sequence -- reporting no result is honest, not a caught exception."""
    evidence = _evidence([])
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    assert result.monte_carlo is None


def test_other_dimensions_still_report_for_empty_evidence() -> None:
    """The guard is scoped to Monte Carlo alone -- the other four
    computations already degrade gracefully on their own."""
    evidence = _evidence([])
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    assert result.regime_segmentation.robustness_score is None
    assert result.structural_break.break_detected is False
    assert result.edge_decay.decay_rate_per_day is None


# --- determinism ---------------------------------------------------------------


def test_result_is_deterministic_given_the_same_seed() -> None:
    evidence = _evidence(_ALTERNATING)
    first = run_robustness_testing(evidence, rng=SeededRng(seed=42))
    second = run_robustness_testing(evidence, rng=SeededRng(seed=42))
    assert first == second


def test_monte_carlo_differs_across_seeds() -> None:
    evidence = _evidence(_ALTERNATING)
    first = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    second = run_robustness_testing(evidence, rng=SeededRng(seed=2))
    assert first.monte_carlo != second.monte_carlo


def test_result_is_frozen() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    with pytest.raises(AttributeError):
        result.monte_carlo = None  # type: ignore[misc]


@pytest.mark.parametrize("regime", ["trending", "ranging", "volatile"])
def test_different_assets_and_regimes_are_supported(regime: str) -> None:
    """ "Different assets, different volatility regimes" -- the
    milestone's own examples, exercised directly."""
    evidence = _evidence(_ALTERNATING, regime=regime, asset=f"ASSET-{regime}")
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    assert regime in result.regime_segmentation.regime_means


@pytest.mark.parametrize("trial_count", [10, 100, 1000])
def test_monte_carlo_trial_count_is_honoured(trial_count: int) -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_robustness_testing(
        evidence, rng=SeededRng(seed=1), trial_count=trial_count
    )
    assert result.monte_carlo is not None
    assert result.monte_carlo.trial_count == trial_count


def test_as_dict_matches_the_named_fields() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    as_dict = result.assessment.as_dict()
    assert as_dict["market"] == result.assessment.market
    assert as_dict["overall"] == result.assessment.overall


def test_overall_is_the_mean_of_available_dimensions() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_robustness_testing(evidence, rng=SeededRng(seed=1))
    available = [
        v
        for v in (
            result.assessment.market,
            result.assessment.time,
            result.assessment.instrument,
            result.assessment.volatility,
            result.assessment.liquidity,
            result.assessment.regime,
            result.assessment.execution,
        )
        if v is not None
    ]
    if available:
        expected = sum(available, Decimal(0)) / Decimal(len(available))
        assert result.assessment.overall == expected
    else:
        assert result.assessment.overall is None
