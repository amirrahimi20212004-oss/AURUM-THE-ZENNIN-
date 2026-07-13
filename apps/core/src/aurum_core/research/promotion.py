"""Research-progression promotion recommendation (`docs/27` §8;
Milestone 11 Part E). Deliberately distinct from `docs/15` §8.1's live
promotion state machine (`registered -> validated -> shadow ->
challenger -> champion`) and from this framework's own per-stage
`Verdict` (`proceed | revise | reject | insufficient_evidence`) — a
higher-level, four-outcome synthesis of an entire `ValidationReport`,
with **no path to a live-approval-equivalent state** anywhere (NG-06,
`docs/01` §5: no autonomous promotion, ever).
"""

from dataclasses import dataclass
from typing import Literal

from aurum_core.research.validation import ValidationReport

PromotionRecommendation = Literal[
    "continue_research", "needs_more_evidence", "candidate_for_validation", "reject"
]

_RECOMMENDATION_DESCRIPTIONS: dict[PromotionRecommendation, str] = {
    "continue_research": "every stage run so far reached proceed; further stages remain",
    "needs_more_evidence": "a stage reported insufficient_evidence or revise — nothing has failed outright",
    "candidate_for_validation": (
        "every docs/15 §7 stage this framework runs, through holdout, reached proceed — "
        "docs/15 §8.2's written review and human sign-off still gate actual promotion"
    ),
    "reject": "a stage reported reject, or the family's holdout region is contaminated",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class PromotionAssessment:
    recommendation: PromotionRecommendation
    reasons: tuple[str, ...]


def recommend_promotion(report: ValidationReport) -> PromotionAssessment:
    """`docs/27` §8. Pure function of an already-computed `ValidationReport`
    — never re-runs a stage, never consults anything `report` does not
    already carry (`docs/15` §7's "generated from tracker records only",
    applied one level up)."""
    stage_reasons = tuple(reason for stage in report.stages for reason in stage.reasons)

    if report.contamination_status == "contaminated":
        return PromotionAssessment(
            recommendation="reject",
            reasons=(
                "holdout region contaminated (docs/15 §5.4)",
                *stage_reasons,
            ),
        )
    if any(stage.verdict == "reject" for stage in report.stages):
        return PromotionAssessment(recommendation="reject", reasons=stage_reasons)
    if any(
        stage.verdict in ("revise", "insufficient_evidence") for stage in report.stages
    ):
        return PromotionAssessment(
            recommendation="needs_more_evidence", reasons=stage_reasons
        )
    if any(stage.stage == "holdout" for stage in report.stages):
        return PromotionAssessment(
            recommendation="candidate_for_validation", reasons=stage_reasons
        )
    return PromotionAssessment(
        recommendation="continue_research", reasons=stage_reasons
    )


def describe_recommendation(recommendation: PromotionRecommendation) -> str:
    return _RECOMMENDATION_DESCRIPTIONS[recommendation]
