"""Deterministic, `Decimal`-only validation scoring (`docs/69` §4/§13,
ADR-0053). No floats, no ML, no optimisation algorithm anywhere in this
module -- every assessment is a closed-form ratio over already-computed
`metrics`/`scientific_tests`/`bias`/`overfitting`/`robustness` facts,
mirroring `decision_authorization.scoring`'s identical discipline.

Four of nine assessment dimensions are direct reuse of an
already-computed value from a sibling module (`cross_regime_robustness`
<- `robustness.compute_regime_robustness`, `parameter_stability` <-
`overfitting.compute_parameter_stability_score`, `statistical_significance`
<- `bias.detect_multiple_testing`'s own adjusted confidence level,
`overfitting_control` <- `1 - probability_of_backtest_overfitting`) --
disclosed exactly as `decision_authorization.scoring`'s own "several
dimensions reuse an already-governed value" precedent, never silently
duplicated. `historical_robustness`/`out_of_sample_performance` are new
closed-form Sharpe-vs-target ratios; `walk_forward_stability` is a
process-completeness composite (did genuine walk-forward structure
exist at all), mirroring `decision_authorization.scoring
.compute_governance_readiness`'s own "completeness, not performance"
precedent; `edge_persistence`/`bias_integrity` are new closed-form
computations over `scientific_tests.EdgeDecayResult`/`bias.BiasFinding`s.

Every dimension defaults to `Decimal(0)` (never a fabricated neutral
midpoint) when its own underlying evidence is unavailable -- mirrors
`decision_authorization.scoring.compute_decision_confidence`'s own
"missing evidence honestly pulls the average down" precedent.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from aurum_core.research.validation_science.bias import BiasFinding
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.metrics import (
    compute_sharpe_ratio as _compute_sharpe_ratio,
)
from aurum_core.research.validation_science.robustness import RobustnessAssessment
from aurum_core.research.validation_science.scientific_tests import (
    EdgeDecayResult,
    WalkForwardConsistencyResult,
)

KNOWN_VALIDATION_ASSESSMENT_DIMENSIONS: frozenset[str] = frozenset(
    {
        "historical_robustness",
        "out_of_sample_performance",
        "walk_forward_stability",
        "cross_regime_robustness",
        "parameter_stability",
        "statistical_significance",
        "edge_persistence",
        "overfitting_control",
        "bias_integrity",
    }
)
"""Documentation only, per `docs/69` §4/§13 -- never validated against
by `compute_base_assessment_scores`. Explicitly non-exhaustive, mirrors
`decision_authorization.scoring.KNOWN_DECISION_ASSESSMENT_DIMENSIONS`'s
identical precedent."""


def _default_assessment_weights() -> dict[str, Decimal]:
    return {
        "historical_robustness": Decimal("0.10"),
        "out_of_sample_performance": Decimal("0.15"),
        "walk_forward_stability": Decimal("0.10"),
        "cross_regime_robustness": Decimal("0.10"),
        "parameter_stability": Decimal("0.10"),
        "statistical_significance": Decimal("0.15"),
        "edge_persistence": Decimal("0.10"),
        "overfitting_control": Decimal("0.10"),
        "bias_integrity": Decimal("0.10"),
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `decision_authorization
    .DecisionParameters`'s identical precedent (ADR-0053 Decision)."""

    version: str = "validation-science-v1"
    assessment_weights: dict[str, Decimal] = field(
        default_factory=_default_assessment_weights
    )
    target_sharpe_ratio: Decimal = Decimal("1.0")
    validated_score_floor: Decimal = Decimal("0.70")
    rejection_score_floor: Decimal = Decimal("0.40")
    critical_bias_types: frozenset[str] = field(
        default_factory=lambda: frozenset({"look_ahead_bias", "data_leakage"})
    )
    overfitting_pbo_ceiling: Decimal = Decimal("0.60")

    def __post_init__(self) -> None:
        if not self.assessment_weights:
            raise ValueError("assessment_weights must be a non-empty mapping")
        if any(weight < 0 for weight in self.assessment_weights.values()):
            raise ValueError("assessment_weights must each be non-negative")
        total = sum(self.assessment_weights.values(), Decimal(0))
        if total != Decimal(1):
            raise ValueError(f"assessment_weights must sum to exactly 1, got {total}")
        if self.target_sharpe_ratio <= 0:
            raise ValueError("target_sharpe_ratio must be positive")
        if not (Decimal(0) <= self.rejection_score_floor <= self.validated_score_floor):
            raise ValueError(
                "rejection_score_floor must be non-negative and at most "
                "validated_score_floor"
            )
        if self.validated_score_floor > Decimal(1):
            raise ValueError("validated_score_floor must be at most 1")
        if not (Decimal(0) <= self.overfitting_pbo_ceiling <= Decimal(1)):
            raise ValueError("overfitting_pbo_ceiling must be in [0, 1]")


def default_validation_parameters() -> ValidationParameters:
    return ValidationParameters()


def compute_historical_robustness(
    evidence: ValidationEvidenceInput, *, target_sharpe_ratio: Decimal
) -> Decimal:
    """`docs/69` §4: in-sample Sharpe as a fraction of
    `target_sharpe_ratio`, clamped to `[0, 1]`."""
    sharpe = _compute_sharpe_ratio(evidence.in_sample_returns)
    if sharpe is None:
        return Decimal(0)
    return min(max(sharpe / target_sharpe_ratio, Decimal(0)), Decimal(1))


