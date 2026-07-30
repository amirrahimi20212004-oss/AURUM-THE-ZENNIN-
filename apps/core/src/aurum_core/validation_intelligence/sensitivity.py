"""Sensitivity Analysis (`docs/75` §8, ADR-0059) -- how sensitive a
hypothesis is to parameter changes, to avoid overfitted strategies.

Every metric is reused directly from `research.validation_science
.overfitting` (Probability of Backtest Overfitting, deflated Sharpe
ratio, White's Reality Check, edge stability index, parameter stability
score) and `research.robustness.perturb_parameter` (one seeded
perturbation draw per parameter). Nothing here recomputes a metric a
second time.

**The one new piece is `classify_sensitivity`** -- an ordered rule
cascade over the already-computed overfitting metrics, never a weighted
score, mirroring `edge_intelligence.health`'s identical "first matching
rule is the whole explanation" discipline (ADR-0057). A hypothesis is
never scored as a single opaque sensitivity number; it is placed in one
of three named classes, each reachable only through a named condition.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import ParameterPerturbationResult
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.overfitting import (
    compute_all_overfitting_metrics,
)
from aurum_core.research.validation_science.scientific_tests import (
    run_parameter_perturbation,
)

SensitivityClass = Literal["stable", "sensitive", "overfit_risk"]
ALL_SENSITIVITY_CLASSES: frozenset[str] = frozenset(get_args(SensitivityClass))

_OVERFIT_PBO_CEILING = Decimal("0.5")
"""A Probability of Backtest Overfitting at or above this classifies a
hypothesis as overfit-risk outright -- named here, not buried, since it
is the single most consequential constant in this module."""

_UNSTABLE_PARAMETER_FLOOR = Decimal("0.5")
"""Below this parameter-stability score, small parameter changes already
move the outcome enough to call the hypothesis sensitive rather than
stable."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SensitivityAnalysisResult:
    """`docs/75` §8. The overfitting metrics, the perturbation trials,
    and the deterministic classification, together."""

    overfitting_metrics: dict[str, Decimal | None]
    perturbations: tuple[ParameterPerturbationResult, ...]
    sensitivity_class: SensitivityClass
    deciding_rule: str


def classify_sensitivity(
    overfitting_metrics: dict[str, Decimal | None],
) -> tuple[SensitivityClass, str]:
    """`docs/75` §8. The ordered cascade -- first match decides."""
    pbo = overfitting_metrics.get("probability_of_backtest_overfitting")
    parameter_stability = overfitting_metrics.get("parameter_stability_score")

    if pbo is not None and pbo >= _OVERFIT_PBO_CEILING:
        return (
            "overfit_risk",
            f"probability_of_backtest_overfitting {pbo} at or above the "
            f"{_OVERFIT_PBO_CEILING} ceiling",
        )
    if (
        parameter_stability is not None
        and parameter_stability < _UNSTABLE_PARAMETER_FLOOR
    ):
        return (
            "sensitive",
            f"parameter_stability_score {parameter_stability} below the "
            f"{_UNSTABLE_PARAMETER_FLOOR} floor",
        )
    if pbo is None and parameter_stability is None:
        return (
            "sensitive",
            "no overfitting evidence available; stability cannot be claimed",
        )
    return "stable", "no overfitting or parameter-instability condition holds"


def run_sensitivity_analysis(
    evidence: ValidationEvidenceInput,
    *,
    rng: SeededRng,
    max_perturbation_fraction: Decimal = Decimal("0.1"),
) -> SensitivityAnalysisResult:
    """`docs/75` §8. `max_perturbation_fraction` is an explicit,
    caller-supplied bound -- picking one automatically would be a
    guess."""
    overfitting_metrics = compute_all_overfitting_metrics(evidence, rng=rng)
    perturbations = run_parameter_perturbation(
        evidence.parameter_values, max_fraction=max_perturbation_fraction, rng=rng
    )
    sensitivity_class, deciding_rule = classify_sensitivity(overfitting_metrics)
    return SensitivityAnalysisResult(
        overfitting_metrics=overfitting_metrics,
        perturbations=perturbations,
        sensitivity_class=sensitivity_class,
        deciding_rule=deciding_rule,
    )
