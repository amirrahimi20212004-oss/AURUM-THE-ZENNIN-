"""`research.validation_science.overfitting` tests -- pure, no
database.
"""

from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.metrics import compute_sharpe_ratio
from aurum_core.research.validation_science.overfitting import (
    KNOWN_OVERFITTING_METRIC_TYPES,
    compute_all_overfitting_metrics,
    compute_deflated_sharpe_ratio,
    compute_edge_stability_index,
    compute_parameter_stability_score,
    compute_probability_of_backtest_overfitting,
    compute_whites_reality_check,
)

D = Decimal
_IN_SAMPLE = tuple(D(v) for v in ["1", "0.5", "1.2", "0.8", "1.5", "0.9", "1.1", "1.3"])
_OOS_SAME = _IN_SAMPLE
_OOS_WORSE = tuple(D(v) for v in ["-1", "-0.5", "-1.2", "-0.8"])


def test_known_overfitting_metric_types_has_five_entries() -> None:
    assert len(KNOWN_OVERFITTING_METRIC_TYPES) == 5


def test_known_overfitting_metric_types_content() -> None:
    assert {
        "probability_of_backtest_overfitting",
        "deflated_sharpe_ratio",
        "whites_reality_check",
        "edge_stability_index",
        "parameter_stability_score",
    } == KNOWN_OVERFITTING_METRIC_TYPES


# --- probability of backtest overfitting -------------------------------------------------


def test_pbo_none_when_in_sample_sharpe_undefined() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_probability_of_backtest_overfitting(evidence) is None


def test_pbo_none_when_in_sample_sharpe_not_positive() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=(D("-1"), D("-2"), D("-3")),
        out_of_sample_returns=(D("1"), D("2")),
    )
    assert compute_probability_of_backtest_overfitting(evidence) is None


def test_pbo_zero_when_oos_matches_in_sample() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=_IN_SAMPLE, out_of_sample_returns=_OOS_SAME
    )
    result = compute_probability_of_backtest_overfitting(evidence)
    assert result == D("0")


def test_pbo_clamped_to_one_for_total_degradation() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=_IN_SAMPLE, out_of_sample_returns=_OOS_WORSE
    )
    result = compute_probability_of_backtest_overfitting(evidence)
    assert result == D("1")


# --- deflated sharpe ratio -------------------------------------------------


def test_deflated_sharpe_ratio_none_when_undefined() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_deflated_sharpe_ratio(evidence) is None


def test_deflated_sharpe_ratio_shrinks_with_more_trials() -> None:
    low_trials = ValidationEvidenceInput(in_sample_returns=_IN_SAMPLE, trial_count=1)
    high_trials = ValidationEvidenceInput(in_sample_returns=_IN_SAMPLE, trial_count=100)
    low = compute_deflated_sharpe_ratio(low_trials)
    high = compute_deflated_sharpe_ratio(high_trials)
    assert low is not None
    assert high is not None
    assert high < low


def test_deflated_sharpe_ratio_equals_sharpe_at_one_trial() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_IN_SAMPLE, trial_count=1)
    result = compute_deflated_sharpe_ratio(evidence)
    assert result == compute_sharpe_ratio(_IN_SAMPLE)


# --- white's reality check -------------------------------------------------


def test_whites_reality_check_none_for_empty() -> None:
    assert compute_whites_reality_check((), rng=SeededRng(seed=1)) is None


def test_whites_reality_check_returns_fraction_in_range() -> None:
    result = compute_whites_reality_check(
        _IN_SAMPLE, rng=SeededRng(seed=1), trial_count=200
    )
    assert result is not None
    assert D("0") <= result <= D("1")


def test_whites_reality_check_deterministic_for_fixed_seed() -> None:
    result_a = compute_whites_reality_check(
        _IN_SAMPLE, rng=SeededRng(seed=11), trial_count=100
    )
    result_b = compute_whites_reality_check(
        _IN_SAMPLE, rng=SeededRng(seed=11), trial_count=100
    )
    assert result_a == result_b


# --- edge stability index -------------------------------------------------


def test_edge_stability_index_none_for_empty() -> None:
    assert compute_edge_stability_index(()) is None


def test_edge_stability_index_defined_for_sufficient_data() -> None:
    result = compute_edge_stability_index(_IN_SAMPLE)
    assert result is not None
    assert D("0") <= result <= D("1")


# --- parameter stability score -------------------------------------------------


def test_parameter_stability_score_none_below_two_values() -> None:
    assert compute_parameter_stability_score((D("1"),)) is None
    assert compute_parameter_stability_score(()) is None


def test_parameter_stability_score_one_for_identical_values() -> None:
    result = compute_parameter_stability_score((D("1"), D("1"), D("1")))
    assert result == D("1")


def test_parameter_stability_score_lower_for_dispersed_values() -> None:
    tight = compute_parameter_stability_score((D("1"), D("1.01"), D("0.99")))
    dispersed = compute_parameter_stability_score((D("1"), D("10"), D("-5")))
    assert tight is not None
    assert dispersed is not None
    assert tight > dispersed


def test_parameter_stability_score_zero_mean_with_nonzero_stdev() -> None:
    result = compute_parameter_stability_score((D("-1"), D("1")))
    assert result == D("0")


# --- compute_all_overfitting_metrics -------------------------------------------------


def test_compute_all_overfitting_metrics_returns_all_five_keys() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=_IN_SAMPLE,
        out_of_sample_returns=_OOS_SAME,
        parameter_values=(D("1"), D("1.1")),
    )
    result = compute_all_overfitting_metrics(evidence, rng=SeededRng(seed=1))
    assert set(result.keys()) == KNOWN_OVERFITTING_METRIC_TYPES


def test_compute_all_overfitting_metrics_with_no_evidence_returns_all_none() -> None:
    evidence = ValidationEvidenceInput()
    result = compute_all_overfitting_metrics(evidence, rng=SeededRng(seed=1))
    assert all(value is None for value in result.values())
