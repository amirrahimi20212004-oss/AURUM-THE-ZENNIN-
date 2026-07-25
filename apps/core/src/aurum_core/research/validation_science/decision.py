"""Deterministic validation-outcome logic (`docs/69` §4.9/§13, ADR-0053).
"Every decision must include deterministic reasoning" -- reasoning is
assembled entirely from fixed Python templates over already-computed
facts, never a language model, never probabilistic. Mirrors
`risk_governance.decision`'s/`decision_authorization.decision`'s
identical four-branch shape: a critical bias finding, or an
overfitting-probability breach, forces rejection unconditionally --
scientific integrity overrides overall validation score -- before the
overall score is ever consulted. The instruction's own three
score-derived outcomes (`Validated`, `Conditionally Validated`,
`Rejected`) are `lifecycle.ValidationOutcome`'s exact three values;
`Expired` is deliberately not reachable from this function (`lifecycle`
module docstring -- a status-only concept, never an outcome)."""

from decimal import Decimal

from aurum_core.research.validation_science.bias import BiasFinding
from aurum_core.research.validation_science.lifecycle import ValidationOutcome
from aurum_core.research.validation_science.scoring import ValidationParameters


def determine_validation_outcome(
    *,
    overall_validation_score: Decimal,
    bias_findings: tuple[BiasFinding, ...],
    overfitting_metrics: dict[str, Decimal | None],
    parameters: ValidationParameters,
) -> tuple[ValidationOutcome, str]:
    """`docs/69` §4.9. Returns `(outcome, reasoning)`.

    1. Any detected bias whose `bias_type` is in
       `parameters.critical_bias_types` forces `"rejected"`
       unconditionally.
    2. A Probability of Backtest Overfitting above
       `parameters.overfitting_pbo_ceiling` likewise forces
       `"rejected"` unconditionally (defence in depth alongside 1).
    3. Otherwise, a score below `rejection_score_floor` is `"rejected"`.
    4. Otherwise, any *non-critical* detected bias (or a score below
       `validated_score_floor`) is `"conditionally_validated"`.
    5. Otherwise, `"validated"`.
    """
    critical_findings = tuple(
        finding
        for finding in bias_findings
        if finding.detected and finding.bias_type in parameters.critical_bias_types
    )
    pbo = overfitting_metrics.get("probability_of_backtest_overfitting")
    pbo_exceeded = pbo is not None and pbo > parameters.overfitting_pbo_ceiling

    if critical_findings:
        names = ", ".join(finding.bias_type for finding in critical_findings)
        reasoning = (
            f"Rejected: {len(critical_findings)} critical bias(es) detected "
            f"({names}) -- scientific integrity overrides overall validation "
            f"score ({overall_validation_score})."
        )
        return "rejected", reasoning

    if pbo_exceeded:
        reasoning = (
            f"Rejected: probability of backtest overfitting {pbo} exceeds the "
            f"ceiling {parameters.overfitting_pbo_ceiling} -- scientific "
            f"integrity overrides overall validation score "
            f"({overall_validation_score})."
        )
        return "rejected", reasoning

    if overall_validation_score < parameters.rejection_score_floor:
        reasoning = (
            f"Rejected: overall validation score {overall_validation_score} is "
            f"below the rejection floor {parameters.rejection_score_floor}."
        )
        return "rejected", reasoning

    non_critical_findings = tuple(
        finding
        for finding in bias_findings
        if finding.detected and finding.bias_type not in parameters.critical_bias_types
    )
    if (
        non_critical_findings
        or overall_validation_score < parameters.validated_score_floor
    ):
        names = ", ".join(finding.bias_type for finding in non_critical_findings)
        reasoning = (
            f"Conditionally validated: {len(non_critical_findings)} "
            f"non-critical bias(es) detected ({names}), overall validation "
            f"score {overall_validation_score} (validated floor "
            f"{parameters.validated_score_floor})."
        )
        return "conditionally_validated", reasoning

    reasoning = (
        f"Validated: no bias detected, overall validation score "
        f"{overall_validation_score} meets the validated floor "
        f"{parameters.validated_score_floor}."
    )
    return "validated", reasoning
