"""Deterministic governance-decision logic (`docs/67` §5.4, ADR-0051).
"Every decision must include deterministic reasoning" -- reasoning is
assembled entirely from fixed Python templates over already-computed
facts, never a language model, never probabilistic. "Capital
preservation always overrides expected return" (the instruction's own
Governance Philosophy) is enforced structurally: any `critical`-severity
violation forces `rejected` unconditionally, regardless of how high the
overall governance score is -- a high average score cannot buy back a
single catastrophic breach.
"""

from decimal import Decimal

from aurum_core.portfolio.risk_governance.constraints import ViolationRecord
from aurum_core.portfolio.risk_governance.lifecycle import RiskGovernanceOutcome
from aurum_core.portfolio.risk_governance.scoring import RiskGovernanceParameters


def determine_governance_decision(
    *,
    overall_governance_score: Decimal,
    violations: tuple[ViolationRecord, ...],
    parameters: RiskGovernanceParameters,
) -> tuple[RiskGovernanceOutcome, str]:
    """`docs/67` §5.4. Returns `(outcome, reasoning)`.

    1. Any `critical`-severity violation forces `"rejected"`
       unconditionally -- capital preservation overrides expected
       return, per the instruction's own Governance Philosophy.
    2. Otherwise, a score below `rejection_score_floor` is `"rejected"`.
    3. Otherwise, any violation at all (or a score below
       `approval_score_floor`) is `"approved_with_warnings"`.
    4. Otherwise, `"approved"`.
    """
    critical_violations = tuple(v for v in violations if v.severity == "critical")
    violation_count = len(violations)

    if critical_violations:
        constraint_names = ", ".join(v.constraint_type for v in critical_violations)
        reasoning = (
            f"Rejected: {len(critical_violations)} critical violation(s) found "
            f"({constraint_names}) -- capital preservation overrides expected "
            f"return regardless of overall governance score "
            f"({overall_governance_score})."
        )
        return "rejected", reasoning

    if overall_governance_score < parameters.rejection_score_floor:
        reasoning = (
            f"Rejected: overall governance score {overall_governance_score} is "
            f"below the rejection floor {parameters.rejection_score_floor}."
        )
        return "rejected", reasoning

    if (
        violation_count > 0
        or overall_governance_score < parameters.approval_score_floor
    ):
        reasoning = (
            f"Approved with warnings: {violation_count} violation(s) recorded, "
            f"overall governance score {overall_governance_score} (approval floor "
            f"{parameters.approval_score_floor})."
        )
        return "approved_with_warnings", reasoning

    reasoning = (
        f"Approved: no constraint violations, overall governance score "
        f"{overall_governance_score} meets the approval floor "
        f"{parameters.approval_score_floor}."
    )
    return "approved", reasoning
