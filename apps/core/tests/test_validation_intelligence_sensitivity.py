"""Sensitivity Analysis (`docs/75` §8, ADR-0059) -- proof every metric
is reused from `research.validation_science.overfitting`/`research
.robustness.perturb_parameter`, and the full truth table of the one new
piece: the ordered `classify_sensitivity` rule cascade."""

from decimal import Decimal

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import perturb_parameter
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.overfitting import (
    compute_all_overfitting_metrics,
)
from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.sensitivity import (
    ALL_SENSITIVITY_CLASSES,
    classify_sensitivity,
    run_sensitivity_analysis,
)
from support.validation_intelligence_fixtures import D, make_hypothesis, make_series

_HYP = make_hypothesis()
_ALTERNATING: list[str | None] = [str(v) for v in ([1, -1] * 10)]


def _evidence(
    magnitudes: list[str | None], parameter_values: tuple[Decimal, ...] = ()
) -> ValidationEvidenceInput:
    return build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(magnitudes),
        parameter_values=parameter_values,
    ).evidence


# --- reuse proofs --------------------------------------------------------------


def test_overfitting_metrics_equal_the_shipped_computation() -> None:
    evidence = _evidence(_ALTERNATING, parameter_values=(D("1"), D("1.1"), D("0.9")))
    result = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    assert result.overfitting_metrics == compute_all_overfitting_metrics(
        evidence, rng=SeededRng(seed=1)
    )


def test_perturbations_equal_the_shipped_computation() -> None:
    """`run_sensitivity_analysis` consumes one `SeededRng` sequentially
    -- overfitting metrics first, then perturbation -- so the expected
    perturbations must be drawn from an rng that already advanced
    through the identical overfitting-metrics call, not a fresh one."""
    evidence = _evidence(_ALTERNATING, parameter_values=(D("1"), D("2"), D("3")))
    rng = SeededRng(seed=5)
    result = run_sensitivity_analysis(
        evidence, rng=rng, max_perturbation_fraction=D("0.2")
    )

    replay_rng = SeededRng(seed=5)
    compute_all_overfitting_metrics(evidence, rng=replay_rng)
    expected = tuple(
        perturb_parameter(
            parameter_id=str(i), base_value=v, max_fraction=D("0.2"), rng=replay_rng
        )
        for i, v in enumerate((D("1"), D("2"), D("3")))
    )
    assert result.perturbations == expected


def test_no_parameter_values_yields_no_perturbations() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    assert result.perturbations == ()


@pytest.mark.parametrize("count", [1, 2, 5])
def test_one_perturbation_per_parameter(count: int) -> None:
    evidence = _evidence(
        _ALTERNATING, parameter_values=tuple(D(str(i)) for i in range(count))
    )
    result = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    assert len(result.perturbations) == count


# --- classify_sensitivity: the full ordered cascade ---------------------------------


def test_there_are_three_sensitivity_classes() -> None:
    assert {"stable", "sensitive", "overfit_risk"} == ALL_SENSITIVITY_CLASSES


def test_high_pbo_is_overfit_risk() -> None:
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.6"),
        "parameter_stability_score": D("0.9"),
    }
    sensitivity_class, _ = classify_sensitivity(metrics)
    assert sensitivity_class == "overfit_risk"


def test_pbo_at_the_ceiling_is_overfit_risk() -> None:
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.5"),
        "parameter_stability_score": D("0.9"),
    }
    sensitivity_class, _ = classify_sensitivity(metrics)
    assert sensitivity_class == "overfit_risk"


def test_pbo_just_below_the_ceiling_is_not_overfit_risk() -> None:
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.49"),
        "parameter_stability_score": D("0.9"),
    }
    sensitivity_class, _ = classify_sensitivity(metrics)
    assert sensitivity_class != "overfit_risk"


def test_high_pbo_wins_over_low_parameter_stability() -> None:
    """Ordered cascade: overfit_risk fires first even when parameter
    stability is also poor."""
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.9"),
        "parameter_stability_score": D("0.1"),
    }
    sensitivity_class, deciding_rule = classify_sensitivity(metrics)
    assert sensitivity_class == "overfit_risk"
    assert deciding_rule.startswith("probability_of_backtest_overfitting")


def test_low_parameter_stability_alone_is_sensitive() -> None:
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.1"),
        "parameter_stability_score": D("0.2"),
    }
    sensitivity_class, _ = classify_sensitivity(metrics)
    assert sensitivity_class == "sensitive"


def test_parameter_stability_at_the_floor_is_not_sensitive() -> None:
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.1"),
        "parameter_stability_score": D("0.5"),
    }
    sensitivity_class, _ = classify_sensitivity(metrics)
    assert sensitivity_class == "stable"


def test_no_evidence_at_all_is_sensitive_not_stable() -> None:
    """Absence of overfitting evidence cannot claim stability -- that
    would fabricate certainty."""
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": None,
        "parameter_stability_score": None,
    }
    sensitivity_class, deciding_rule = classify_sensitivity(metrics)
    assert sensitivity_class == "sensitive"
    assert "no overfitting evidence" in deciding_rule


def test_clean_metrics_are_stable() -> None:
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.1"),
        "parameter_stability_score": D("0.9"),
    }
    sensitivity_class, deciding_rule = classify_sensitivity(metrics)
    assert sensitivity_class == "stable"
    assert "no overfitting or parameter-instability" in deciding_rule


@pytest.mark.parametrize(
    ("pbo", "stability", "expected"),
    [
        (D("0.6"), D("0.9"), "overfit_risk"),
        (D("0.6"), D("0.1"), "overfit_risk"),
        (D("0.1"), D("0.1"), "sensitive"),
        (D("0.1"), D("0.9"), "stable"),
    ],
)
def test_classification_cross_product(
    pbo: Decimal, stability: Decimal, expected: str
) -> None:
    """The full 2x2 boundary matrix, enumerated exhaustively."""
    metrics: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": pbo,
        "parameter_stability_score": stability,
    }
    sensitivity_class, _ = classify_sensitivity(metrics)
    assert sensitivity_class == expected


def test_deciding_rule_is_never_empty() -> None:
    for pbo, stability in [(D("0.6"), None), (None, D("0.9")), (None, None)]:
        metrics: dict[str, Decimal | None] = {
            "probability_of_backtest_overfitting": pbo,
            "parameter_stability_score": stability,
        }
        _, deciding_rule = classify_sensitivity(metrics)
        assert deciding_rule


# --- the whole result ----------------------------------------------------------


def test_result_classification_matches_its_own_metrics() -> None:
    evidence = _evidence(_ALTERNATING, parameter_values=(D("1"), D("1"), D("1")))
    result = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    expected_class, expected_rule = classify_sensitivity(result.overfitting_metrics)
    assert result.sensitivity_class == expected_class
    assert result.deciding_rule == expected_rule


def test_result_is_deterministic_given_the_same_seed() -> None:
    evidence = _evidence(_ALTERNATING, parameter_values=(D("1"), D("2")))
    first = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    second = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    assert first == second


def test_result_is_frozen() -> None:
    evidence = _evidence(_ALTERNATING)
    result = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    with pytest.raises(AttributeError):
        result.sensitivity_class = "stable"  # type: ignore[misc]


def test_empty_evidence_still_produces_a_classification() -> None:
    evidence = _evidence([])
    result = run_sensitivity_analysis(evidence, rng=SeededRng(seed=1))
    assert result.sensitivity_class in ALL_SENSITIVITY_CLASSES
