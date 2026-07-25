"""`research.validation_science.bias` tests -- pure, no database."""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.research.validation_science.bias import (
    KNOWN_BIAS_TYPES,
    detect_all_biases,
    detect_data_leakage,
    detect_look_ahead_bias,
    detect_multiple_testing,
    detect_optimisation_bias,
    detect_publication_bias,
    detect_selection_bias,
    detect_survivorship_bias,
)
from aurum_core.research.validation_science.facts import ValidationEvidenceInput

D = Decimal


def test_known_bias_types_has_seven_entries() -> None:
    assert len(KNOWN_BIAS_TYPES) == 7


def test_known_bias_types_content() -> None:
    assert {
        "look_ahead_bias",
        "survivorship_bias",
        "selection_bias",
        "data_leakage",
        "multiple_testing",
        "optimisation_bias",
        "publication_bias",
    } == KNOWN_BIAS_TYPES


# --- attestation-based detectors -------------------------------------------------


def test_look_ahead_bias_clear_by_default() -> None:
    finding = detect_look_ahead_bias(ValidationEvidenceInput())
    assert finding.detected is False
    assert finding.bias_type == "look_ahead_bias"
    assert finding.value is None


def test_look_ahead_bias_detected_when_unsafe() -> None:
    finding = detect_look_ahead_bias(ValidationEvidenceInput(look_ahead_safe=False))
    assert finding.detected is True


def test_survivorship_bias_clear_by_default() -> None:
    assert detect_survivorship_bias(ValidationEvidenceInput()).detected is False


def test_survivorship_bias_detected_when_unsafe() -> None:
    evidence = ValidationEvidenceInput(survivorship_safe=False)
    assert detect_survivorship_bias(evidence).detected is True


def test_selection_bias_clear_by_default() -> None:
    assert detect_selection_bias(ValidationEvidenceInput()).detected is False


def test_selection_bias_detected_when_unsafe() -> None:
    evidence = ValidationEvidenceInput(selection_safe=False)
    assert detect_selection_bias(evidence).detected is True


def test_optimisation_bias_clear_by_default() -> None:
    assert detect_optimisation_bias(ValidationEvidenceInput()).detected is False


def test_optimisation_bias_detected_when_unsafe() -> None:
    evidence = ValidationEvidenceInput(optimisation_safe=False)
    assert detect_optimisation_bias(evidence).detected is True


def test_publication_bias_clear_by_default() -> None:
    assert detect_publication_bias(ValidationEvidenceInput()).detected is False


def test_publication_bias_detected_when_unsafe() -> None:
    evidence = ValidationEvidenceInput(publication_safe=False)
    assert detect_publication_bias(evidence).detected is True


# --- data leakage -------------------------------------------------


def test_data_leakage_detected_when_no_walk_forward_structure() -> None:
    finding = detect_data_leakage(ValidationEvidenceInput())
    assert finding.detected is True


def test_data_leakage_clear_with_walk_forward_structure_and_safe_attestation() -> None:
    evidence = ValidationEvidenceInput(
        walk_forward_start=datetime(2020, 1, 1, tzinfo=UTC),
        walk_forward_end=datetime(2021, 1, 1, tzinfo=UTC),
        look_ahead_safe=True,
    )
    assert detect_data_leakage(evidence).detected is False


def test_data_leakage_detected_when_look_ahead_unsafe_even_with_structure() -> None:
    evidence = ValidationEvidenceInput(
        walk_forward_start=datetime(2020, 1, 1, tzinfo=UTC),
        walk_forward_end=datetime(2021, 1, 1, tzinfo=UTC),
        look_ahead_safe=False,
    )
    assert detect_data_leakage(evidence).detected is True


def test_data_leakage_detected_when_only_start_supplied() -> None:
    evidence = ValidationEvidenceInput(
        walk_forward_start=datetime(2020, 1, 1, tzinfo=UTC)
    )
    assert detect_data_leakage(evidence).detected is True


# --- multiple testing -------------------------------------------------


def test_multiple_testing_not_detected_at_default_trial_count() -> None:
    finding = detect_multiple_testing(ValidationEvidenceInput())
    assert finding.detected is False
    assert finding.value is not None


def test_multiple_testing_detected_above_threshold() -> None:
    evidence = ValidationEvidenceInput(trial_count=10)
    finding = detect_multiple_testing(evidence)
    assert finding.detected is True


def test_multiple_testing_not_detected_at_threshold_boundary() -> None:
    evidence = ValidationEvidenceInput(trial_count=5)
    finding = detect_multiple_testing(evidence)
    assert finding.detected is False


def test_multiple_testing_required_confidence_level_increases_as_trials_increase() -> (
    None
):
    """More trials demand a stricter (higher) adjusted confidence level
    to declare significance -- the Bonferroni correction tightens, it
    never loosens."""
    low = detect_multiple_testing(ValidationEvidenceInput(trial_count=1))
    high = detect_multiple_testing(ValidationEvidenceInput(trial_count=100))
    assert low.value is not None
    assert high.value is not None
    assert high.value > low.value


def test_multiple_testing_confidence_level_in_valid_range() -> None:
    finding = detect_multiple_testing(ValidationEvidenceInput(trial_count=3))
    assert finding.value is not None
    assert D("0") < finding.value < D("1")


# --- detect_all_biases -------------------------------------------------


def test_detect_all_biases_returns_seven_findings() -> None:
    findings = detect_all_biases(ValidationEvidenceInput())
    assert len(findings) == 7


def test_detect_all_biases_covers_every_known_bias_type() -> None:
    findings = detect_all_biases(ValidationEvidenceInput())
    assert {f.bias_type for f in findings} == KNOWN_BIAS_TYPES


def test_detect_all_biases_all_clear_for_fully_safe_evidence() -> None:
    evidence = ValidationEvidenceInput(
        walk_forward_start=datetime(2020, 1, 1, tzinfo=UTC),
        walk_forward_end=datetime(2021, 1, 1, tzinfo=UTC),
    )
    findings = detect_all_biases(evidence)
    assert all(not f.detected for f in findings)


def test_detect_all_biases_detects_every_unsafe_flag() -> None:
    evidence = ValidationEvidenceInput(
        look_ahead_safe=False,
        survivorship_safe=False,
        selection_safe=False,
        optimisation_safe=False,
        publication_safe=False,
        trial_count=50,
    )
    findings = detect_all_biases(evidence)
    detected_types = {f.bias_type for f in findings if f.detected}
    assert detected_types == KNOWN_BIAS_TYPES
