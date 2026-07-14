"""Shadow/Paper eligibility (task brief "Validation Pipeline": "Shadow
Eligibility" -> "Paper Eligibility"). Pure functions — no database
required.
"""

import pytest

from aurum_core.challenger.eligibility import (
    EligibilityAssessment,
    evaluate_paper_eligibility,
    evaluate_shadow_eligibility,
)
from aurum_core.research.promotion import PromotionAssessment
from aurum_core.research.validation import StageResult, ValidationReport, Verdict

_HEALTHY_STATE = {
    "validation_status": "validated",
    "research_status": "research_in_progress",
    "health_state": "healthy",
    "activation_state": "research_only",
}


def _clean_report(*, final_verdict: Verdict = "proceed") -> ValidationReport:
    return ValidationReport(
        stages=(StageResult(stage="holdout", verdict=final_verdict, reasons=("ok",)),),
        final_verdict=final_verdict,
        trial_family_count=1,
        contamination_status="clean",
    )


def _candidate_assessment() -> PromotionAssessment:
    return PromotionAssessment(
        recommendation="candidate_for_validation", reasons=("ok",)
    )


def test_shadow_eligible_when_every_check_passes() -> None:
    result = evaluate_shadow_eligibility(
        validation_report=_clean_report(),
        research_promotion=_candidate_assessment(),
        strategy_state=_HEALTHY_STATE,
    )
    assert result.status == "eligible"
    assert result.reason_codes == ("ALL_CHECKS_PASSED",)


def test_shadow_ineligible_when_holdout_contaminated() -> None:
    report = ValidationReport(
        stages=(StageResult(stage="holdout", verdict="proceed", reasons=("ok",)),),
        final_verdict="proceed",
        trial_family_count=1,
        contamination_status="contaminated",
    )
    result = evaluate_shadow_eligibility(
        validation_report=report,
        research_promotion=_candidate_assessment(),
        strategy_state=_HEALTHY_STATE,
    )
    assert result.status == "ineligible"
    assert "HOLDOUT_CONTAMINATED" in result.reason_codes


def test_shadow_ineligible_when_research_promotion_is_not_candidate() -> None:
    result = evaluate_shadow_eligibility(
        validation_report=_clean_report(),
        research_promotion=PromotionAssessment(
            recommendation="needs_more_evidence", reasons=("insufficient",)
        ),
        strategy_state=_HEALTHY_STATE,
    )
    assert result.status == "ineligible"
    assert "RESEARCH_PROMOTION_NOT_CANDIDATE" in result.reason_codes


def test_shadow_ineligible_when_a_stage_rejected() -> None:
    report = ValidationReport(
        stages=(StageResult(stage="robustness", verdict="reject", reasons=("bad",)),),
        final_verdict="reject",
        trial_family_count=1,
        contamination_status="clean",
    )
    result = evaluate_shadow_eligibility(
        validation_report=report,
        research_promotion=PromotionAssessment(
            recommendation="reject", reasons=("bad",)
        ),
        strategy_state=_HEALTHY_STATE,
    )
    assert result.status == "ineligible"
    assert "A_VALIDATION_STAGE_REJECTED" in result.reason_codes


def test_shadow_ineligible_when_no_strategy_state_recorded() -> None:
    result = evaluate_shadow_eligibility(
        validation_report=_clean_report(),
        research_promotion=_candidate_assessment(),
        strategy_state=None,
    )
    assert result.status == "ineligible"
    assert "NO_STRATEGY_OPERATIONAL_STATE_RECORDED" in result.reason_codes


def test_shadow_ineligible_when_strategy_health_suspended() -> None:
    result = evaluate_shadow_eligibility(
        validation_report=_clean_report(),
        research_promotion=_candidate_assessment(),
        strategy_state={**_HEALTHY_STATE, "health_state": "suspended"},
    )
    assert result.status == "ineligible"
    assert "STRATEGY_HEALTH_SUSPENDED" in result.reason_codes


def test_paper_eligible_when_shadow_eligible() -> None:
    shadow = EligibilityAssessment(
        tier="shadow", status="eligible", reason_codes=("ALL_CHECKS_PASSED",)
    )
    result = evaluate_paper_eligibility(shadow_eligibility=shadow)
    assert result.tier == "paper"
    assert result.status == "eligible"


def test_paper_ineligible_when_shadow_ineligible() -> None:
    shadow = EligibilityAssessment(
        tier="shadow", status="ineligible", reason_codes=("HOLDOUT_CONTAMINATED",)
    )
    result = evaluate_paper_eligibility(shadow_eligibility=shadow)
    assert result.tier == "paper"
    assert result.status == "ineligible"
    assert result.reason_codes == ("SHADOW_ELIGIBILITY_NOT_MET",)


def test_paper_eligibility_raises_if_given_a_non_shadow_assessment() -> None:
    paper_assessment = EligibilityAssessment(
        tier="paper", status="eligible", reason_codes=("ALL_CHECKS_PASSED",)
    )
    with pytest.raises(ValueError, match="must be a 'shadow'-tier assessment"):
        evaluate_paper_eligibility(shadow_eligibility=paper_assessment)


def test_eligibility_assessment_refuses_empty_reason_codes() -> None:
    with pytest.raises(ValueError, match="reason_codes"):
        EligibilityAssessment(tier="shadow", status="eligible", reason_codes=())
