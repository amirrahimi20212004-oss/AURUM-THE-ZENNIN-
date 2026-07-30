"""Explainability (`docs/75` §11, ADR-0059) -- the milestone's own
worked example, structured:

    Rejected
    Reason: Insufficient statistical significance
    Confidence: Low
    Supporting Evidence:
      - Sample size too small
      - Performance unstable
      - Failed robustness testing

**Reused from `hypothesis_generation.scoring`, not reimplemented.**
Milestone 56 built a hypothesis-agnostic "score, but say what fed it"
primitive precisely so future work would not need a second one --
`ScoreComponent`/`ScoreBreakdown`/`combine`/`explain_breakdown` are used
here exactly as `hypothesis_generation.ranking` uses them, applied to
this milestone's own five evidence dimensions instead. A component
cannot be constructed without an explanation, so "every validation
decision must be explainable" is enforced by the same structural
guarantee Milestone 56 already relied on.

Nothing here recomputes anything: every value quoted in an explanation
line is copied from a result some earlier pipeline stage already
produced.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.hypothesis_generation.scoring import (
    ScoreBreakdown,
    combine,
    explain_breakdown,
    make_component,
)
from aurum_core.validation_intelligence.decision import ValidationDecision
from aurum_core.validation_intelligence.robustness import RobustnessTestResult
from aurum_core.validation_intelligence.sensitivity import SensitivityAnalysisResult
from aurum_core.validation_intelligence.statistical import StatisticalValidationResult
from aurum_core.validation_intelligence.walkforward import WalkForwardValidationResult

ConfidenceLabel = Literal["low", "medium", "high"]
ALL_CONFIDENCE_LABELS: frozenset[str] = frozenset(get_args(ConfidenceLabel))

_HIGH_CONFIDENCE_FLOOR = Decimal("0.7")
_MEDIUM_CONFIDENCE_FLOOR = Decimal("0.4")


def confidence_label(overall_score: Decimal) -> ConfidenceLabel:
    """`docs/75` §11. The milestone's own worked example names
    `Confidence: Low` as a label, not a raw score -- this is the fixed,
    named mapping from the already-computed overall score to that
    label. Never a fourth label, never a range that overlaps another."""
    if overall_score >= _HIGH_CONFIDENCE_FLOOR:
        return "high"
    if overall_score >= _MEDIUM_CONFIDENCE_FLOOR:
        return "medium"
    return "low"


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationExplanation:
    """`docs/75` §11. The milestone's own worked example, structured."""

    outcome: str
    reason: str
    confidence: ConfidenceLabel
    supporting_evidence: tuple[str, ...]
    score_breakdown: ScoreBreakdown


def _supporting_evidence(
    *,
    statistical: StatisticalValidationResult,
    walk_forward: WalkForwardValidationResult,
    robustness: RobustnessTestResult,
    sensitivity: SensitivityAnalysisResult,
) -> tuple[str, ...]:
    """`docs/75` §11. One line per notable finding -- only findings that
    actually failed or are notable are listed, mirroring the worked
    example's own selective style ("Sample size too small", not "Sample
    size: 4"), never padded with routine passes."""
    lines: list[str] = []
    if not statistical.sample_size_check.passed:
        lines.append(
            f"Sample size too small: {statistical.sample_size_check.sample_size} "
            f"observation(s) against a floor of "
            f"{statistical.sample_size_check.minimum_required}."
        )
    detected = tuple(f for f in statistical.bias_findings if f.detected)
    lines.extend(f"Bias detected: {f.bias_type} -- {f.narrative}" for f in detected)
    if (
        walk_forward.rolling_window.stability_score is not None
        and walk_forward.rolling_window.stability_score < Decimal("0.5")
    ):
        lines.append(
            f"Performance unstable: rolling-window stability "
            f"{walk_forward.rolling_window.stability_score}."
        )
    if (
        robustness.assessment.overall is not None
        and robustness.assessment.overall < Decimal("0.5")
    ):
        lines.append(
            f"Failed robustness testing: overall robustness "
            f"{robustness.assessment.overall}."
        )
    if sensitivity.sensitivity_class != "stable":
        lines.append(
            f"Sensitivity concern: classified {sensitivity.sensitivity_class} "
            f"({sensitivity.deciding_rule})."
        )
    return tuple(lines)


def _score_breakdown(decision: ValidationDecision) -> ScoreBreakdown:
    """`docs/75` §11. Every one of `validation_science`'s own nine
    assessment dimensions, re-expressed through the reused
    `hypothesis_generation.scoring` primitive -- never a tenth,
    independently invented dimension."""
    weights = decision.parameters.assessment_weights
    return combine(
        tuple(
            make_component(
                name=name,
                value=value,
                weight=weights.get(name, Decimal(0)),
                explanation=(
                    f"{name}: {value} (weight {weights.get(name, Decimal(0))})"
                ),
            )
            for name, value in sorted(decision.assessments.items())
        )
    )


def explain_validation(
    *,
    decision: ValidationDecision,
    statistical: StatisticalValidationResult,
    walk_forward: WalkForwardValidationResult,
    robustness: RobustnessTestResult,
    sensitivity: SensitivityAnalysisResult,
) -> ValidationExplanation:
    """`docs/75` §11. Assembles the structured reasoning from
    already-computed results -- recomputes nothing, so an explanation
    can never disagree with the decision it explains."""
    return ValidationExplanation(
        outcome=decision.outcome,
        reason=decision.reasoning,
        confidence=confidence_label(decision.overall_score),
        supporting_evidence=_supporting_evidence(
            statistical=statistical,
            walk_forward=walk_forward,
            robustness=robustness,
            sensitivity=sensitivity,
        ),
        score_breakdown=_score_breakdown(decision),
    )


def render_explanation_lines(explanation: ValidationExplanation) -> tuple[str, ...]:
    """`docs/75` §11. The milestone's own worked-example shape, as
    plain lines -- not presentation (no formatting, no colour, no
    markup), just the same structured content flattened for a caller
    that wants strings rather than the dataclass."""
    lines = [
        explanation.outcome.replace("_", " ").title(),
        "",
        "Reason:",
        explanation.reason,
        "",
        "Confidence:",
        explanation.confidence.title(),
        "",
        "Supporting Evidence:",
    ]
    lines.extend(f"- {line}" for line in explanation.supporting_evidence)
    lines.append("")
    lines.extend(explain_breakdown(explanation.score_breakdown))
    return tuple(lines)
