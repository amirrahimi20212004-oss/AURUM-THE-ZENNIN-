"""`research.validation_science.robustness` tests -- pure, no database."""

from decimal import Decimal

from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.robustness import (
    KNOWN_ROBUSTNESS_DIMENSION_TYPES,
    compute_all_robustness_scores,
    compute_execution_robustness,
    compute_instrument_robustness,
    compute_liquidity_robustness,
    compute_market_robustness,
    compute_regime_robustness,
    compute_time_robustness,
    compute_volatility_robustness,
)

D = Decimal
_RETURNS = tuple(D(v) for v in ["1", "0.5", "1.2", "0.8", "1.5", "0.9", "1.1", "1.3"])


def test_known_robustness_dimension_types_has_eight_entries() -> None:
    assert len(KNOWN_ROBUSTNESS_DIMENSION_TYPES) == 8


def test_known_robustness_dimension_types_content() -> None:
    assert {
        "market",
        "time",
        "instrument",
        "volatility",
        "liquidity",
        "regime",
        "execution",
        "overall",
    } == KNOWN_ROBUSTNESS_DIMENSION_TYPES


# --- market robustness -------------------------------------------------


def test_market_robustness_none_when_in_sample_undefined() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_market_robustness(evidence) is None


def test_market_robustness_none_when_in_sample_sharpe_not_positive() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=(D("-1"), D("-2")), out_of_sample_returns=(D("1"), D("2"))
    )
    assert compute_market_robustness(evidence) is None


def test_market_robustness_one_when_oos_matches_in_sample() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=_RETURNS, out_of_sample_returns=_RETURNS
    )
    assert compute_market_robustness(evidence) == D("1")


def test_market_robustness_zero_when_oos_sharpe_negative() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=_RETURNS, out_of_sample_returns=(D("-1"), D("-2"))
    )
    assert compute_market_robustness(evidence) == D("0")


# --- time robustness -------------------------------------------------


def test_time_robustness_none_for_empty() -> None:
    assert compute_time_robustness(ValidationEvidenceInput()) is None


def test_time_robustness_defined_for_sufficient_data() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_RETURNS)
    result = compute_time_robustness(evidence)
    assert result is not None
    assert D("0") <= result <= D("1")


# --- instrument robustness -------------------------------------------------


def test_instrument_robustness_none_for_empty() -> None:
    assert compute_instrument_robustness(ValidationEvidenceInput()) is None


def test_instrument_robustness_uses_instrument_labels() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=(D("1"), D("-1")), instrument_labels=("XAUUSD", "EURUSD")
    )
    result = compute_instrument_robustness(evidence)
    assert result == D("0.5")


# --- volatility robustness -------------------------------------------------


def test_volatility_robustness_none_below_four_observations() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=(D("1"), D("2"), D("3")))
    assert compute_volatility_robustness(evidence) is None


def test_volatility_robustness_none_when_calm_mean_not_positive() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=(D("-1"), D("-0.9"), D("5"), D("-5"))
    )
    assert compute_volatility_robustness(evidence) is None


def test_volatility_robustness_defined_for_positive_calm_baseline() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_RETURNS)
    result = compute_volatility_robustness(evidence)
    assert result is not None
    assert D("0") <= result <= D("1")


# --- liquidity / execution robustness (caller attestation pass-through) -------------------------------------------------


def test_liquidity_robustness_passes_through_evidence_field() -> None:
    evidence = ValidationEvidenceInput(liquidity_robustness_score=D("0.7"))
    assert compute_liquidity_robustness(evidence) == D("0.7")


def test_liquidity_robustness_none_when_not_supplied() -> None:
    assert compute_liquidity_robustness(ValidationEvidenceInput()) is None


def test_execution_robustness_passes_through_evidence_field() -> None:
    evidence = ValidationEvidenceInput(execution_robustness_score=D("0.6"))
    assert compute_execution_robustness(evidence) == D("0.6")


def test_execution_robustness_none_when_not_supplied() -> None:
    assert compute_execution_robustness(ValidationEvidenceInput()) is None


# --- regime robustness -------------------------------------------------


def test_regime_robustness_none_for_empty() -> None:
    assert compute_regime_robustness(ValidationEvidenceInput()) is None


def test_regime_robustness_uses_regime_labels() -> None:
    evidence = ValidationEvidenceInput(
        in_sample_returns=(D("1"), D("1"), D("-1")),
        regime_labels=("trend", "trend", "range"),
    )
    assert compute_regime_robustness(evidence) == D("2") / D("3")


# --- compute_all_robustness_scores -------------------------------------------------


def test_compute_all_robustness_scores_overall_none_when_all_dimensions_none() -> None:
    result = compute_all_robustness_scores(ValidationEvidenceInput())
    assert result.overall is None
    assert all(
        v is None
        for v in (
            result.market,
            result.time,
            result.instrument,
            result.volatility,
            result.liquidity,
            result.regime,
            result.execution,
        )
    )


def test_compute_all_robustness_scores_overall_is_mean_of_available() -> None:
    evidence = ValidationEvidenceInput(
        liquidity_robustness_score=D("0.5"), execution_robustness_score=D("1.0")
    )
    result = compute_all_robustness_scores(evidence)
    assert result.overall == D("0.75")


def test_compute_all_robustness_scores_as_dict_has_eight_keys() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_RETURNS)
    result = compute_all_robustness_scores(evidence)
    assert set(result.as_dict().keys()) == KNOWN_ROBUSTNESS_DIMENSION_TYPES


def test_compute_all_robustness_scores_as_dict_values_match_fields() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_RETURNS)
    result = compute_all_robustness_scores(evidence)
    as_dict = result.as_dict()
    assert as_dict["market"] == result.market
    assert as_dict["overall"] == result.overall
