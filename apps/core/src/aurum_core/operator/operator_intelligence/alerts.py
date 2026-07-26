"""Deterministic operator alerts (`docs/70` §4, ADR-0054). Every alert
is a fixed-template finding over already-computed `OperatorFacts`/
`OperatorReadinessAssessment` -- never a language model, never
probabilistic. `detect_operator_alerts` always runs every check; the
absence of an alert type is itself informative (nothing to warn about),
mirroring `validation_science.bias.detect_all_biases`'s own "always run
every check, regardless of outcome" precedent.
"""

from dataclasses import dataclass
from typing import Literal, get_args

from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.operator.operator_intelligence.readiness import (
    OperatorReadinessAssessment,
)

OperatorAlertSeverity = Literal["info", "warning", "critical"]
ALL_OPERATOR_ALERT_SEVERITIES: frozenset[str] = frozenset(
    get_args(OperatorAlertSeverity)
)

KNOWN_OPERATOR_ALERT_TYPES: frozenset[str] = frozenset(
    {
        "no_allocation_set",
        "allocation_not_published",
        "no_risk_review",
        "risk_review_rejected",
        "risk_review_has_warnings",
        "critical_risk_violation",
        "no_decision",
        "decision_not_published",
        "decision_rejected",
        "validation_missing",
        "validation_rejected",
        "validation_conditionally_validated",
        "validation_coverage_critical",
        "market_context_stale",
        "research_activity_not_ready",
    }
)
"""Documentation only -- never validated against by `detect_operator_alerts`,
mirroring `bias.KNOWN_BIAS_TYPES`'s own non-exhaustive precedent."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorAlert:
    alert_type: str
    severity: OperatorAlertSeverity
    message: str
    reference_id: str | None


def detect_operator_alerts(
    facts: OperatorFacts, readiness: OperatorReadinessAssessment
) -> tuple[OperatorAlert, ...]:
    """`docs/70` §4/§9. Always runs every named check."""
    alerts: list[OperatorAlert] = []

    if facts.allocation_set is None:
        alerts.append(
            OperatorAlert(
                alert_type="no_allocation_set",
                severity="critical",
                message="No allocation set exists as of this session.",
                reference_id=None,
            )
        )
    elif facts.allocation_set.status not in ("published", "superseded"):
        alerts.append(
            OperatorAlert(
                alert_type="allocation_not_published",
                severity="warning",
                message=(
                    f"Allocation set {facts.allocation_set.allocation_set_id} is "
                    f"not published (status={facts.allocation_set.status})."
                ),
                reference_id=facts.allocation_set.allocation_set_id,
            )
        )

    if facts.risk_review is None:
        alerts.append(
            OperatorAlert(
                alert_type="no_risk_review",
                severity="critical",
                message="No risk review exists for the current allocation set.",
                reference_id=None,
            )
        )
    else:
        if (
            facts.risk_decision is not None
            and facts.risk_decision.outcome == "rejected"
        ):
            alerts.append(
                OperatorAlert(
                    alert_type="risk_review_rejected",
                    severity="critical",
                    message=(
                        f"Risk review {facts.risk_review.risk_review_id} was rejected: "
                        f"{facts.risk_decision.reasoning}"
                    ),
                    reference_id=facts.risk_review.risk_review_id,
                )
            )
        elif (
            facts.risk_decision is not None
            and facts.risk_decision.outcome == "approved_with_warnings"
        ):
            alerts.append(
                OperatorAlert(
                    alert_type="risk_review_has_warnings",
                    severity="warning",
                    message=(
                        f"Risk review {facts.risk_review.risk_review_id} was approved "
                        f"with warnings: {facts.risk_decision.reasoning}"
                    ),
                    reference_id=facts.risk_review.risk_review_id,
                )
            )
        for violation in facts.risk_violations:
            if violation.severity == "critical":
                alerts.append(
                    OperatorAlert(
                        alert_type="critical_risk_violation",
                        severity="critical",
                        message=(
                            f"Critical risk violation on {violation.constraint_type}: "
                            f"{violation.recommendation}"
                        ),
                        reference_id=violation.risk_violation_id,
                    )
                )

    if facts.decision is None:
        alerts.append(
            OperatorAlert(
                alert_type="no_decision",
                severity="critical",
                message="No decision has been authorized for the current allocation set.",
                reference_id=None,
            )
        )
    else:
        if facts.decision.status != "published":
            alerts.append(
                OperatorAlert(
                    alert_type="decision_not_published",
                    severity="warning",
                    message=(
                        f"Decision {facts.decision.decision_id} is not published "
                        f"(status={facts.decision.status})."
                    ),
                    reference_id=facts.decision.decision_id,
                )
            )
        if facts.decision.outcome == "rejected":
            alerts.append(
                OperatorAlert(
                    alert_type="decision_rejected",
                    severity="critical",
                    message=(
                        f"Decision {facts.decision.decision_id} was rejected: "
                        f"{facts.decision.reasoning}"
                    ),
                    reference_id=facts.decision.decision_id,
                )
            )

    for opportunity_id in facts.opportunities:
        validation = facts.opportunity_validations.get(opportunity_id)
        if validation is None:
            alerts.append(
                OperatorAlert(
                    alert_type="validation_missing",
                    severity="warning",
                    message=f"Opportunity {opportunity_id} has no validation study.",
                    reference_id=opportunity_id,
                )
            )
        elif validation.outcome == "rejected":
            alerts.append(
                OperatorAlert(
                    alert_type="validation_rejected",
                    severity="critical",
                    message=(
                        f"Validation study {validation.validation_study_id} for "
                        f"opportunity {opportunity_id} was rejected: "
                        f"{validation.reasoning}"
                    ),
                    reference_id=validation.validation_study_id,
                )
            )
        elif validation.outcome == "conditionally_validated":
            alerts.append(
                OperatorAlert(
                    alert_type="validation_conditionally_validated",
                    severity="warning",
                    message=(
                        f"Validation study {validation.validation_study_id} for "
                        f"opportunity {opportunity_id} is only conditionally "
                        f"validated: {validation.reasoning}"
                    ),
                    reference_id=validation.validation_study_id,
                )
            )

    if readiness.validation.level == "not_ready":
        alerts.append(
            OperatorAlert(
                alert_type="validation_coverage_critical",
                severity="critical",
                message=(
                    "No opportunity in the current allocation carries any "
                    "validation study -- validation readiness is not_ready."
                ),
                reference_id=None,
            )
        )

    if readiness.market.level != "ready":
        alerts.append(
            OperatorAlert(
                alert_type="market_context_stale",
                severity="warning",
                message="Market context readiness is not fully ready.",
                reference_id=None,
            )
        )

    if readiness.research.level == "not_ready":
        alerts.append(
            OperatorAlert(
                alert_type="research_activity_not_ready",
                severity="critical",
                message="Research readiness is not_ready (no opportunities, or stale activity).",
                reference_id=None,
            )
        )

    return tuple(alerts)
