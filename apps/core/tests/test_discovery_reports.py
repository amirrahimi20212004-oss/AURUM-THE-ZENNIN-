"""`discovery.reports`/`discovery.evidence.generate_and_record_evidence_report`
integration tests. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_core.discovery.evidence import generate_and_record_evidence_report
from aurum_core.discovery.feature_experiments import FeatureSample
from aurum_core.discovery.lifecycle import get_latest_promotion_recommendation
from aurum_core.discovery.reports import generate_research_unit_dossier
from aurum_core.discovery.research_unit import (
    ResearchUnit,
    get_latest_evidence_grade,
    register_research_unit,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _unit_id() -> str:
    return f"discovery-reports-test-{uuid4().hex[:12]}"


def _samples(n: int, *, outcome: Decimal) -> tuple[FeatureSample, ...]:
    return tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=outcome,
            observed_at=_T0 + timedelta(days=i),
        )
        for i in range(n)
    )


def _mixed_samples(n: int) -> tuple[FeatureSample, ...]:
    """Mostly winning, with periodic losses across two regimes -- unlike
    an all-identical-outcome fixture, every core metric (profit factor,
    Sharpe, Sortino, Martin ratio, regime dependence) is genuinely
    computable here (non-zero variance, at least one loss, at least one
    real drawdown, at least two regimes each with a computable
    expectancy), so an honest evidence grade of `SUPPORTED` is actually
    reachable."""
    return tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal("-0.5") if i % 4 == 0 else Decimal("1"),
            observed_at=_T0 + timedelta(days=i),
            regime="bull_trend" if i % 2 == 0 else "bear_trend",
        )
        for i in range(n)
    )


def _register(unit_id: str) -> ResearchUnit:
    return register_research_unit(
        unit_id=unit_id,
        title="Entropy predicts continuation",
        description="High permutation entropy precedes trend continuation.",
        creator="test-suite",
        hypothesis_type="trend_continuation",
        expected_behaviour="Positive expectancy when entropy is high.",
        required_features=("permutation_entropy",),
        target_instrument_class="forex",
        supported_timeframes=("H1",),
        expected_holding_horizon="2-6 hours",
    )


def test_generate_and_record_evidence_report_persists_grade_and_recommendation() -> (
    None
):
    unit_id = _unit_id()
    _register(unit_id)
    report, _graded = generate_and_record_evidence_report(
        unit_id=unit_id,
        in_sample_samples=_mixed_samples(40),
        out_of_sample_samples=_mixed_samples(40),
        parameter_sensitivity_expectancies=[
            Decimal("0.6"),
            Decimal("0.65"),
            Decimal("0.55"),
        ],
    )
    assert report.promotion_recommendation == "ADVANCE_RECOMMENDED"
    assert get_latest_evidence_grade(unit_id) == "SUPPORTED"
    latest = get_latest_promotion_recommendation(unit_id)
    assert latest is not None
    recommendation, _ = latest
    assert recommendation == "ADVANCE_RECOMMENDED"


def test_generate_and_record_evidence_report_marks_insufficient_sample() -> None:
    unit_id = _unit_id()
    _register(unit_id)
    generate_and_record_evidence_report(
        unit_id=unit_id, in_sample_samples=_samples(5, outcome=Decimal("1"))
    )
    assert get_latest_evidence_grade(unit_id) == "INSUFFICIENT_SAMPLE"


def test_research_unit_evidence_grade_reflects_latest_report() -> None:
    unit_id = _unit_id()
    unit_before = _register(unit_id)
    assert unit_before.evidence_grade is None
    generate_and_record_evidence_report(
        unit_id=unit_id,
        in_sample_samples=_mixed_samples(40),
        out_of_sample_samples=_mixed_samples(40),
        parameter_sensitivity_expectancies=[
            Decimal("0.6"),
            Decimal("0.65"),
            Decimal("0.55"),
        ],
    )
    from aurum_core.discovery.research_unit import get_research_unit

    unit_after = get_research_unit(unit_id)
    assert unit_after.evidence_grade == "SUPPORTED"


def test_generate_research_unit_dossier_assembles_unit_and_history() -> None:
    unit_id = _unit_id()
    _register(unit_id)
    report, graded = generate_and_record_evidence_report(
        unit_id=unit_id, in_sample_samples=_samples(40, outcome=Decimal("1"))
    )
    dossier = generate_research_unit_dossier(
        unit_id, evidence_report=report, graded_evidence=graded
    )
    assert dossier.research_unit.unit_id == unit_id
    assert dossier.status_history[0]["status"] == "draft"
    assert dossier.evidence_report is report
    assert dossier.graded_evidence is graded
    assert dossier.validation_report is None
