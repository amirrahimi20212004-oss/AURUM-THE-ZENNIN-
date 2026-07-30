"""The validation decision (`docs/75` §9, ADR-0059).

**Reused entirely from `research.validation_science`, not
reimplemented.** `scoring.compute_base_assessment_scores` +
`compute_overall_validation_score` produce the nine weighted assessment
dimensions and their composite; `decision.determine_validation_outcome`
is the exact three-branch `validated` / `conditionally_validated` /
`rejected` outcome logic, with deterministic reasoning already generated
as a string, template-built from already-computed facts, never a
language model (`validation_science.decision` module docstring). This
module's only job is to assemble the inputs those two functions need
from this milestone's own pipeline stages -- the statistical, walk
-forward, robustness, and sensitivity results already computed
upstream -- and to carry the result forward unmodified.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.research.validation_science.decision import determine_validation_outcome
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.lifecycle import ValidationOutcome
from aurum_core.research.validation_science.scoring import (
    ValidationParameters,
    compute_base_assessment_scores,
    compute_overall_validation_score,
    default_validation_parameters,
)
from aurum_core.validation_intelligence.robustness import RobustnessTestResult
from aurum_core.validation_intelligence.sensitivity import SensitivityAnalysisResult
from aurum_core.validation_intelligence.statistical import StatisticalValidationResult
from aurum_core.validation_intelligence.walkforward import WalkForwardValidationResult


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationDecision:
    """`docs/75` §9. The outcome, the composite score, every named
    assessment dimension that fed it, and the deterministic reasoning
    `validation_science` itself already produced."""

    outcome: ValidationOutcome
    overall_score: Decimal
    assessments: dict[str, Decimal]
    reasoning: str
    parameters: ValidationParameters


def decide(
    *,
    evidence: ValidationEvidenceInput,
    statistical: StatisticalValidationResult,
    walk_forward: WalkForwardValidationResult,
    robustness: RobustnessTestResult,
    sensitivity: SensitivityAnalysisResult,
    parameters: ValidationParameters | None = None,
) -> ValidationDecision:
    """`docs/75` §9. `parameters` defaults to
    `default_validation_parameters()` -- the same hardcoded, non-registry
    weights and floors `validation_science` itself defaults to, so a
    caller who supplies nothing gets the identical policy `research
    .validation_science` would apply to any other target kind."""
    resolved_parameters = parameters or default_validation_parameters()
    assessments = compute_base_assessment_scores(
        evidence=evidence,
        robustness=robustness.assessment,
        overfitting_metrics=sensitivity.overfitting_metrics,
        bias_findings=statistical.bias_findings,
        edge_decay=robustness.edge_decay,
        walk_forward=walk_forward.walk_forward,
        parameters=resolved_parameters,
    )
    overall_score = compute_overall_validation_score(
        assessments=assessments, parameters=resolved_parameters
    )
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=overall_score,
        bias_findings=statistical.bias_findings,
        overfitting_metrics=sensitivity.overfitting_metrics,
        parameters=resolved_parameters,
    )
    return ValidationDecision(
        outcome=outcome,
        overall_score=overall_score,
        assessments=assessments,
        reasoning=reasoning,
        parameters=resolved_parameters,
    )
