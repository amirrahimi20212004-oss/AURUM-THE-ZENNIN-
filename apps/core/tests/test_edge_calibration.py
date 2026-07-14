"""`edge.calibration` tests. Pure functions — no database required
(`EdgeObservation` is constructed directly in memory; only
`record_edge_observation`/`get_edge_observation`/`list_edge_observations`
touch Postgres)."""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.edge.calibration import (
    MIN_SAMPLE_SIZE_FOR_CALIBRATION,
    compute_brier_score,
    compute_calibration_error,
    compute_calibration_ratio,
    compute_confidence_distribution,
    compute_confidence_drift,
    compute_estimated_probability,
    compute_expected_calibration_error,
    compute_maximum_calibration_error,
    compute_observed_win_rate,
    compute_probability_buckets,
    compute_probability_drift,
    generate_calibration_report,
)
from aurum_core.edge.observations import EdgeObservation

_T = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(
    *,
    outcome: str = "win",
    expected_probability: Decimal | None = None,
    index: int = 0,
) -> EdgeObservation:
    r_multiple = {
        "win": Decimal("1"),
        "loss": Decimal("-1"),
        "breakeven": Decimal("0"),
    }.get(outcome)
    return EdgeObservation(
        observation_id=f"obs-{index}",
        source_reference="src",
        recorded_at=_T,
        strategy_id="s",
        setup_type="t",
        direction="long",
        session="london",
        entry_time=_T,
        day_of_week=1,
        time_of_day_seconds=0,
        outcome=outcome,  # type: ignore[arg-type]
        r_multiple=r_multiple,
        expected_probability=expected_probability,
    )


# --- observed win rate / estimated probability / calibration ratio -------


def test_observed_win_rate_counts_wins_and_losses_only() -> None:
    observations = [_obs(outcome="win", index=0), _obs(outcome="loss", index=1)]
    assert compute_observed_win_rate(observations) == Decimal("0.5")


def test_observed_win_rate_excludes_breakeven_and_unresolved() -> None:
    observations = [
        _obs(outcome="win", index=0),
        _obs(outcome="breakeven", index=1),
        _obs(outcome="unresolved", index=2),
    ]
    assert compute_observed_win_rate(observations) == Decimal("1")


def test_observed_win_rate_is_none_with_no_resolved_trades() -> None:
    assert compute_observed_win_rate([_obs(outcome="unresolved", index=0)]) is None


def test_estimated_probability_is_mean_of_stated_values() -> None:
    observations = [
        _obs(expected_probability=Decimal("0.6"), index=0),
        _obs(expected_probability=Decimal("0.4"), index=1),
    ]
    assert compute_estimated_probability(observations) == Decimal("0.5")


def test_estimated_probability_is_none_without_any_stated_value() -> None:
    assert compute_estimated_probability([_obs(index=0)]) is None


def test_calibration_ratio_above_one_means_overconfident() -> None:
    ratio = compute_calibration_ratio(
        estimated_probability=Decimal("0.8"), observed_win_rate=Decimal("0.4")
    )
    assert ratio == Decimal("2")


def test_calibration_ratio_is_none_when_observed_is_zero() -> None:
    assert (
        compute_calibration_ratio(
            estimated_probability=Decimal("0.5"), observed_win_rate=Decimal("0")
        )
        is None
    )


def test_calibration_error_is_absolute_difference() -> None:
    error = compute_calibration_error(
        estimated_probability=Decimal("0.7"), observed_win_rate=Decimal("0.5")
    )
    assert error == Decimal("0.2")


# --- Brier score -----------------------------------------------------------


def test_brier_score_is_zero_for_perfect_confident_predictions() -> None:
    observations = [
        _obs(outcome="win", expected_probability=Decimal("1"), index=i)
        for i in range(30)
    ]
    assert compute_brier_score(observations) == Decimal("0")


def test_brier_score_is_one_for_maximally_wrong_predictions() -> None:
    observations = [
        _obs(outcome="loss", expected_probability=Decimal("1"), index=i)
        for i in range(30)
    ]
    assert compute_brier_score(observations) == Decimal("1")


def test_brier_score_is_none_below_minimum_sample() -> None:
    observations = [
        _obs(outcome="win", expected_probability=Decimal("1"), index=i)
        for i in range(MIN_SAMPLE_SIZE_FOR_CALIBRATION - 1)
    ]
    assert compute_brier_score(observations) is None


# --- probability buckets / ECE / MCE ---------------------------------------


def test_probability_buckets_partition_into_ten_equal_width_buckets() -> None:
    buckets = compute_probability_buckets([])
    assert len(buckets) == 10
    assert buckets[0].lower_bound == Decimal("0")
    assert buckets[0].upper_bound == Decimal("0.1")
    assert buckets[-1].upper_bound == Decimal("1")


