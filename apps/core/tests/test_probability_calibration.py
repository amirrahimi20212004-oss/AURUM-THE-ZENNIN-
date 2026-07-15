"""`probability.calibration` tests — proves this module is a pure
re-export with zero reimplementation drift from `edge.calibration`.
Pure functions — no database required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge import EdgeObservation
from aurum_core.edge import calibration as edge_calibration
from aurum_core.probability import calibration as probability_calibration

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(*, index: int, outcome: str, expected_probability: Decimal) -> EdgeObservation:
    r_multiple = Decimal("1") if outcome == "win" else Decimal("-1")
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


def _series(n: int) -> list[EdgeObservation]:
    return [
        _obs(
            index=i,
            outcome="win" if i % 2 == 0 else "loss",
            expected_probability=Decimal("0.5"),
        )
        for i in range(n)
    ]


def test_module_re_exports_identical_function_objects() -> None:
    """Not merely "produces the same result" — the exact same function
    object, proving zero reimplementation exists anywhere in this
    module."""
    assert (
        probability_calibration.generate_calibration_report
        is edge_calibration.generate_calibration_report
    )
    assert (
        probability_calibration.compute_brier_score
        is edge_calibration.compute_brier_score
    )
    assert (
        probability_calibration.compute_expected_calibration_error
        is edge_calibration.compute_expected_calibration_error
    )
    assert (
        probability_calibration.compute_maximum_calibration_error
        is edge_calibration.compute_maximum_calibration_error
    )
    assert (
        probability_calibration.compute_probability_drift
        is edge_calibration.compute_probability_drift
    )
    assert (
        probability_calibration.compute_confidence_drift
        is edge_calibration.compute_confidence_drift
    )


def test_generate_calibration_report_delegates_correctly() -> None:
    observations = _series(40)
    report = probability_calibration.generate_calibration_report(observations)
    assert report.sample_count == 40
    assert report.resolved_count == 40
    assert report.meets_minimum_sample is True


def test_min_sample_size_constant_matches_edge() -> None:
    assert (
        probability_calibration.MIN_SAMPLE_SIZE_FOR_CALIBRATION
        == edge_calibration.MIN_SAMPLE_SIZE_FOR_CALIBRATION
    )
