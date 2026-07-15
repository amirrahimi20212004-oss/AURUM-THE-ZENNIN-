"""The Evidence Report (Milestone 20 task brief "Evidence Report"):
Sample count, Expectancy, Win rate, Profit factor, Sharpe ratio, Sortino
ratio, Martin ratio, Maximum drawdown, Stability score, Confidence
score, Feature drift, Regime dependence, Parameter sensitivity,
Out-of-sample degradation, Promotion recommendation -- fifteen fields,
one deterministic report.

**Evidence grading reuses `edge.evidence.evaluate_evidence_status`
directly** (the plan's own disclosed reuse boundary: `discovery` may
import `edge` for grading only) -- every gradable scalar field on
`EvidenceReport` is graded `SUPPORTED`/`UNSUPPORTED`/`INSUFFICIENT_SAMPLE`
by the identical three-way rule `edge.evidence.grade_edge_metrics`
already applies to `EdgeMetrics`, never a second, parallel grading
scheme invented here.

**Promotion must be driven entirely by deterministic evidence** (task
brief "Promotion Workflow": "Manual promotion shortcuts are not
permitted"): `recommend_promotion` is a pure function of an already-
computed `EvidenceReport`, mirroring `research.promotion.
recommend_promotion`'s own "generated from tracker records only"
discipline. Its result is persisted via `discovery.lifecycle.
record_promotion_recommendation` -- the one and only input
`discovery.lifecycle.approve_research_unit` will later trust.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, fields
from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.discovery.feature_experiments import FeatureSample
from aurum_core.discovery.lifecycle import (
    PromotionRecommendation,
    record_promotion_recommendation,
)
from aurum_core.discovery.metrics import (
    DiscoveryMetrics,
    compute_discovery_metrics,
    compute_expectancy,
)
from aurum_core.discovery.research_unit import record_evidence_grade
from aurum_core.edge.evidence import EvidenceStatus, evaluate_evidence_status

MIN_SAMPLE_SIZE_FOR_EVIDENCE = 30
"""[RESEARCH DEFAULT — UNVALIDATED]. Mirrors `edge.metrics.
MIN_SAMPLE_SIZE_FOR_EDGE_METRICS`'s own conventional rule-of-thumb."""

