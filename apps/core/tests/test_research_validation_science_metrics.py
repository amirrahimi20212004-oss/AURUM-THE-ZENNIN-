"""`research.validation_science.metrics` tests -- pure, no database."""

from decimal import Decimal

import pytest

from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.metrics import (
    KNOWN_VALIDATION_METRIC_TYPES,
    compute_all_validation_metrics,
    compute_average_r,
    compute_calmar_ratio,
    compute_capacity_estimate,
    compute_expectancy,
    compute_exposure,
    compute_holding_time,
    compute_maximum_drawdown,
    compute_profit_factor,
    compute_recovery_factor,
    compute_sharpe_ratio,
    compute_sortino_ratio,
    compute_tail_risk,
    compute_turnover,
    compute_win_rate,
)

D = Decimal
_MIXED = (D("1"), D("-0.5"), D("2"), D("-1"), D("0.5"))


def test_known_validation_metric_types_has_fourteen_entries() -> None:
    assert len(KNOWN_VALIDATION_METRIC_TYPES) == 14


def test_known_validation_metric_types_content() -> None:
    assert {
        "sharpe_ratio",
        "sortino_ratio",
        "calmar_ratio",
        "profit_factor",
        "expectancy",
        "maximum_drawdown",
        "recovery_factor",
        "win_rate",
        "average_r",
        "tail_risk",
        "exposure",
        "holding_time",
        "turnover",
        "capacity_estimate",
    } == KNOWN_VALIDATION_METRIC_TYPES


# --- compute_sharpe_ratio -------------------------------------------------


def test_sharpe_ratio_none_for_empty() -> None:
    assert compute_sharpe_ratio(()) is None


def test_sharpe_ratio_none_for_single_value() -> None:
    assert compute_sharpe_ratio((D("1"),)) is None


def test_sharpe_ratio_positive_for_mixed_positive_mean() -> None:
    result = compute_sharpe_ratio(_MIXED)
    assert result is not None
    assert result > 0


# --- compute_sortino_ratio -------------------------------------------------


def test_sortino_ratio_none_for_empty() -> None:
    assert compute_sortino_ratio(()) is None


def test_sortino_ratio_none_with_fewer_than_two_negatives() -> None:
    assert compute_sortino_ratio((D("1"), D("2"), D("-1"))) is None


def test_sortino_ratio_none_when_downside_variance_zero() -> None:
    assert compute_sortino_ratio((D("1"), D("-1"), D("-1"), D("2"))) is None


def test_sortino_ratio_defined_with_varied_downside() -> None:
    result = compute_sortino_ratio((D("1"), D("-1"), D("-2"), D("2")))
    assert result is not None


# --- compute_calmar_ratio -------------------------------------------------


def test_calmar_ratio_none_for_empty() -> None:
    assert compute_calmar_ratio(()) is None


def test_calmar_ratio_none_when_no_drawdown() -> None:
    assert compute_calmar_ratio((D("1"), D("2"), D("3"))) is None


def test_calmar_ratio_defined_with_drawdown() -> None:
    result = compute_calmar_ratio(_MIXED)
    assert result is not None


# --- compute_profit_factor -------------------------------------------------


def test_profit_factor_none_for_empty() -> None:
    assert compute_profit_factor(()) is None


def test_profit_factor_none_when_no_losses() -> None:
    assert compute_profit_factor((D("1"), D("2"))) is None


def test_profit_factor_ratio_of_gains_to_losses() -> None:
    assert compute_profit_factor((D("2"), D("-1"))) == D("2")


# --- compute_expectancy / compute_average_r -------------------------------------------------


def test_expectancy_equals_average_r() -> None:
    assert compute_expectancy(_MIXED) == compute_average_r(_MIXED)


def test_average_r_none_for_empty() -> None:
    assert compute_average_r(()) is None


def test_average_r_mean_of_values() -> None:
    assert compute_average_r((D("1"), D("3"))) == D("2")


# --- compute_maximum_drawdown -------------------------------------------------