def test_probability_of_exactly_one_falls_in_the_last_bucket() -> None:
    observations = [_obs(outcome="win", expected_probability=Decimal("1"), index=0)]
    buckets = compute_probability_buckets(observations)
    assert buckets[-1].sample_count == 1
    assert all(b.sample_count == 0 for b in buckets[:-1])


def test_empty_bucket_reports_none_not_a_fabricated_midpoint() -> None:
    buckets = compute_probability_buckets([])
    assert all(b.sample_count == 0 for b in buckets)
    assert all(b.mean_predicted_probability is None for b in buckets)
    assert all(b.observed_win_rate is None for b in buckets)


def test_ece_is_zero_for_perfectly_calibrated_buckets() -> None:
    """Perfect calibration: every observation stating `p=1.0` actually
    won — the bucket's mean predicted probability (1.0) exactly matches
    its observed win rate (1.0), so the gap is zero."""
    observations = [
        _obs(outcome="win", expected_probability=Decimal("1"), index=i)
        for i in range(10)
    ]
    buckets = compute_probability_buckets(observations)
    assert compute_expected_calibration_error(buckets) == Decimal("0")


def test_mce_captures_the_single_worst_bucket() -> None:
    observations = [
        _obs(outcome="loss", expected_probability=Decimal("0.95"), index=0),
        _obs(outcome="win", expected_probability=Decimal("0.05"), index=1),
    ]
    buckets = compute_probability_buckets(observations)
    mce = compute_maximum_calibration_error(buckets)
    assert mce == Decimal("0.95")


def test_ece_and_mce_are_none_for_all_empty_buckets() -> None:
    buckets = compute_probability_buckets([])
    assert compute_expected_calibration_error(buckets) is None
    assert compute_maximum_calibration_error(buckets) is None


# --- confidence distribution -------------------------------------------------


def test_confidence_distribution_counts_every_stated_probability() -> None:
    observations = [
        _obs(expected_probability=Decimal("0.25"), index=0),
        _obs(expected_probability=Decimal("0.28"), index=1),
        _obs(expected_probability=Decimal("0.75"), index=2),
        _obs(expected_probability=None, index=3),
    ]
    distribution = compute_confidence_distribution(observations)
    assert sum(distribution.values()) == 3


# --- calibration report -----------------------------------------------------


def test_calibration_report_flags_insufficient_sample() -> None:
    report = generate_calibration_report([_obs(outcome="win", index=0)])
    assert report.meets_minimum_sample is False
    assert report.sample_count == 1
    assert report.resolved_count == 1


def test_calibration_report_meets_minimum_sample_at_threshold() -> None:
    observations = [
        _obs(outcome="win", expected_probability=Decimal("0.5"), index=i)
        for i in range(MIN_SAMPLE_SIZE_FOR_CALIBRATION)
    ]
    report = generate_calibration_report(observations)
    assert report.meets_minimum_sample is True
    assert report.observed_win_rate == Decimal("1")


# --- drift -------------------------------------------------------------------


def test_probability_drift_reports_positive_delta_when_confidence_rises() -> None:
    earlier = [_obs(expected_probability=Decimal("0.4"), index=0)]
    later = [_obs(expected_probability=Decimal("0.6"), index=1)]
    drift = compute_probability_drift(
        earlier_observations=earlier, later_observations=later
    )
    assert drift.delta == Decimal("0.2")


def test_probability_drift_is_none_when_a_period_has_no_stated_probability() -> None:
    earlier = [_obs(expected_probability=None, index=0)]
    later = [_obs(expected_probability=Decimal("0.6"), index=1)]
    drift = compute_probability_drift(
        earlier_observations=earlier, later_observations=later
    )
    assert drift.delta is None


def test_confidence_drift_reports_dispersion_change() -> None:
    earlier = [
        _obs(expected_probability=Decimal("0.5"), index=0),
        _obs(expected_probability=Decimal("0.5"), index=1),
    ]
    later = [
        _obs(expected_probability=Decimal("0.1"), index=2),
        _obs(expected_probability=Decimal("0.9"), index=3),
    ]
    drift = compute_confidence_drift(
        earlier_observations=earlier, later_observations=later
    )
    assert drift.earlier_confidence_dispersion == Decimal("0")
    assert drift.later_confidence_dispersion is not None
    assert drift.later_confidence_dispersion > Decimal("0")
    assert drift.delta is not None
    assert drift.delta > Decimal("0")


def test_confidence_drift_is_none_below_two_stated_probabilities() -> None:
    earlier = [_obs(expected_probability=Decimal("0.5"), index=0)]
    later = [_obs(expected_probability=Decimal("0.5"), index=1)]
    drift = compute_confidence_drift(
        earlier_observations=earlier, later_observations=later
    )
    assert drift.earlier_confidence_dispersion is None
    assert drift.later_confidence_dispersion is None
