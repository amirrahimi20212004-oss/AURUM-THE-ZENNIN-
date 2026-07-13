"""`research.promotion` — `docs/27` §8 promotion recommendation. Pure,
no database required (operates only on an already-constructed
`ValidationReport`).
"""

from aurum_core.research.promotion import (
    PromotionRecommendation,
    describe_recommendation,
    recommend_promotion,
)
from aurum_core.research.validation import StageResult, ValidationReport

_ALL_RECOMMENDATIONS: tuple[PromotionRecommendation, ...] = (
    "continue_research",
    "needs_more_evidence",
    "candidate_for_validation",
    "reject",
)


def _report(
    *,
    stages: tuple[StageResult, ...],
    contamination_status: str = "clean",
) -> ValidationReport:
    return ValidationReport(
        stages=stages,
        final_verdict=stages[-1].verdict if stages else "insufficient_evidence",
        trial_family_count=1,
        contamination_status=contamination_status,  # type: ignore[arg-type]
    )


def _stage(stage: str, verdict: str, reasons: tuple[str, ...] = ("x",)) -> StageResult:
    return StageResult(stage=stage, verdict=verdict, reasons=reasons)  # type: ignore[arg-type]


def test_contamination_always_rejects_regardless_of_stage_verdicts() -> None:
    report = _report(
        stages=(_stage("feasibility", "proceed"),), contamination_status="contaminated"
    )
    assessment = recommend_promotion(report)
    assert assessment.recommendation == "reject"


def test_any_reject_stage_rejects() -> None:
    report = _report(
        stages=(_stage("feasibility", "proceed"), _stage("robustness", "reject"))
    )
    assessment = recommend_promotion(report)
    assert assessment.recommendation == "reject"


def test_revise_stage_maps_to_needs_more_evidence() -> None:
    report = _report(
        stages=(_stage("feasibility", "proceed"), _stage("walk_forward", "revise"))
    )
    assessment = recommend_promotion(report)
    assert assessment.recommendation == "needs_more_evidence"


def test_insufficient_evidence_stage_maps_to_needs_more_evidence() -> None:
    report = _report(
        stages=(
            _stage("feasibility", "proceed"),
            _stage("in_sample_exploration", "insufficient_evidence"),
        )
    )
    assessment = recommend_promotion(report)
    assert assessment.recommendation == "needs_more_evidence"


def test_all_proceed_without_holdout_continues_research() -> None:
    report = _report(
        stages=(
            _stage("feasibility", "proceed"),
            _stage("in_sample_exploration", "proceed"),
        )
    )
    assessment = recommend_promotion(report)
    assert assessment.recommendation == "continue_research"


def test_all_proceed_through_holdout_is_candidate_for_validation() -> None:
    report = _report(
        stages=(
            _stage("feasibility", "proceed"),
            _stage("in_sample_exploration", "proceed"),
            _stage("out_of_sample", "proceed"),
            _stage("walk_forward", "proceed"),
            _stage("robustness", "proceed"),
            _stage("multiplicity_accounting", "proceed"),
            _stage("holdout", "proceed"),
        )
    )
    assessment = recommend_promotion(report)
    assert assessment.recommendation == "candidate_for_validation"


def test_empty_stages_defaults_to_continue_research() -> None:
    report = _report(stages=())
    assessment = recommend_promotion(report)
    assert assessment.recommendation == "continue_research"


def test_reasons_are_aggregated_from_every_stage() -> None:
    report = _report(
        stages=(
            _stage("feasibility", "proceed", reasons=("data present",)),
            _stage("robustness", "reject", reasons=("artifacts missing",)),
        )
    )
    assessment = recommend_promotion(report)
    assert "data present" in assessment.reasons
    assert "artifacts missing" in assessment.reasons


def test_every_recommendation_has_a_description() -> None:
    for recommendation in _ALL_RECOMMENDATIONS:
        description = describe_recommendation(recommendation)
        assert isinstance(description, str)
        assert description


def test_no_live_approved_state_exists_in_the_outcome_set() -> None:
    """NG-06: no path to a live-approval-equivalent state. This is a
    structural property of the closed `PromotionRecommendation` Literal
    — the four known values are the entire universe of outputs, none of
    which mentions live/champion/challenger/approved."""
    forbidden_substrings = ("live", "champion", "challenger", "approved")
    for recommendation in _ALL_RECOMMENDATIONS:
        lowered = recommendation.lower()
        assert not any(bad in lowered for bad in forbidden_substrings)


def test_recommendation_is_always_one_of_the_four_outcomes_across_many_reports() -> (
    None
):
    scenarios = [
        (),
        (_stage("feasibility", "reject"),),
        (_stage("feasibility", "proceed"), _stage("in_sample_exploration", "proceed")),
        (
            _stage("feasibility", "proceed"),
            _stage("in_sample_exploration", "insufficient_evidence"),
        ),
        (_stage("feasibility", "proceed"), _stage("in_sample_exploration", "revise")),
        (
            _stage("feasibility", "proceed"),
            _stage("holdout", "proceed"),
        ),
    ]
    for stages in scenarios:
        report = _report(stages=stages) if stages else _report(stages=())
        assessment = recommend_promotion(report)
        assert assessment.recommendation in _ALL_RECOMMENDATIONS
