"""`research.validation_science.repository` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.validation_science import repository
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.generation import register_validation_study
from aurum_core.research.validation_science.lifecycle_ops import expire_validation_study

_NOW = datetime.now(UTC)
D = Decimal
_STRONG_RETURNS = tuple(
    D(v) for v in ["1", "0.8", "1.2", "0.9", "1.1", "1.0", "0.95", "1.05"]
)


def _id(prefix: str = "repo-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _strong_evidence(**overrides: object) -> ValidationEvidenceInput:
    base: dict[str, object] = {
        "in_sample_returns": _STRONG_RETURNS,
        "out_of_sample_returns": _STRONG_RETURNS,
        "walk_forward_start": _NOW - timedelta(days=365),
        "walk_forward_end": _NOW,
    }
    base.update(overrides)
    return ValidationEvidenceInput(**base)  # type: ignore[arg-type]


_TARGET_ID = _id("repo-target")
_VALIDATED = register_validation_study(
    target_type="hypothesis",
    target_id=_TARGET_ID,
    evidence=_strong_evidence(),
    rng=SeededRng(seed=1),
    at=_NOW,
)
assert _VALIDATED.study.outcome == "validated"

_REJECTED_TARGET_ID = _id("repo-target")
_REJECTED = register_validation_study(
    target_type="hypothesis",
    target_id=_REJECTED_TARGET_ID,
    evidence=_strong_evidence(look_ahead_safe=False),
    rng=SeededRng(seed=1),
    at=_NOW,
)
assert _REJECTED.study.outcome == "rejected"

_SUPERSESSION_TARGET_ID = _id("repo-target")
_SUPERSEDED_FIRST = register_validation_study(
    target_type="hypothesis",
    target_id=_SUPERSESSION_TARGET_ID,
    evidence=_strong_evidence(),
    rng=SeededRng(seed=1),
    at=_NOW,
)
_SUPERSEDING_SECOND = register_validation_study(
    target_type="hypothesis",
    target_id=_SUPERSESSION_TARGET_ID,
    evidence=_strong_evidence(),
    rng=SeededRng(seed=2),
    at=_NOW + timedelta(seconds=1),
)


# --- insert_validation_study / get_validation_study_row / assemble_validation_study ------


def test_insert_validation_study_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="validation_study_id"):
        repository.insert_validation_study(
            validation_study_id="   ",
            target_type="hypothesis",
            target_id=_id(),
            version=1,
            parameters_version="v1",
            overall_validation_score=D("0.5"),
            assessments={},
            outcome="validated",
            reasoning="test",
            created_at=_NOW,
        )


def test_insert_validation_study_rejects_score_out_of_range() -> None:
    with pytest.raises(ValueError, match="overall_validation_score"):
        repository.insert_validation_study(
            validation_study_id=_id(),
            target_type="hypothesis",
            target_id=_id(),
            version=1,
            parameters_version="v1",
            overall_validation_score=D("1.5"),
            assessments={},
            outcome="validated",
            reasoning="test",
            created_at=_NOW,
        )


def test_insert_validation_study_rejects_nonpositive_version() -> None:
    with pytest.raises(ValueError, match="version"):
        repository.insert_validation_study(
            validation_study_id=_id(),
            target_type="hypothesis",
            target_id=_id(),
            version=0,
            parameters_version="v1",
            overall_validation_score=D("0.5"),
            assessments={},
            outcome="validated",
            reasoning="test",
            created_at=_NOW,
        )


def test_insert_validation_study_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        repository.insert_validation_study(
            validation_study_id=_id(),
            target_type="hypothesis",
            target_id=_id(),
            version=1,
            parameters_version="v1",
            overall_validation_score=D("0.5"),
            assessments={},
            outcome="validated",
            reasoning="test",
            created_at=datetime(2024, 1, 1),
        )


def test_insert_validation_study_duplicate_id_raises() -> None:
    duplicate_id = _id()
    repository.insert_validation_study(
        validation_study_id=duplicate_id,
        target_type="hypothesis",
        target_id=_id(),
        version=1,
        parameters_version="v1",
        overall_validation_score=D("0.5"),
        assessments={},
        outcome="validated",
        reasoning="test",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateValidationStudyError):
        repository.insert_validation_study(
            validation_study_id=duplicate_id,
            target_type="hypothesis",
            target_id=_id(),
            version=1,
            parameters_version="v1",
            overall_validation_score=D("0.5"),
            assessments={},
            outcome="validated",
            reasoning="test",
            created_at=_NOW,
        )


def test_assemble_validation_study_raises_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_validation_study(f"nonexistent-{uuid4().hex[:12]}")


def test_assemble_validation_study_resolves_status_from_events() -> None:
    assembled = repository.assemble_validation_study(
        _VALIDATED.study.validation_study_id
    )
    assert assembled.status == "validated"


def test_assemble_validation_study_assessments_round_trip_as_decimal() -> None:
    assembled = repository.assemble_validation_study(
        _VALIDATED.study.validation_study_id
    )
    assert all(isinstance(v, Decimal) for v in assembled.assessments.values())


# --- list / get queries on ValidationStudy ------


def test_list_all_validation_studies_includes_known_studies() -> None:
    all_ids = {s.validation_study_id for s in repository.list_all_validation_studies()}
    assert _VALIDATED.study.validation_study_id in all_ids
    assert _REJECTED.study.validation_study_id in all_ids


def test_list_validation_studies_by_status_filters_correctly() -> None:
    rejected = repository.list_validation_studies_by_status("rejected")
    assert all(s.status == "rejected" for s in rejected)
    assert _REJECTED.study.validation_study_id in {
        s.validation_study_id for s in rejected
    }


def test_list_validation_studies_for_target_returns_every_version() -> None:
    studies = repository.list_validation_studies_for_target(
        target_type="hypothesis", target_id=_SUPERSESSION_TARGET_ID
    )
    assert [s.version for s in studies] == [1, 2]


def test_get_latest_validation_study_for_target_returns_highest_version() -> None:
    latest = repository.get_latest_validation_study_for_target(
        target_type="hypothesis", target_id=_SUPERSESSION_TARGET_ID
    )
    assert latest is not None
    assert latest.version == 2


def test_get_latest_validation_study_for_target_none_for_unknown_target() -> None:
    latest = repository.get_latest_validation_study_for_target(
        target_type="hypothesis", target_id=f"nonexistent-{uuid4().hex[:12]}"
    )
    assert latest is None


def test_get_latest_validation_study_returns_a_study() -> None:
    latest = repository.get_latest_validation_study()
    assert latest is not None


def test_get_current_validation_study_for_target_skips_superseded() -> None:
    current = repository.get_current_validation_study_for_target(
        target_type="hypothesis", target_id=_SUPERSESSION_TARGET_ID
    )
    assert current is not None
    assert current.validation_study_id == _SUPERSEDING_SECOND.study.validation_study_id


def test_get_current_validation_study_for_target_none_for_rejected_only() -> None:
    current = repository.get_current_validation_study_for_target(
        target_type="hypothesis", target_id=_REJECTED_TARGET_ID
    )
    assert current is None


def test_get_validation_study_by_version_returns_matching_version() -> None:
    study = repository.get_validation_study_by_version(
        target_type="hypothesis", target_id=_SUPERSESSION_TARGET_ID, version=1
    )
    assert study is not None
    assert study.validation_study_id == _SUPERSEDED_FIRST.study.validation_study_id


def test_get_validation_study_by_version_none_for_unknown_version() -> None:
    study = repository.get_validation_study_by_version(
        target_type="hypothesis", target_id=_SUPERSESSION_TARGET_ID, version=999
    )
    assert study is None


def test_list_validation_studies_by_outcome_filters_correctly() -> None:
    validated = repository.list_validation_studies_by_outcome("validated")
    assert all(s.outcome == "validated" for s in validated)


def test_list_validated_studies_only_returns_validated_outcome() -> None:
    studies = repository.list_validated_studies()
    assert all(s.outcome == "validated" for s in studies)


def test_list_rejected_studies_only_returns_rejected_outcome() -> None:
    studies = repository.list_rejected_studies()
    assert all(s.outcome == "rejected" for s in studies)


def test_list_expired_studies_only_returns_expired_status() -> None:
    target_id = _id("repo-target")
    result = register_validation_study(
        target_type="hypothesis",
        target_id=target_id,
        evidence=_strong_evidence(),
        rng=SeededRng(seed=1),
        at=_NOW,
    )
    expire_validation_study(
        validation_study_id=result.study.validation_study_id, at=_NOW, reason="stale"
    )
    expired = repository.list_expired_studies()
    assert all(s.status == "expired" for s in expired)
    assert result.study.validation_study_id in {s.validation_study_id for s in expired}


# --- ValidationResult ------


def test_insert_validation_result_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="validation_result_id"):
        repository.insert_validation_result(
            validation_result_id="  ",
            validation_study_id=_id(),
            metric_type="sharpe_ratio",
            value=D("1"),
            narrative="x",
            created_at=_NOW,
        )


def test_insert_validation_result_duplicate_id_raises() -> None:
    duplicate_id = _id()
    repository.insert_validation_result(
        validation_result_id=duplicate_id,
        validation_study_id=_id(),
        metric_type="sharpe_ratio",
        value=D("1"),
        narrative="x",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateValidationResultError):
        repository.insert_validation_result(
            validation_result_id=duplicate_id,
            validation_study_id=_id(),
            metric_type="sharpe_ratio",
            value=D("1"),
            narrative="x",
            created_at=_NOW,
        )


def test_assemble_validation_result_raises_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        repository.assemble_validation_result(f"nonexistent-{uuid4().hex[:12]}")


def test_assemble_validation_result_allows_null_value() -> None:
    result_id = _id()
    repository.insert_validation_result(
        validation_result_id=result_id,
        validation_study_id=_id(),
        metric_type="exposure",
        value=None,
        narrative="undefined",
        created_at=_NOW,
    )
    assembled = repository.assemble_validation_result(result_id)
    assert assembled.value is None


def test_list_results_for_study_returns_fourteen_rows() -> None:
    results = repository.list_results_for_study(_VALIDATED.study.validation_study_id)
    assert len(results) == 14


def test_get_result_by_metric_type_finds_matching_row() -> None:
    result = repository.get_result_by_metric_type(
        _VALIDATED.study.validation_study_id, "sharpe_ratio"
    )
    assert result is not None
    assert result.metric_type == "sharpe_ratio"


def test_get_result_by_metric_type_none_for_unknown_type() -> None:
    result = repository.get_result_by_metric_type(
        _VALIDATED.study.validation_study_id, "not_a_metric"
    )
    assert result is None


# --- ValidationScore ------


def test_insert_validation_score_duplicate_id_raises() -> None:
    duplicate_id = _id()
    repository.insert_validation_score(
        validation_score_id=duplicate_id,
        validation_study_id=_id(),
        dimension_type="overall",
        value=D("0.5"),
        narrative="x",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateValidationScoreError):
        repository.insert_validation_score(
            validation_score_id=duplicate_id,
            validation_study_id=_id(),
            dimension_type="overall",
            value=D("0.5"),
            narrative="x",
            created_at=_NOW,
        )


def test_list_scores_for_study_returns_eight_rows() -> None:
    scores = repository.list_scores_for_study(_VALIDATED.study.validation_study_id)
    assert len(scores) == 8


def test_get_score_by_dimension_type_finds_matching_row() -> None:
    score = repository.get_score_by_dimension_type(
        _VALIDATED.study.validation_study_id, "overall"
    )
    assert score is not None
    assert score.dimension_type == "overall"


def test_get_score_by_dimension_type_none_for_unknown_dimension() -> None:
    score = repository.get_score_by_dimension_type(
        _VALIDATED.study.validation_study_id, "not_a_dimension"
    )
    assert score is None


# --- ValidationEvidence ------


def test_insert_validation_evidence_duplicate_id_raises() -> None:
    duplicate_id = _id()
    repository.insert_validation_evidence(
        validation_evidence_id=duplicate_id,
        validation_study_id=_id(),
        category="bias",
        evidence_type="look_ahead_bias",
        value=None,
        detected=False,
        narrative="x",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateValidationEvidenceError):
        repository.insert_validation_evidence(
            validation_evidence_id=duplicate_id,
            validation_study_id=_id(),
            category="bias",
            evidence_type="look_ahead_bias",
            value=None,
            detected=False,
            narrative="x",
            created_at=_NOW,
        )


def test_list_evidence_for_study_returns_twenty_one_rows() -> None:
    evidence = repository.list_evidence_for_study(_VALIDATED.study.validation_study_id)
    assert len(evidence) == 21


def test_list_evidence_by_category_filters_correctly() -> None:
    bias_evidence = repository.list_evidence_by_category(
        _VALIDATED.study.validation_study_id, "bias"
    )
    assert len(bias_evidence) == 7
    assert all(e.category == "bias" for e in bias_evidence)


# --- ValidationSnapshot ------


def test_insert_validation_snapshot_duplicate_id_raises() -> None:
    duplicate_id = _id()
    study_id = _id()
    repository.insert_validation_snapshot(
        validation_snapshot_id=duplicate_id,
        validation_study_id=study_id,
        summary="s",
        statistical_findings="s",
        bias_findings="s",
        robustness_findings="s",
        failure_conditions="s",
        confidence_assessment="s",
        recommendation="s",
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateValidationSnapshotError):
        repository.insert_validation_snapshot(
            validation_snapshot_id=duplicate_id,
            validation_study_id=_id(),
            summary="s",
            statistical_findings="s",
            bias_findings="s",
            robustness_findings="s",
            failure_conditions="s",
            confidence_assessment="s",
            recommendation="s",
            created_at=_NOW,
        )


def test_get_snapshot_for_study_returns_the_snapshot() -> None:
    snapshot = repository.get_snapshot_for_study(_VALIDATED.study.validation_study_id)
    assert snapshot is not None
    assert snapshot.validation_study_id == _VALIDATED.study.validation_study_id


def test_get_snapshot_for_study_none_for_unknown_study() -> None:
    snapshot = repository.get_snapshot_for_study(f"nonexistent-{uuid4().hex[:12]}")
    assert snapshot is None


# --- ValidationHistory ------


def test_insert_validation_history_duplicate_id_raises() -> None:
    duplicate_id = _id()
    repository.insert_validation_history(
        validation_history_id=duplicate_id,
        target_type="hypothesis",
        target_id=_id(),
        previous_validation_study_id=_id(),
        new_validation_study_id=_id(),
        previous_score=D("0.5"),
        new_score=D("0.6"),
        previous_outcome="validated",
        new_outcome="validated",
        new_version=2,
        recorded_at=_NOW,
    )
    with pytest.raises(repository.DuplicateValidationHistoryError):
        repository.insert_validation_history(
            validation_history_id=duplicate_id,
            target_type="hypothesis",
            target_id=_id(),
            previous_validation_study_id=_id(),
            new_validation_study_id=_id(),
            previous_score=D("0.5"),
            new_score=D("0.6"),
            previous_outcome="validated",
            new_outcome="validated",
            new_version=2,
            recorded_at=_NOW,
        )


def test_list_history_for_target_records_the_supersession() -> None:
    history = repository.list_history_for_target(
        target_type="hypothesis", target_id=_SUPERSESSION_TARGET_ID
    )
    assert len(history) == 1
    assert (
        history[0].previous_validation_study_id
        == _SUPERSEDED_FIRST.study.validation_study_id
    )
    assert (
        history[0].new_validation_study_id
        == _SUPERSEDING_SECOND.study.validation_study_id
    )


def test_list_history_for_target_empty_for_never_superseded_target() -> None:
    history = repository.list_history_for_target(
        target_type="hypothesis", target_id=_TARGET_ID
    )
    assert history == ()


# --- ValidationReport ------


def test_insert_validation_report_duplicate_id_raises() -> None:
    duplicate_id = _id()
    repository.insert_validation_report(
        validation_report_id=duplicate_id,
        validation_study_id=_id(),
        report_text="text",
        metrics_summary={},
        scores_summary={},
        evidence_summary={},
        created_at=_NOW,
    )
    with pytest.raises(repository.DuplicateValidationReportError):
        repository.insert_validation_report(
            validation_report_id=duplicate_id,
            validation_study_id=_id(),
            report_text="text",
            metrics_summary={},
            scores_summary={},
            evidence_summary={},
            created_at=_NOW,
        )


def test_get_report_for_study_returns_the_report() -> None:
    report = repository.get_report_for_study(_VALIDATED.study.validation_study_id)
    assert report is not None
    assert report.report_text


def test_get_report_for_study_none_for_unknown_study() -> None:
    report = repository.get_report_for_study(f"nonexistent-{uuid4().hex[:12]}")
    assert report is None


def test_report_metrics_summary_round_trips_none_values() -> None:
    report = repository.get_report_for_study(_VALIDATED.study.validation_study_id)
    assert report is not None
    assert "exposure" in report.metrics_summary
