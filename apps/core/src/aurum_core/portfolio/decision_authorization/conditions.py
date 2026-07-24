"""Deterministic decision-condition evaluation (`docs/68` §6, ADR-0052).
Every condition here is *evaluated and reported*, never *enforced* --
mirrors `risk_governance.constraints`'s identical "read-only second
opinion" discipline one level up the governance stack. Unlike
`risk_governance`'s thirteen Decimal-threshold constraints, these six
named conditions are each a closed-form boolean check -- some threshold-
based (`research_complete`/`required_evidence_present`, both
independently configurable via `DecisionParameters`), some a direct
status/fact check (the remaining four).
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.portfolio.decision_authorization.facts import DecisionFacts
from aurum_core.portfolio.decision_authorization.scoring import DecisionParameters

KNOWN_DECISION_CONDITION_TYPES: frozenset[str] = frozenset(
    {
        "risk_review_approved",
        "no_critical_violations",
        "allocation_published",
        "research_complete",
        "required_evidence_present",
        "governance_complete",
    }
)
"""The instruction's own six named publish conditions."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionConditionResult:
    condition_type: str
    satisfied: bool
    detail: str


def _evidence_presence_fraction(facts: DecisionFacts) -> Decimal:
    contexts = facts.allocation_contexts
    if not contexts:
        return Decimal(1)
    with_evidence = sum(
        1
        for context in contexts
        if context.allocation.supporting_explanation_id is not None
    )
    return Decimal(with_evidence) / Decimal(len(contexts))


def evaluate_decision_conditions(
    *,
    facts: DecisionFacts,
    assessments: dict[str, Decimal],
    parameters: DecisionParameters,
) -> tuple[DecisionConditionResult, ...]:
    """`docs/68` §6. Always exactly six records, in
    `KNOWN_DECISION_CONDITION_TYPES`'s own declared order."""
    risk_review_approved = (
        facts.risk_decision is not None and facts.risk_decision.outcome != "rejected"
    )
    no_critical_violations = not any(
        violation.severity == "critical" for violation in facts.risk_violations
    )
    allocation_published = facts.allocation_set.status == "published"
    research_complete = (
        assessments["research_completeness"] >= parameters.research_completeness_floor
    )
    evidence_fraction = _evidence_presence_fraction(facts)
    required_evidence_present = evidence_fraction >= parameters.evidence_presence_floor
    governance_complete = facts.risk_decision is not None and facts.snapshot is not None

    return (
        DecisionConditionResult(
            condition_type="risk_review_approved",
            satisfied=risk_review_approved,
            detail=(
                f"Risk Review decision outcome: "
                f"{facts.risk_decision.outcome if facts.risk_decision is not None else 'none'}."
            ),
        ),
        DecisionConditionResult(
            condition_type="no_critical_violations",
            satisfied=no_critical_violations,
            detail=(
                f"{sum(1 for v in facts.risk_violations if v.severity == 'critical')} "
                f"critical violation(s) recorded on the referenced Risk Review."
            ),
        ),
        DecisionConditionResult(
            condition_type="allocation_published",
            satisfied=allocation_published,
            detail=f"Allocation Set status is {facts.allocation_set.status!r}.",
        ),
        DecisionConditionResult(
            condition_type="research_complete",
            satisfied=research_complete,
            detail=(
                f"Research completeness {assessments['research_completeness']} vs. "
                f"floor {parameters.research_completeness_floor}."
            ),
        ),
        DecisionConditionResult(
            condition_type="required_evidence_present",
            satisfied=required_evidence_present,
            detail=(
                f"Evidence presence {evidence_fraction} vs. floor "
                f"{parameters.evidence_presence_floor}."
            ),
        ),
        DecisionConditionResult(
            condition_type="governance_complete",
            satisfied=governance_complete,
            detail=(
                f"Risk decision rendered: {facts.risk_decision is not None}; "
                f"allocation snapshot present: {facts.snapshot is not None}."
            ),
        ),
    )
