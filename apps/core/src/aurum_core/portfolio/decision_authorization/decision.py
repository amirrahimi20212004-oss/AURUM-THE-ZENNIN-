"""Deterministic decision-outcome logic (`docs/68` §5.4, ADR-0052).
"Every outcome must include deterministic reasoning" -- reasoning is
assembled entirely from fixed Python templates over already-computed
facts, never a language model, never probabilistic. Mirrors
`risk_governance.decision`'s identical four-branch shape one level up
the governance stack: a rejected upstream Risk Review (or a critical
violation on it) forces rejection unconditionally -- "Risk governs.
Decision authorizes," never overrides -- before the overall decision
score is ever consulted.
"""

from decimal import Decimal

from aurum_core.portfolio.decision_authorization.conditions import (
    DecisionConditionResult,
)
from aurum_core.portfolio.decision_authorization.lifecycle import DecisionOutcome
from aurum_core.portfolio.decision_authorization.scoring import DecisionParameters


def determine_decision_outcome(
    *,
    overall_decision_score: Decimal,
    conditions: tuple[DecisionConditionResult, ...],
    parameters: DecisionParameters,
) -> tuple[DecisionOutcome, str]:
    """`docs/68` §5.4. Returns `(outcome, reasoning)`.

    1. `risk_review_approved` unsatisfied forces `"rejected"`
       unconditionally -- a rejected Risk Review terminates the
       workflow, per the instruction's own Governance Philosophy.
    2. `no_critical_violations` unsatisfied likewise forces
       `"rejected"` unconditionally (defence in depth alongside 1;
       `risk_governance.decision` already forces its own outcome to
       `"rejected"` whenever a critical violation exists, so this
       branch is a structural safety net, not the primary path).
    3. Otherwise, a score below `rejection_score_floor` is `"rejected"`.
    4. Otherwise, any unmet condition (or a score below
       `approval_score_floor`) is `"approved_with_conditions"`.
    5. Otherwise, `"approved"`.
    """
    by_type = {condition.condition_type: condition for condition in conditions}
    risk_review_approved = by_type["risk_review_approved"].satisfied
    no_critical_violations = by_type["no_critical_violations"].satisfied

    if not risk_review_approved:
        reasoning = (
            f"Rejected: the referenced Risk Review was not approved -- Risk "
            f"governs, and a rejected review terminates the decision workflow "
            f"regardless of overall decision score ({overall_decision_score})."
        )
        return "rejected", reasoning

    if not no_critical_violations:
        reasoning = (
            f"Rejected: the referenced Risk Review recorded one or more "
            f"critical-severity violations -- capital preservation overrides "
            f"expected return regardless of overall decision score "
            f"({overall_decision_score})."
        )
        return "rejected", reasoning

    if overall_decision_score < parameters.rejection_score_floor:
        reasoning = (
            f"Rejected: overall decision score {overall_decision_score} is "
            f"below the rejection floor {parameters.rejection_score_floor}."
        )
        return "rejected", reasoning

    unmet = tuple(condition for condition in conditions if not condition.satisfied)
    if unmet or overall_decision_score < parameters.approval_score_floor:
        names = ", ".join(condition.condition_type for condition in unmet)
        reasoning = (
            f"Approved with conditions: {len(unmet)} condition(s) unmet "
            f"({names}), overall decision score {overall_decision_score} "
            f"(approval floor {parameters.approval_score_floor})."
        )
        return "approved_with_conditions", reasoning

    reasoning = (
        f"Approved: all conditions satisfied, overall decision score "
        f"{overall_decision_score} meets the approval floor "
        f"{parameters.approval_score_floor}."
    )
    return "approved", reasoning
