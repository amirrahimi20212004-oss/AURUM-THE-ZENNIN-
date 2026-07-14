"""Shadow/Paper eligibility (task brief "Validation Pipeline": "Shadow
Eligibility" -> "Paper Eligibility"). These are deterministic,
structural *readiness* checks only — this module never imports
`aurum_core.shadow`/`aurum_core.paper` and never starts a shadow or
paper session itself (the import-linter contract "challenger may not
reach ... shadow/paper" makes the former structurally impossible, not
merely undocumented). "Eligible" means "this challenger's own evidence
and the strategy's registry state present no structural reason a human
could not decide to start a shadow (or paper) campaign for it" — it is
never itself that decision, and it never modifies `registry` or any
other module's state (mirrors `pipeline.eligibility.evaluate_eligibility`'s
own shape: a pure function over caller-supplied facts, with reason
codes, never silent).

Paper eligibility is deliberately gated on shadow eligibility already
holding — paper trading fills simulated orders and evolves a ledger
(`docs/29` §1), a materially larger commitment than shadow's pure
observation, so this module treats it as the stricter of the two tiers
rather than an independent parallel one. This ordering is this module's
own policy choice, not restated from any doc `docs/15`/`docs/27`/`docs/29`
already fixes a number for.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from aurum_core.research.promotion import PromotionAssessment
from aurum_core.research.validation import ValidationReport

EligibilityTier = Literal["shadow", "paper"]
EligibilityStatus = Literal["eligible", "ineligible"]


@dataclass(frozen=True, slots=True, kw_only=True)
class EligibilityAssessment:
    tier: EligibilityTier
    status: EligibilityStatus
    reason_codes: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


def evaluate_shadow_eligibility(
    *,
    validation_report: ValidationReport,
    research_promotion: PromotionAssessment,
    strategy_state: Mapping[str, Any] | None,
) -> EligibilityAssessment:
    reasons: list[str] = []

    if validation_report.contamination_status != "clean":
        reasons.append("HOLDOUT_CONTAMINATED")
    if research_promotion.recommendation != "candidate_for_validation":
        reasons.append("RESEARCH_PROMOTION_NOT_CANDIDATE")
    if any(stage.verdict == "reject" for stage in validation_report.stages):
        reasons.append("A_VALIDATION_STAGE_REJECTED")
    if strategy_state is None:
        reasons.append("NO_STRATEGY_OPERATIONAL_STATE_RECORDED")
    elif strategy_state.get("health_state") == "suspended":
        reasons.append("STRATEGY_HEALTH_SUSPENDED")

    if reasons:
        return EligibilityAssessment(
            tier="shadow", status="ineligible", reason_codes=tuple(reasons)
        )
    return EligibilityAssessment(
        tier="shadow", status="eligible", reason_codes=("ALL_CHECKS_PASSED",)
    )


def evaluate_paper_eligibility(
    *, shadow_eligibility: EligibilityAssessment
) -> EligibilityAssessment:
    """Never re-runs the shadow checks — a pure function of their
    already-computed result, exactly `docs/15` §7's "generated from
    tracker records only" discipline applied one tier up."""
    if shadow_eligibility.tier != "shadow":
        raise ValueError("shadow_eligibility must be a 'shadow'-tier assessment")
    if shadow_eligibility.status != "eligible":
        return EligibilityAssessment(
            tier="paper",
            status="ineligible",
            reason_codes=("SHADOW_ELIGIBILITY_NOT_MET",),
        )
    return EligibilityAssessment(
        tier="paper", status="eligible", reason_codes=("ALL_CHECKS_PASSED",)
    )