def test_maximum_drawdown_zero_for_empty() -> None:
    assert compute_maximum_drawdown(()) == D("0")


def test_maximum_drawdown_nonnegative() -> None:
    assert compute_maximum_drawdown(_MIXED) >= 0


# --- compute_recovery_factor -------------------------------------------------


def test_recovery_factor_none_for_empty() -> None:
    assert compute_recovery_factor(()) is None


def test_recovery_factor_none_when_no_drawdown() -> None:
    assert compute_recovery_factor((D("1"), D("2"))) is None


def test_recovery_factor_defined_with_drawdown() -> None:
    result = compute_recovery_factor(_MIXED)
    assert result is not None


# --- compute_win_rate -------------------------------------------------


def test_win_rate_none_for_empty() -> None:
    assert compute_win_rate(()) is None


def test_win_rate_fraction_positive() -> None:
    assert compute_win_rate((D("1"), D("-1"), D("1"), D("1"))) == D("0.75")


def test_win_rate_zero_when_no_wins() -> None:
    assert compute_win_rate((D("-1"), D("-2"))) == D("0")


# --- compute_tail_risk -------------------------------------------------


def test_tail_risk_none_for_empty() -> None:
    assert compute_tail_risk(()) is None


def test_tail_risk_raises_for_alpha_out_of_bounds() -> None:
    with pytest.raises(ValueError, match="alpha"):
        compute_tail_risk((D("1"),), alpha=D("0"))
    with pytest.raises(ValueError, match="alpha"):
        compute_tail_risk((D("1"),), alpha=D("1"))


def test_tail_risk_is_mean_of_worst_observations() -> None:
    result = compute_tail_risk((D("-5"), D("-1"), D("1"), D("2")), alpha=D("0.25"))
    assert result == D("-5")


def test_tail_risk_at_least_one_observation() -> None:
    result = compute_tail_risk((D("1"), D("2"), D("3")), alpha=D("0.01"))
    assert result == D("1")


# --- exposure / holding_time / turnover / capacity_estimate -------------------------------------------------


def test_exposure_passes_through_evidence_field() -> None:
    evidence = ValidationEvidenceInput(market_exposure_fraction=D("0.42"))
    assert compute_exposure(evidence) == D("0.42")


def test_exposure_none_when_not_supplied() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_exposure(evidence) is None


def test_holding_time_none_when_empty() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_holding_time(evidence) is None


def test_holding_time_mean_of_periods() -> None:
    evidence = ValidationEvidenceInput(average_holding_periods=(D("2"), D("4")))
    assert compute_holding_time(evidence) == D("3")


def test_turnover_none_when_no_in_sample_returns() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_turnover(evidence) is None


def test_turnover_ratio_of_count_to_observations() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=(D("1"), D("2")), turnover_count=4
    )
    assert compute_turnover(evidence) == D("2")


def test_capacity_estimate_passes_through_evidence_field() -> None:
    evidence = ValidationEvidenceInput(capacity_notional=D("100000"))
    assert compute_capacity_estimate(evidence) == D("100000")


def test_capacity_estimate_none_when_not_supplied() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_capacity_estimate(evidence) is None


# --- compute_all_validation_metrics -------------------------------------------------


def test_compute_all_validation_metrics_returns_all_fourteen_keys() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_MIXED)
    result = compute_all_validation_metrics(evidence)
    assert set(result.keys()) == KNOWN_VALIDATION_METRIC_TYPES


def test_compute_all_validation_metrics_uses_in_sample_returns() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_MIXED)
    result = compute_all_validation_metrics(evidence)
    assert result["average_r"] == compute_average_r(_MIXED)


def test_compute_all_validation_metrics_with_no_evidence_returns_mostly_none() -> None:
    evidence = ValidationEvidenceInput()
    result = compute_all_validation_metrics(evidence)
    assert result["sharpe_ratio"] is None
    assert result["average_r"] is None
    assert result["maximum_drawdown"] == D("0")
