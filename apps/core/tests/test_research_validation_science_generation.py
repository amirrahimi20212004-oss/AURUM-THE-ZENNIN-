"""`research.validation_science.generation.register_validation_study`
tests. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.validation_science.bias import KNOWN_BIAS_TYPES
from aurum_core.research.validation_science.events import list_events_for_study
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.generation import register_validation_study
from aurum_core.research.validation_science.metrics import KNOWN_VALIDATION_METRIC_TYPES
from aurum_core.research.validation_science.overfitting import (
    KNOWN_OVERFITTING_METRIC_TYPES,
)
from aurum_core.research.validation_science.repository import (
    DuplicateValidationStudyError,
    assemble_validation_study,
)
from aurum_core.research.validation_science.robustness import (
    KNOWN_ROBUSTNESS_DIMENSION_TYPES,
)
from aurum_core.research.validation_science.scientific_tests import (
    KNOWN_SCIENTIFIC_TEST_TYPES,
)

_NOW = datetime.now(UTC)
D = Decimal

_STRONG_RETURNS = tuple(
    D(v) for v in ["1", "0.8", "1.2", "0.9", "1.1", "1.0", "0.95", "1.05"]
)


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _validated_evidence(**overrides: object) -> ValidationEvidenceInput:
    base: dict[str, object] = {
        "in_sample_returns": _STRONG_RETURNS,
        "out_of_sample_returns": _STRONG_RETURNS,
        "regime_labels": ("trend",) * 8,
        "parameter_values": (D("1.0"), D("1.01"), D("0.99")),
        "trial_count": 1,
        "walk_forward_start": _NOW - timedelta(days=365),
        "walk_forward_end": _NOW,
    }
    base.update(overrides)
    return ValidationEvidenceInput(**base)  # type: ignore[arg-type]


def test_register_raises_value_error_for_unknown_target_type() -> None:
    with pytest.raises(ValueError, match="target_type"):
        register_validation_study(
            target_type="not_a_type",
            target_id="whatever",
            evidence=_validated_evidence(),
            rng=SeededRng(seed=1),
            at=_NOW,
        )


def test_register_raises_lookup_error_for_unknown_edge_target() -> None:
    with pytest.raises(LookupError):
        register_validation_study(
            target_type="edge",
            target_id=f"nonexistent-{uuid4().hex[:12]}",
            evidence=_validated_evidence(),
            rng=SeededRng(seed=1),
            at=_NOW,
        )


def test_register_validated_outcome_for_strong_clean_evidence() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.outcome == "validated"
    assert result.study.status == "validated"


def test_register_conditionally_validated_for_non_critical_bias() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(survivorship_safe=False),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.outcome == "conditionally_validated"
    assert result.study.status == "conditionally_validated"


def test_register_rejected_for_critical_bias() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(look_ahead_safe=False),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.outcome == "rejected"
    assert result.study.status == "rejected"


def test_register_writes_all_fourteen_results() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert len(result.results) == 14
    assert {r.metric_type for r in result.results} == KNOWN_VALIDATION_METRIC_TYPES


def test_register_writes_all_eight_scores() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert len(result.scores) == 8
    assert {s.dimension_type for s in result.scores} == KNOWN_ROBUSTNESS_DIMENSION_TYPES


def test_register_writes_twenty_one_evidence_rows() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert len(result.evidence) == 21
    bias_rows = [e for e in result.evidence if e.category == "bias"]
    overfitting_rows = [e for e in result.evidence if e.category == "overfitting"]
    scientific_rows = [e for e in result.evidence if e.category == "scientific_test"]
    assert {e.evidence_type for e in bias_rows} == KNOWN_BIAS_TYPES
    assert {e.evidence_type for e in overfitting_rows} == KNOWN_OVERFITTING_METRIC_TYPES
    assert {e.evidence_type for e in scientific_rows} == KNOWN_SCIENTIFIC_TEST_TYPES


def test_register_writes_exactly_one_snapshot_and_report() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.snapshot.validation_study_id == result.study.validation_study_id
    assert result.report.validation_study_id == result.study.validation_study_id
    assert result.report.report_text
    assert set(result.report.metrics_summary.keys()) == KNOWN_VALIDATION_METRIC_TYPES


def test_register_snapshot_sections_are_all_nonempty() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    snapshot = result.snapshot
    assert snapshot.summary
    assert snapshot.statistical_findings
    assert snapshot.bias_findings
    assert snapshot.robustness_findings
    assert snapshot.failure_conditions
    assert snapshot.confidence_assessment
    assert snapshot.recommendation


def test_register_first_version_is_one() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.version == 1


def test_register_second_call_for_same_target_increments_version() -> None:
    target_id = _id("gen-hyp")
    first = register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    second = register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_validated_evidence(),
        rng=SeededRng(seed=2),
        at=_NOW + timedelta(seconds=1),
    )
    assert first.study.version == 1
    assert second.study.version == 2


def test_register_second_call_supersedes_first_when_first_still_current() -> None:
    target_id = _id("gen-hyp")
    first = register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_validated_evidence(),
        rng=SeededRng(seed=2),
        at=_NOW + timedelta(seconds=1),
    )
    first_refreshed = assemble_validation_study(first.study.validation_study_id)
    assert first_refreshed.status == "superseded"


def test_register_rejected_prior_is_never_marked_superseded() -> None:
    target_id = _id("gen-hyp")
    first = register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_validated_evidence(look_ahead_safe=False),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_validated_evidence(),
        rng=SeededRng(seed=2),
        at=_NOW + timedelta(seconds=1),
    )
    first_refreshed = assemble_validation_study(first.study.validation_study_id)
    assert first_refreshed.status == "rejected"


def test_register_explicit_validation_study_id_is_used() -> None:
    explicit_id = _id("explicit-study")
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
        validation_study_id=explicit_id,
    )
    assert result.study.validation_study_id == explicit_id


def test_register_duplicate_validation_study_id_raises() -> None:
    explicit_id = _id("dup-study")
    register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
        validation_study_id=explicit_id,
    )
    with pytest.raises(DuplicateValidationStudyError):
        register_validation_study(
            target_type="hypothesis",
            target_id=_id("gen-hyp"),
            evidence=_validated_evidence(),
            rng=SeededRng(seed=1),
            at=_NOW,
            validation_study_id=explicit_id,
        )


def test_register_deterministic_score_for_same_seed_and_evidence() -> None:
    evidence = _validated_evidence()
    first = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=evidence,
        rng=SeededRng(seed=99),
        at=_NOW,
    )
    second = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=evidence,
        rng=SeededRng(seed=99),
        at=_NOW,
    )
    assert first.study.overall_validation_score == second.study.overall_validation_score


def test_register_rejected_outcome_fires_validation_rejected_event() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(look_ahead_safe=False),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    kinds = {e.kind for e in list_events_for_study(result.study.validation_study_id)}
    assert "ValidationCreated" in kinds
    assert "ValidationCompleted" in kinds
    assert "ValidationRejected" in kinds


def test_register_validated_outcome_fires_validation_passed_event() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    kinds = {e.kind for e in list_events_for_study(result.study.validation_study_id)}
    assert "ValidationPassed" in kinds


def test_register_conditionally_validated_fires_conditionally_passed_event() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=_validated_evidence(survivorship_safe=False),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    kinds = {e.kind for e in list_events_for_study(result.study.validation_study_id)}
    assert "ValidationConditionallyPassed" in kinds


def test_register_portfolio_recommendation_target_works_end_to_end() -> None:
    result = register_validation_study(
        target_type="portfolio_recommendation",
        target_id=_id("gen-rec"),
        evidence=_validated_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.target_type == "portfolio_recommendation"


def test_register_with_no_walk_forward_structure_still_completes() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=ValidationEvidenceInput(in_sample_returns=_STRONG_RETURNS),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert result.study.outcome in ("validated", "conditionally_validated", "rejected")


def test_register_with_completely_empty_evidence_still_completes() -> None:
    result = register_validation_study(
        target_type="hypothesis",
        target_id=_id("gen-hyp"),
        evidence=ValidationEvidenceInput(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    assert len(result.results) == 14
    assert len(result.scores) == 8
    assert len(result.evidence) == 21


def test_register_raises_for_non_utc_datetime() -> None:
    naive = datetime(2024, 1, 1)
    with pytest.raises(ValueError, match="timezone-aware"):
        register_validation_study(
            target_type="hypothesis",
            target_id=_id("gen-hyp"),
            evidence=_validated_evidence(),
            rng=SeededRng(seed=1),
            at=naive,
        )
