"""`discovery.evidence` tests for the pure, non-persisting entry points
(`generate_evidence_report`, `grade_evidence_report`, `recommend_promotion`)
-- no database required. `generate_and_record_evidence_report` (which
does persist) is covered by `test_discovery_reports.py`.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.discovery.evidence import (
    MIN_SAMPLE_SIZE_FOR_EVIDENCE,
    generate_evidence_report,
    grade_evidence_report,
    recommend_promotion,
)
from aurum_core.discovery.feature_experiments import FeatureSample

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _samples(
    n: int, *, outcome: Decimal = Decimal("1"), regime: str | None = None
) -> tuple[FeatureSample, ...]:
    return tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=outcome,
            observed_at=_T0 + timedelta(days=i),
            regime=regime,
        )
        for i in range(n)
    )


def test_generate_evidence_report_on_empty_input_never_raises() -> None:
    report = generate_evidence_report(in_sample_samples=())
    assert report.sample_count == 0
    assert report.expectancy is None
    assert report.promotion_recommendation == "HOLD_RECOMMENDED"


def test_generate_evidence_report_assembles_every_field() -> None:
    samples = _samples(40, outcome=Decimal("1"))
    report = generate_evidence_report(in_sample_samples=samples, min_sample_size=30)
    assert report.sample_count == 40
    assert report.expectancy == Decimal("1")
    assert report.win_rate == Decimal("1")
    assert report.promotion_recommendation == "ADVANCE_RECOMMENDED"


def test_out_of_sample_degradation_is_none_without_out_of_sample_samples() -> None:
    report = generate_evidence_report(in_sample_samples=_samples(40))
    assert report.out_of_sample_degradation is None


def test_out_of_sample_degradation_computed_when_supplied() -> None:
    in_sample = _samples(40, outcome=Decimal("1"))
    out_of_sample = _samples(40, outcome=Decimal("0.5"))
    report = generate_evidence_report(
        in_sample_samples=in_sample, out_of_sample_samples=out_of_sample
    )
    assert report.out_of_sample_degradation == Decimal("0.5")


def test_regime_dependence_none_with_a_single_regime() -> None:
    report = generate_evidence_report(in_sample_samples=_samples(40, regime="bull"))
    assert report.regime_dependence is None


def test_regime_dependence_computed_across_regimes() -> None:
    bull = _samples(20, outcome=Decimal("2"), regime="bull")
    bear = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal("-1"),
            observed_at=_T0 + timedelta(days=20 + i),
            regime="bear",
        )
        for i in range(20)
    )
    report = generate_evidence_report(in_sample_samples=bull + bear)
    assert report.regime_dependence == Decimal("3")


def test_parameter_sensitivity_none_without_perturbation_inputs() -> None:
    report = generate_evidence_report(in_sample_samples=_samples(40))
    assert report.parameter_sensitivity is None


def test_parameter_sensitivity_computed_from_supplied_expectancies() -> None:
    report = generate_evidence_report(
        in_sample_samples=_samples(40),
        parameter_sensitivity_expectancies=[
            Decimal("1"),
            Decimal("1.1"),
            Decimal("0.9"),
        ],
    )
    assert report.parameter_sensitivity is not None


def test_recommend_promotion_holds_below_minimum_sample() -> None:
    report = generate_evidence_report(
        in_sample_samples=_samples(5), min_sample_size=MIN_SAMPLE_SIZE_FOR_EVIDENCE
    )
    recommendation, reasons = recommend_promotion(
        report, min_sample_size=MIN_SAMPLE_SIZE_FOR_EVIDENCE
    )
    assert recommendation == "HOLD_RECOMMENDED"
    assert reasons


def test_recommend_promotion_rejects_non_positive_expectancy() -> None:
    report = generate_evidence_report(
        in_sample_samples=_samples(40, outcome=Decimal("0"))
    )
    recommendation, _ = recommend_promotion(report)
    assert recommendation == "REJECT_RECOMMENDED"


def test_recommend_promotion_rejects_full_out_of_sample_reversal() -> None:
    in_sample = _samples(40, outcome=Decimal("1"))
    out_of_sample = _samples(40, outcome=Decimal("-1"))
    report = generate_evidence_report(
        in_sample_samples=in_sample, out_of_sample_samples=out_of_sample
    )
    recommendation, _ = recommend_promotion(report)
    assert recommendation == "REJECT_RECOMMENDED"


def test_recommend_promotion_advances_positive_evidence() -> None:
    report = generate_evidence_report(
        in_sample_samples=_samples(40, outcome=Decimal("1"))
    )
    recommendation, _ = recommend_promotion(report)
    assert recommendation == "ADVANCE_RECOMMENDED"


def test_grade_evidence_report_marks_insufficient_sample_below_minimum() -> None:
    report = generate_evidence_report(in_sample_samples=_samples(5), min_sample_size=30)
    graded = grade_evidence_report(report, min_sample_size=30)
    assert graded.statuses["expectancy"] == "INSUFFICIENT_SAMPLE"


def test_grade_evidence_report_marks_supported_above_minimum() -> None:
    report = generate_evidence_report(
        in_sample_samples=_samples(40), min_sample_size=30
    )
    graded = grade_evidence_report(report, min_sample_size=30)
    assert graded.statuses["expectancy"] == "SUPPORTED"


def test_grade_evidence_report_excludes_non_graded_fields() -> None:
    report = generate_evidence_report(in_sample_samples=_samples(40))
    graded = grade_evidence_report(report)
    assert "sample_count" not in graded.statuses
    assert "promotion_recommendation" not in graded.statuses
