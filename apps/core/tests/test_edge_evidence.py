"""`edge.evidence` tests (Milestone 17 "EVIDENCE RULES": "No statistical
confidence may be displayed until minimum sample thresholds are
satisfied... Every metric must expose one of: SUPPORTED / UNSUPPORTED /
INSUFFICIENT_SAMPLE. Never fabricate certainty."). Pure functions — no
database required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge.calibration import (
    MIN_SAMPLE_SIZE_FOR_CALIBRATION,
    generate_calibration_report,
)
from aurum_core.edge.evidence import (
    ALL_EVIDENCE_STATUSES,
    evaluate_evidence_status,
    grade_calibration_report,
    grade_edge_metrics,
)
from aurum_core.edge.metrics import (
    MIN_SAMPLE_SIZE_FOR_EDGE_METRICS,
    generate_edge_metrics,
)
from aurum_core.edge.observations import EdgeObservation

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(
    *,
    r_multiple: Decimal | None,
    index: int,
    expected_probability: Decimal | None = None,
) -> EdgeObservation:
    if r_multiple is None:
        outcome = "unresolved"
    elif r_multiple > 0:
        outcome = "win"
    elif r_multiple < 0:
        outcome = "loss"
    else:
        outcome = "breakeven"
    return EdgeObservation(
        observation_id=f"obs-{index}",
        source_reference=f"src-{index}",
        recorded_at=_T0 + timedelta(minutes=index),
        strategy_id="s",
        setup_type="t",
        direction="long",
        session="london",
        entry_time=_T0 + timedelta(minutes=index),
        day_of_week=1,
        time_of_day_seconds=0,
        outcome=outcome,  # type: ignore[arg-type]
        r_multiple=r_multiple,
        expected_probability=expected_probability,
    )


def _all_wins(n: int) -> list[EdgeObservation]:
    return [_obs(r_multiple=Decimal("1"), index=i) for i in range(n)]


def _alternating(n: int) -> list[EdgeObservation]:
    return [
        _obs(r_multiple=Decimal("1") if i % 2 == 0 else Decimal("-1"), index=i)
        for i in range(n)
    ]


# --- evaluate_evidence_status -------------------------------------------------


def test_status_is_insufficient_sample_below_minimum() -> None:
    status = evaluate_evidence_status(
        value=Decimal("1"), resolved_count=5, min_sample_size=30
    )
    assert status == "INSUFFICIENT_SAMPLE"


def test_status_is_unsupported_at_minimum_with_no_value() -> None:
    status = evaluate_evidence_status(value=None, resolved_count=30, min_sample_size=30)
    assert status == "UNSUPPORTED"


def test_status_is_supported_at_minimum_with_a_value() -> None:
    status = evaluate_evidence_status(
        value=Decimal("1"), resolved_count=30, min_sample_size=30
    )
    assert status == "SUPPORTED"


def test_insufficient_sample_wins_over_a_present_value() -> None:
    """Sample-size honesty always takes precedence: a computed value
    below the minimum is still graded `INSUFFICIENT_SAMPLE`, never
    `SUPPORTED` merely because a number happens to exist."""
    status = evaluate_evidence_status(
        value=Decimal("42"), resolved_count=1, min_sample_size=30
    )
    assert status == "INSUFFICIENT_SAMPLE"


def test_all_evidence_statuses_constant_matches_the_three_documented_values() -> None:
    assert {"SUPPORTED", "UNSUPPORTED", "INSUFFICIENT_SAMPLE"} == ALL_EVIDENCE_STATUSES


# --- grade_edge_metrics --------------------------------------------------------


def test_grade_edge_metrics_below_minimum_marks_every_metric_insufficient() -> None:
    observations = _alternating(4)
    metrics = generate_edge_metrics(observations)
    graded = grade_edge_metrics(metrics)
    assert graded.resolved_count == 4
    assert graded.min_sample_size == MIN_SAMPLE_SIZE_FOR_EDGE_METRICS
    assert graded.statuses["expectancy"] == "INSUFFICIENT_SAMPLE"
    assert graded.statuses["sharpe_ratio"] == "INSUFFICIENT_SAMPLE"


def test_grade_edge_metrics_at_minimum_supports_a_computable_metric() -> None:
    observations = _alternating(MIN_SAMPLE_SIZE_FOR_EDGE_METRICS)
    metrics = generate_edge_metrics(observations)
    graded = grade_edge_metrics(metrics)
    assert graded.statuses["expectancy"] == "SUPPORTED"
    assert graded.statuses["profit_factor"] == "SUPPORTED"


def test_grade_edge_metrics_at_minimum_marks_a_structurally_absent_metric_unsupported() -> (
    None
):
    """All-wins: `profit_factor` is structurally `None` (no losses to
    divide by) even though the sample is large enough — `UNSUPPORTED`,
    not `INSUFFICIENT_SAMPLE`."""
    observations = _all_wins(MIN_SAMPLE_SIZE_FOR_EDGE_METRICS)
    metrics = generate_edge_metrics(observations)
    assert metrics.profit_factor is None
    graded = grade_edge_metrics(metrics)
    assert graded.statuses["profit_factor"] == "UNSUPPORTED"
    assert graded.statuses["expectancy"] == "SUPPORTED"


def test_grade_edge_metrics_excludes_non_gradable_bookkeeping_fields() -> None:
    observations = _alternating(4)
    metrics = generate_edge_metrics(observations)
    graded = grade_edge_metrics(metrics)
    assert "sample_count" not in graded.statuses
    assert "resolved_count" not in graded.statuses


def test_grade_edge_metrics_honours_a_caller_supplied_minimum() -> None:
    observations = _alternating(4)
    metrics = generate_edge_metrics(observations)
    graded = grade_edge_metrics(metrics, min_sample_size=2)
    assert graded.min_sample_size == 2
    assert graded.statuses["expectancy"] == "SUPPORTED"


# --- grade_calibration_report ---------------------------------------------------


def test_grade_calibration_report_below_minimum_marks_every_metric_insufficient() -> (
    None
):
    observations = [
        _obs(r_multiple=Decimal("1"), index=i, expected_probability=Decimal("0.6"))
        for i in range(4)
    ]
    report = generate_calibration_report(observations)
    graded = grade_calibration_report(report)
    assert graded.min_sample_size == MIN_SAMPLE_SIZE_FOR_CALIBRATION
    assert graded.statuses["observed_win_rate"] == "INSUFFICIENT_SAMPLE"
    assert graded.statuses["brier_score"] == "INSUFFICIENT_SAMPLE"


def test_grade_calibration_report_at_minimum_supports_computable_statistics() -> None:
    n = MIN_SAMPLE_SIZE_FOR_CALIBRATION
    observations = [
        _obs(
            r_multiple=Decimal("1") if i % 2 == 0 else Decimal("-1"),
            index=i,
            expected_probability=Decimal("0.5"),
        )
        for i in range(n)
    ]
    report = generate_calibration_report(observations)
    graded = grade_calibration_report(report)
    assert graded.statuses["observed_win_rate"] == "SUPPORTED"
    assert graded.statuses["brier_score"] == "SUPPORTED"


def test_grade_calibration_report_excludes_structural_fields() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=i, expected_probability=Decimal("0.6"))
        for i in range(4)
    ]
    report = generate_calibration_report(observations)
    graded = grade_calibration_report(report)
    assert "buckets" not in graded.statuses
    assert "confidence_distribution" not in graded.statuses
    assert "meets_minimum_sample" not in graded.statuses
