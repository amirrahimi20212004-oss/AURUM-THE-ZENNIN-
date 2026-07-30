"""Validation Reports (`docs/75` §9-§11, ADR-0059) -- the structured,
machine-readable artefact, and proof every section is copied from an
earlier stage rather than recomputed."""

from datetime import timedelta

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.validation_intelligence.decision import decide
from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.explanation import explain_validation
from aurum_core.validation_intelligence.identifiers import derive_report_id
from aurum_core.validation_intelligence.reports import (
    ValidationReport,
    build_validation_report,
)
from aurum_core.validation_intelligence.robustness import run_robustness_testing
from aurum_core.validation_intelligence.sensitivity import run_sensitivity_analysis
from aurum_core.validation_intelligence.statistical import run_statistical_validation
from aurum_core.validation_intelligence.walkforward import run_walk_forward_validation
from support.validation_intelligence_fixtures import NOW, make_hypothesis, make_series

_HYP = make_hypothesis()
_ALTERNATING: list[str | None] = [str(v) for v in ([1, -1] * 20)]


def _report(
    magnitudes: list[str | None], validation_id: str = "val-test"
) -> ValidationReport:
    bundle = build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(magnitudes),
        walk_forward_start=NOW,
        walk_forward_end=NOW + timedelta(days=365),
    )
    rng = SeededRng(seed=1)
    statistical = run_statistical_validation(bundle.evidence, rng=rng)
    walk_forward = run_walk_forward_validation(
        bundle.evidence,
        start=NOW,
        end=NOW + timedelta(days=365),
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
        rolling_window_size=3,
        fold_count=4,
    )
    robustness = run_robustness_testing(bundle.evidence, rng=rng)
    sensitivity = run_sensitivity_analysis(bundle.evidence, rng=rng)
    decision = decide(
        evidence=bundle.evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    return build_validation_report(
        validation_id=validation_id,
        hypothesis_id=_HYP.hypothesis_id,
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
        explanation=explanation,
    )


# --- required sections ---------------------------------------------------------


def test_report_carries_a_summary() -> None:
    report = _report(_ALTERNATING)
    assert report.summary is not None


def test_report_carries_statistical_metrics() -> None:
    report = _report(_ALTERNATING)
    assert len(report.statistical_metrics) == 14


def test_report_carries_robustness_scores() -> None:
    report = _report(_ALTERNATING)
    assert "overall" in report.robustness_scores


def test_report_carries_a_sensitivity_class() -> None:
    report = _report(_ALTERNATING)
    assert report.sensitivity_class in {"stable", "sensitive", "overfit_risk"}


def test_report_carries_the_full_explanation() -> None:
    report = _report(_ALTERNATING)
    assert report.explanation is not None


# --- summary fields --------------------------------------------------------------


def test_summary_carries_the_hypothesis_id() -> None:
    report = _report(_ALTERNATING)
    assert report.summary.hypothesis_id == _HYP.hypothesis_id


def test_summary_outcome_matches_the_decision() -> None:
    bundle = build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(_ALTERNATING),
        walk_forward_start=NOW,
        walk_forward_end=NOW + timedelta(days=365),
    )
    rng = SeededRng(seed=1)
    statistical = run_statistical_validation(bundle.evidence, rng=rng)
    walk_forward = run_walk_forward_validation(
        bundle.evidence,
        start=NOW,
        end=NOW + timedelta(days=365),
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
        rolling_window_size=3,
        fold_count=4,
    )
    robustness = run_robustness_testing(bundle.evidence, rng=rng)
    sensitivity = run_sensitivity_analysis(bundle.evidence, rng=rng)
    decision = decide(
        evidence=bundle.evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    report = _report(_ALTERNATING)
    assert report.summary.outcome == decision.outcome


def test_summary_sample_size_matches_statistical_result() -> None:
    report = _report(_ALTERNATING)
    assert report.summary.sample_size == len(_ALTERNATING)


def test_summary_in_sample_count_matches_walk_forward_result() -> None:
    report = _report(_ALTERNATING)
    assert report.summary.in_sample_count == len(_ALTERNATING)


def test_summary_out_of_sample_count_defaults_to_zero() -> None:
    report = _report(_ALTERNATING)
    assert report.summary.out_of_sample_count == 0


# --- failure reasons: absent for validated, present otherwise ----------------------


def test_validated_report_has_no_failure_reasons() -> None:
    report = _report([str(v) for v in [2, 1, 3, 2, 1] * 10])
    if report.summary.outcome == "validated":
        assert report.failure_reasons == ()


def test_rejected_report_has_failure_reasons() -> None:
    report = _report([])
    assert report.summary.outcome == "rejected"
    assert report.failure_reasons


def test_failure_reasons_match_the_explanation_evidence_when_present() -> None:
    report = _report([])
    assert report.failure_reasons == report.explanation.supporting_evidence


# --- identity ----------------------------------------------------------------------


def test_report_id_is_derived_from_the_validation_id() -> None:
    report = _report(_ALTERNATING, validation_id="val-xyz")
    assert report.report_id == derive_report_id(validation_id="val-xyz")


def test_report_carries_the_validation_id() -> None:
    report = _report(_ALTERNATING, validation_id="val-xyz")
    assert report.validation_id == "val-xyz"


def test_different_validation_ids_produce_different_report_ids() -> None:
    first = _report(_ALTERNATING, validation_id="val-a")
    second = _report(_ALTERNATING, validation_id="val-b")
    assert first.report_id != second.report_id


# --- determinism and immutability ---------------------------------------------------


def test_report_is_deterministic() -> None:
    first = _report(_ALTERNATING)
    second = _report(_ALTERNATING)
    assert first == second


def test_report_is_frozen() -> None:
    report = _report(_ALTERNATING)
    with pytest.raises(AttributeError):
        report.sensitivity_class = "stable"  # type: ignore[misc]


def test_summary_is_frozen() -> None:
    report = _report(_ALTERNATING)
    with pytest.raises(AttributeError):
        report.summary.outcome = "validated"  # type: ignore[misc]


def test_empty_evidence_still_produces_a_report() -> None:
    report = _report([])
    assert report.report_id
    assert report.summary.sample_size == 0
