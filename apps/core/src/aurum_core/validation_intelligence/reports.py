"""Validation Reports (`docs/75` §9-§11, ADR-0059) -- the structured,
machine-readable artefact this whole pipeline produces.

Every field the milestone names -- validation summary, statistical
evidence, robustness results, confidence metrics, failure reasons -- is
present, and every one of them is copied from a result an earlier stage
already computed. Nothing is rendered (no formatting, no markup); this
is a plain, frozen, `Decimal`/`str`/`tuple`-only structure a caller can
serialise however it likes -- the same "structured data only, no
recommendation, no verdict" stance `edge.reports` already takes
one platform layer down, extended here to include the verdict itself
since the milestone explicitly asks for one.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.validation_intelligence.decision import ValidationDecision
from aurum_core.validation_intelligence.explanation import ValidationExplanation
from aurum_core.validation_intelligence.identifiers import derive_report_id
from aurum_core.validation_intelligence.robustness import RobustnessTestResult
from aurum_core.validation_intelligence.sensitivity import SensitivityAnalysisResult
from aurum_core.validation_intelligence.statistical import StatisticalValidationResult
from aurum_core.validation_intelligence.walkforward import WalkForwardValidationResult


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationSummary:
    """`docs/75` §9. The headline facts a reader checks first."""

    hypothesis_id: str
    outcome: str
    overall_score: Decimal
    confidence: str
    sample_size: int
    in_sample_count: int
    out_of_sample_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationReport:
    """`docs/75` §9. Every section the milestone names: summary,
    statistical evidence, robustness results, confidence metrics,
    failure reasons -- plus the full explanation, kept alongside rather
    than duplicated into a second narrative."""

    report_id: str
    validation_id: str
    summary: ValidationSummary
    statistical_metrics: dict[str, Decimal | None]
    robustness_scores: dict[str, Decimal | None]
    sensitivity_class: str
    failure_reasons: tuple[str, ...]
    explanation: ValidationExplanation


def build_validation_report(
    *,
    validation_id: str,
    hypothesis_id: str,
    decision: ValidationDecision,
    statistical: StatisticalValidationResult,
    walk_forward: WalkForwardValidationResult,
    robustness: RobustnessTestResult,
    sensitivity: SensitivityAnalysisResult,
    explanation: ValidationExplanation,
) -> ValidationReport:
    """`docs/75` §9. `failure_reasons` is empty for a `validated`
    outcome -- the explanation's own supporting evidence lines already
    exist regardless of outcome, but only a non-`validated` outcome
    calls them "failure reasons"; a `validated` report still keeps its
    supporting evidence in `explanation`, just not restated as failure."""
    failure_reasons = (
        explanation.supporting_evidence if decision.outcome != "validated" else ()
    )
    summary = ValidationSummary(
        hypothesis_id=hypothesis_id,
        outcome=decision.outcome,
        overall_score=decision.overall_score,
        confidence=explanation.confidence,
        sample_size=statistical.sample_size_check.sample_size,
        in_sample_count=walk_forward.in_sample_count,
        out_of_sample_count=walk_forward.out_of_sample_count,
    )
    return ValidationReport(
        report_id=derive_report_id(validation_id=validation_id),
        validation_id=validation_id,
        summary=summary,
        statistical_metrics=statistical.metrics,
        robustness_scores=robustness.assessment.as_dict(),
        sensitivity_class=sensitivity.sensitivity_class,
        failure_reasons=failure_reasons,
        explanation=explanation,
    )