def compute_out_of_sample_performance(
    evidence: ValidationEvidenceInput, *, target_sharpe_ratio: Decimal
) -> Decimal:
    """`docs/69` §4: out-of-sample Sharpe as a fraction of
    `target_sharpe_ratio`, clamped to `[0, 1]`."""
    sharpe = _compute_sharpe_ratio(evidence.out_of_sample_returns)
    if sharpe is None:
        return Decimal(0)
    return min(max(sharpe / target_sharpe_ratio, Decimal(0)), Decimal(1))


def compute_walk_forward_stability(
    walk_forward: WalkForwardConsistencyResult,
) -> Decimal:
    """`docs/69` §4: did genuine walk-forward window structure exist at
    all -- a process-completeness composite (module docstring), not a
    performance composite."""
    return (
        walk_forward.consistency_score
        if walk_forward.consistency_score is not None
        else Decimal(0)
    )


def compute_cross_regime_robustness(robustness: RobustnessAssessment) -> Decimal:
    """`docs/69` §4: direct reuse of `robustness.compute_regime_robustness`
    -- never recomputed here."""
    return robustness.regime if robustness.regime is not None else Decimal(0)


def compute_parameter_stability(
    overfitting_metrics: dict[str, Decimal | None]
) -> Decimal:
    """`docs/69` §4: direct reuse of `overfitting
    .compute_parameter_stability_score` -- never recomputed here."""
    value = overfitting_metrics.get("parameter_stability_score")
    return value if value is not None else Decimal(0)


def compute_statistical_significance(bias_findings: Sequence[BiasFinding]) -> Decimal:
    """`docs/69` §4: direct reuse of `bias.detect_multiple_testing`'s
    own Bonferroni-adjusted confidence level -- never recomputed here.
    `Decimal(0)` when no `"multiple_testing"` finding is present (should
    never happen given `bias.detect_all_biases`'s own fixed seven-finding
    contract, but this function does not assume its caller used that
    helper)."""
    for finding in bias_findings:
        if finding.bias_type == "multiple_testing":
            return finding.value if finding.value is not None else Decimal(0)
    return Decimal(0)


def compute_edge_persistence(edge_decay: EdgeDecayResult) -> Decimal:
    """`docs/69` §4: `1 - decay_rate_per_day`, clamped to `[0, 1]` --
    low (or negative, i.e. improving) decay scores near `1`."""
    if edge_decay.decay_rate_per_day is None:
        return Decimal(0)
    return min(max(Decimal(1) - edge_decay.decay_rate_per_day, Decimal(0)), Decimal(1))


def compute_overfitting_control(
    overfitting_metrics: dict[str, Decimal | None]
) -> Decimal:
    """`docs/69` §4: `1 - probability_of_backtest_overfitting`, clamped
    to `[0, 1]` -- direct reuse of `overfitting
    .compute_probability_of_backtest_overfitting`, inverted."""
    pbo = overfitting_metrics.get("probability_of_backtest_overfitting")
    if pbo is None:
        return Decimal(0)
    return min(max(Decimal(1) - pbo, Decimal(0)), Decimal(1))


def compute_bias_integrity(bias_findings: Sequence[BiasFinding]) -> Decimal:
    """`docs/69` §4: fraction of the supplied bias findings that were
    *not* detected. `Decimal(0)` for an empty sequence (no evidence of
    integrity, never a fabricated pass)."""
    if not bias_findings:
        return Decimal(0)
    clean = sum(1 for finding in bias_findings if not finding.detected)
    return Decimal(clean) / Decimal(len(bias_findings))


def compute_base_assessment_scores(
    *,
    evidence: ValidationEvidenceInput,
    robustness: RobustnessAssessment,
    overfitting_metrics: dict[str, Decimal | None],
    bias_findings: Sequence[BiasFinding],
    edge_decay: EdgeDecayResult,
    walk_forward: WalkForwardConsistencyResult,
    parameters: ValidationParameters,
) -> dict[str, Decimal]:
    """`docs/69` §4/§13. All nine named assessment dimensions."""
    return {
        "historical_robustness": compute_historical_robustness(
            evidence, target_sharpe_ratio=parameters.target_sharpe_ratio
        ),
        "out_of_sample_performance": compute_out_of_sample_performance(
            evidence, target_sharpe_ratio=parameters.target_sharpe_ratio
        ),
        "walk_forward_stability": compute_walk_forward_stability(walk_forward),
        "cross_regime_robustness": compute_cross_regime_robustness(robustness),
        "parameter_stability": compute_parameter_stability(overfitting_metrics),
        "statistical_significance": compute_statistical_significance(bias_findings),
        "edge_persistence": compute_edge_persistence(edge_decay),
        "overfitting_control": compute_overfitting_control(overfitting_metrics),
        "bias_integrity": compute_bias_integrity(bias_findings),
    }


def compute_overall_validation_score(
    *, assessments: dict[str, Decimal], parameters: ValidationParameters
) -> Decimal:
    """`docs/69` §4/§13. The tenth, composite score -- a weighted sum
    over all nine assessment dimensions using
    `parameters.assessment_weights`."""
    return sum(
        (
            assessments[name] * weight
            for name, weight in parameters.assessment_weights.items()
            if name in assessments
        ),
        Decimal(0),
    )