_NON_GRADED_FIELDS = frozenset({"sample_count", "promotion_recommendation"})
"""Task brief's own vocabulary: `sample_count` is bookkeeping (grading a
count against itself is meaningless, the same exclusion `edge.evidence.
_NON_GRADED_FIELDS` already makes); `promotion_recommendation` is a
categorical label, not a gradable scalar (`edge.evidence.
evaluate_evidence_status` grades `Decimal`/`int`/`None` values only)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceReport:
    sample_count: int
    expectancy: Decimal | None
    win_rate: Decimal | None
    profit_factor: Decimal | None
    sharpe_ratio: Decimal | None
    sortino_ratio: Decimal | None
    martin_ratio: Decimal | None
    max_drawdown: Decimal | None
    stability_score: Decimal | None
    confidence_score: Decimal | None
    feature_drift: Decimal | None
    regime_dependence: Decimal | None
    parameter_sensitivity: Decimal | None
    out_of_sample_degradation: Decimal | None
    promotion_recommendation: PromotionRecommendation


@dataclass(frozen=True, slots=True, kw_only=True)
class GradedEvidenceReport:
    resolved_count: int
    min_sample_size: int
    statuses: dict[str, EvidenceStatus]


def _compute_confidence_score(
    *, sample_count: int, min_sample_size: int, stability_score: Decimal | None
) -> Decimal | None:
    """This module's own definition (the same disclosed, arbitrary-but-
    fixed convention `edge.metrics.compute_confidence_score` already
    uses): `sample_adequacy * stability_score`, where `sample_adequacy =
    min(1, sample_count / min_sample_size)`. `None` without a computable
    stability score."""
    if stability_score is None:
        return None
    sample_adequacy = min(Decimal(1), Decimal(sample_count) / Decimal(min_sample_size))
    return sample_adequacy * stability_score


def _compute_feature_drift(samples: Sequence[FeatureSample]) -> Decimal | None:
    """This module's own definition: the absolute difference between the
    expectancy of the chronologically (`observed_at`) later half of
    `samples` and the earlier half -- distinct from `metrics.
    compute_stability_score` (which reports `1 - min(1, drift)`, clamped
    into a score); this is the raw, unclamped drift magnitude. `None`
    when either half is empty."""
    ordered = sorted(samples, key=lambda s: s.observed_at)
    midpoint = len(ordered) // 2
    first_expectancy = compute_expectancy([s.outcome_r for s in ordered[:midpoint]])
    second_expectancy = compute_expectancy([s.outcome_r for s in ordered[midpoint:]])
    if first_expectancy is None or second_expectancy is None:
        return None
    return abs(second_expectancy - first_expectancy)


def _compute_regime_dependence(samples: Sequence[FeatureSample]) -> Decimal | None:
    """This module's own definition: the spread (`max - min`) of
    per-regime expectancy (`FeatureSample.regime`, `"unknown"` for
    `None`) -- a large spread means the realised edge is regime-specific,
    not universal. `None` with fewer than two regimes producing a
    computable expectancy."""
    by_regime: dict[str, list[Decimal]] = {}
    for sample in samples:
        label = sample.regime if sample.regime is not None else "unknown"
        by_regime.setdefault(label, []).append(sample.outcome_r)
    expectancies = [
        e
        for e in (compute_expectancy(outcomes) for outcomes in by_regime.values())
        if e is not None
    ]
    if len(expectancies) < 2:
        return None
    return max(expectancies) - min(expectancies)


def _compute_parameter_sensitivity(
    expectancies: Sequence[Decimal] | None,
) -> Decimal | None:
    """This module's own definition: the sample standard deviation
    (ddof=1) of expectancy across a caller-supplied set of parameter-
    perturbation re-runs (each produced externally, e.g. via `research.
    robustness.perturb_parameter` followed by a fresh backtest -- this
    module never runs a backtest itself). A low value describes a
    plateau; a high value describes a peak (docs/15 §5.3's own
    vocabulary). `None` with fewer than two supplied values."""
    if expectancies is None or len(expectancies) < 2:
        return None
    n = Decimal(len(expectancies))
    mean = sum(expectancies, Decimal(0)) / n
    variance = sum(((e - mean) ** 2 for e in expectancies), Decimal(0)) / (n - 1)
    return variance.sqrt()


def _compute_out_of_sample_degradation(
    *, in_sample_expectancy: Decimal | None, out_of_sample_expectancy: Decimal | None
) -> Decimal | None:
    """`1 - (out_of_sample_expectancy / in_sample_expectancy)` -- mirrors
    `research.validation.check_walk_forward`'s own VG-03 efficiency-ratio
    concept, restated as a degradation figure (`0` = no degradation,
    positive = out-of-sample underperforms in-sample, negative = out-of-
    sample outperforms). `None` when either expectancy is `None` or the
    in-sample expectancy is exactly zero (nothing to divide by)."""
    if in_sample_expectancy is None or out_of_sample_expectancy is None:
        return None
    if in_sample_expectancy == 0:
        return None
    return Decimal(1) - (out_of_sample_expectancy / in_sample_expectancy)


def generate_evidence_report(
    *,
    in_sample_samples: Sequence[FeatureSample],
    out_of_sample_samples: Sequence[FeatureSample] | None = None,
    parameter_sensitivity_expectancies: Sequence[Decimal] | None = None,
    min_sample_size: int = MIN_SAMPLE_SIZE_FOR_EVIDENCE,
) -> EvidenceReport:
    in_sample_outcomes = [s.outcome_r for s in in_sample_samples]
    core: DiscoveryMetrics = compute_discovery_metrics(in_sample_outcomes)
    confidence_score = _compute_confidence_score(
        sample_count=core.sample_count,
        min_sample_size=min_sample_size,
        stability_score=core.stability_score,
    )
    feature_drift = _compute_feature_drift(in_sample_samples)
    regime_dependence = _compute_regime_dependence(in_sample_samples)
    parameter_sensitivity = _compute_parameter_sensitivity(
        parameter_sensitivity_expectancies
    )
    out_of_sample_expectancy = (
        compute_expectancy([s.outcome_r for s in out_of_sample_samples])
        if out_of_sample_samples is not None
        else None
    )
    out_of_sample_degradation = _compute_out_of_sample_degradation(
        in_sample_expectancy=core.expectancy,
        out_of_sample_expectancy=out_of_sample_expectancy,
    )

    provisional = EvidenceReport(
        sample_count=core.sample_count,
        expectancy=core.expectancy,
        win_rate=core.win_rate,
        profit_factor=core.profit_factor,
        sharpe_ratio=core.sharpe_ratio,
        sortino_ratio=core.sortino_ratio,
        martin_ratio=core.martin_ratio,
        max_drawdown=core.max_drawdown,
        stability_score=core.stability_score,
        confidence_score=confidence_score,
        feature_drift=feature_drift,
        regime_dependence=regime_dependence,
        parameter_sensitivity=parameter_sensitivity,
        out_of_sample_degradation=out_of_sample_degradation,
        promotion_recommendation="HOLD_RECOMMENDED",
    )
    recommendation, _ = recommend_promotion(
        provisional, min_sample_size=min_sample_size
    )
    return EvidenceReport(
        sample_count=provisional.sample_count,
        expectancy=provisional.expectancy,
        win_rate=provisional.win_rate,
        profit_factor=provisional.profit_factor,
        sharpe_ratio=provisional.sharpe_ratio,
        sortino_ratio=provisional.sortino_ratio,
        martin_ratio=provisional.martin_ratio,
        max_drawdown=provisional.max_drawdown,
        stability_score=provisional.stability_score,
        confidence_score=provisional.confidence_score,
        feature_drift=provisional.feature_drift,
        regime_dependence=provisional.regime_dependence,
        parameter_sensitivity=provisional.parameter_sensitivity,
        out_of_sample_degradation=provisional.out_of_sample_degradation,
        promotion_recommendation=recommendation,
    )


def grade_evidence_report(
    report: EvidenceReport, *, min_sample_size: int = MIN_SAMPLE_SIZE_FOR_EVIDENCE
) -> GradedEvidenceReport:
    """Grades every scalar field on `report` except `sample_count`/
    `promotion_recommendation` -- mirrors `edge.evidence.
    grade_edge_metrics`'s exact loop-over-dataclass-fields pattern,
    reusing `evaluate_evidence_status` directly rather than recomputing
    the three-way rule."""
    statuses: dict[str, EvidenceStatus] = {}
    for f in fields(report):
        if f.name in _NON_GRADED_FIELDS:
            continue
        value = getattr(report, f.name)
        statuses[f.name] = evaluate_evidence_status(
            value=value,
            resolved_count=report.sample_count,
            min_sample_size=min_sample_size,
        )
    return GradedEvidenceReport(
        resolved_count=report.sample_count,
        min_sample_size=min_sample_size,
        statuses=statuses,
    )


def _overall_evidence_status(graded: GradedEvidenceReport) -> EvidenceStatus:
    statuses = set(graded.statuses.values())
    if "INSUFFICIENT_SAMPLE" in statuses:
        return "INSUFFICIENT_SAMPLE"
    if "UNSUPPORTED" in statuses:
        return "UNSUPPORTED"
    return "SUPPORTED"


def recommend_promotion(
    report: EvidenceReport, *, min_sample_size: int = MIN_SAMPLE_SIZE_FOR_EVIDENCE
) -> tuple[PromotionRecommendation, tuple[str, ...]]:
    """Pure function of an already-computed `EvidenceReport` -- never
    re-runs a metric, never consults anything `report` does not already
    carry (`docs/15` §7's "generated from tracker records only" applied
    one layer up, exactly `research.promotion.recommend_promotion`'s own
    discipline)."""
    if report.sample_count < min_sample_size:
        return "HOLD_RECOMMENDED", (
            f"sample_count={report.sample_count} below minimum {min_sample_size}",
        )
    if report.expectancy is None:
        return "HOLD_RECOMMENDED", ("expectancy is undefined",)
    if report.expectancy <= 0:
        return "REJECT_RECOMMENDED", (
            f"expectancy={report.expectancy} is not positive over "
            f"sample_count={report.sample_count}",
        )
    if (
        report.out_of_sample_degradation is not None
        and report.out_of_sample_degradation >= Decimal(1)
    ):
        return "REJECT_RECOMMENDED", (
            f"out_of_sample_degradation={report.out_of_sample_degradation} indicates "
            "the in-sample effect did not survive out-of-sample",
        )
    return "ADVANCE_RECOMMENDED", (
        f"expectancy={report.expectancy} positive over sample_count="
        f"{report.sample_count} meeting minimum {min_sample_size}",
    )


def generate_and_record_evidence_report(
    *,
    unit_id: str,
    in_sample_samples: Sequence[FeatureSample],
    out_of_sample_samples: Sequence[FeatureSample] | None = None,
    parameter_sensitivity_expectancies: Sequence[Decimal] | None = None,
    min_sample_size: int = MIN_SAMPLE_SIZE_FOR_EVIDENCE,
    at: datetime | None = None,
) -> tuple[EvidenceReport, GradedEvidenceReport]:
    """The one entry point that both computes an `EvidenceReport` *and*
    persists its consequences: the overall evidence grade (`discovery.
    research_unit.record_evidence_grade`) and the promotion
    recommendation (`discovery.lifecycle.record_promotion_recommendation`)
    -- the single, evidence-driven input `approve_research_unit` will
    later require. Ordinary reporting/inspection callers that do not
    intend to move a research unit's lifecycle forward should call
    `generate_evidence_report` directly instead, which persists
    nothing."""
    report = generate_evidence_report(
        in_sample_samples=in_sample_samples,
        out_of_sample_samples=out_of_sample_samples,
        parameter_sensitivity_expectancies=parameter_sensitivity_expectancies,
        min_sample_size=min_sample_size,
    )
    graded = grade_evidence_report(report, min_sample_size=min_sample_size)
    _, reasons = recommend_promotion(report, min_sample_size=min_sample_size)
    effective_at = at if at is not None else datetime.now(UTC)
    record_evidence_grade(
        unit_id=unit_id,
        grade=_overall_evidence_status(graded),
        at=effective_at,
    )
    record_promotion_recommendation(
        unit_id=unit_id,
        recommendation=report.promotion_recommendation,
        reasons=reasons,
        at=effective_at,
    )
    return report, graded
