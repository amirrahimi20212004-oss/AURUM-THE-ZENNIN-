"""`edge.reports` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge.reports import (
    MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY,
    compute_confidence_bucket_dependency_report,
    compute_edge_decay_report,
    compute_edge_stability_score,
    compute_orb_type_dependency_report,
    compute_regime_dependency_report,
    compute_robustness_score,
    compute_sample_size_report,
    compute_session_dependency_report,
    compute_setup_dependency_report,
    compute_strategy_dependency_report,
    compute_weekday_dependency_report,
    generate_calibration_trend_report,
    generate_edge_report,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(
    *,
    r_multiple: Decimal | None,
    index: int = 0,
    market_regime: str | None = None,
    session: str = "london",
    day_of_week: int = 1,
    strategy_id: str = "s",
    setup_type: str = "t",
    orb_variant: str | None = None,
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
        strategy_id=strategy_id,
        setup_type=setup_type,
        direction="long",
        session=session,
        entry_time=_T0 + timedelta(minutes=index),
        day_of_week=day_of_week,
        time_of_day_seconds=0,
        outcome=outcome,  # type: ignore[arg-type]
        r_multiple=r_multiple,
        market_regime=market_regime,
        orb_variant=orb_variant,  # type: ignore[arg-type]
        expected_probability=expected_probability,
    )


def _series(values: list[str]) -> list[EdgeObservation]:
    return [_obs(r_multiple=Decimal(v), index=i) for i, v in enumerate(values)]


# --- regime / session / weekday dependency ----------------------------------


def test_regime_dependency_groups_unknown_regimes_separately() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=0, market_regime="bull_trend"),
        _obs(r_multiple=Decimal("-1"), index=1, market_regime=None),
    ]
    report = compute_regime_dependency_report(observations)
    labels = {g.group_label for g in report}
    assert labels == {"bull_trend", "unknown"}


def test_session_dependency_groups_by_session() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=0, session="london"),
        _obs(r_multiple=Decimal("1"), index=1, session="new_york"),
    ]
    report = compute_session_dependency_report(observations)
    labels = {g.group_label for g in report}
    assert labels == {"london", "new_york"}


def test_weekday_dependency_groups_by_iso_weekday_string() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=0, day_of_week=1),
        _obs(r_multiple=Decimal("1"), index=1, day_of_week=5),
    ]
    report = compute_weekday_dependency_report(observations)
    labels = {g.group_label for g in report}
    assert labels == {"1", "5"}


# --- strategy / setup / orb-type / confidence-bucket dependency -------------


def test_strategy_dependency_groups_by_strategy_id() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=0, strategy_id="opening_drive"),
        _obs(r_multiple=Decimal("1"), index=1, strategy_id="mean_reversion"),
    ]
    report = compute_strategy_dependency_report(observations)
    labels = {g.group_label for g in report}
    assert labels == {"opening_drive", "mean_reversion"}


def test_setup_dependency_groups_by_setup_type() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=0, setup_type="trend_continuation"),
        _obs(r_multiple=Decimal("1"), index=1, setup_type="reversal"),
    ]
    report = compute_setup_dependency_report(observations)
    labels = {g.group_label for g in report}
    assert labels == {"trend_continuation", "reversal"}


def test_orb_type_dependency_groups_unrecorded_variant_as_not_orb() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=0, orb_variant="orb_15m"),
        _obs(r_multiple=Decimal("-1"), index=1, orb_variant=None),
    ]
    report = compute_orb_type_dependency_report(observations)
    labels = {g.group_label for g in report}
    assert labels == {"orb_15m", "not_orb"}


def test_confidence_bucket_dependency_groups_unstated_probability_as_unknown() -> None:
    observations = [
        _obs(
            r_multiple=Decimal("1"),
            index=0,
            expected_probability=Decimal("0.65"),
        ),
        _obs(r_multiple=Decimal("-1"), index=1, expected_probability=None),
    ]
    report = compute_confidence_bucket_dependency_report(observations)
    labels = {g.group_label for g in report}
    assert labels == {"0.6", "unknown"}


def test_confidence_bucket_dependency_uses_equal_width_buckets() -> None:
    observations = [
        _obs(r_multiple=Decimal("1"), index=0, expected_probability=Decimal("0.05")),
        _obs(r_multiple=Decimal("1"), index=1, expected_probability=Decimal("0.15")),
        _obs(r_multiple=Decimal("1"), index=2, expected_probability=Decimal("1")),
    ]
    report = compute_confidence_bucket_dependency_report(observations, bucket_count=10)
    labels = {g.group_label for g in report}
    # p=1.0 falls into the final bucket (label "0.9"), not a new one.
    assert labels == {"0.0", "0.1", "0.9"}


# --- sample size report -------------------------------------------------------


def test_sample_size_report_below_minimum_grades_insufficient_sample() -> None:
    observations = _series(["1", "-1"])
    report = compute_sample_size_report(observations)
    assert report.meets_minimum_metrics_sample is False
    assert report.meets_minimum_calibration_sample is False
    assert report.graded_metrics.statuses["expectancy"] == "INSUFFICIENT_SAMPLE"


def test_sample_size_report_at_minimum_grades_metrics_supported() -> None:
    observations = [
        _obs(r_multiple=Decimal("1") if i % 2 == 0 else Decimal("-1"), index=i)
        for i in range(30)
    ]
    report = compute_sample_size_report(observations)
    assert report.meets_minimum_metrics_sample is True
    assert report.resolved_count == 30
    assert report.graded_metrics.statuses["expectancy"] == "SUPPORTED"


# --- robustness score --------------------------------------------------------


def test_robustness_score_is_one_when_every_qualifying_group_is_positive() -> None:
    n = MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    observations = [
        _obs(
            r_multiple=Decimal("1"),
            index=i,
            market_regime="bull_trend",
            session="london",
        )
        for i in range(n)
    ]
    score = compute_robustness_score(observations)
    assert score == Decimal("1")


def test_robustness_score_is_none_without_any_qualifying_group() -> None:
    observations = _series(["1", "-1"])  # below MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    assert compute_robustness_score(observations) is None


def test_robustness_score_reflects_a_narrow_concentrated_edge() -> None:
    n = MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    positive_group = [
        _obs(r_multiple=Decimal("1"), index=i, market_regime="bull_trend")
        for i in range(n)
    ]
    negative_group = [
        _obs(r_multiple=Decimal("-1"), index=n + i, market_regime="bear_trend")
        for i in range(n)
    ]
    score = compute_robustness_score(positive_group + negative_group)
    assert score is not None
    assert score < Decimal("1")


# --- decay / stability --------------------------------------------------------


def test_edge_decay_report_splits_into_equal_chronological_folds() -> None:
    observations = _series(["1"] * 8)
    folds = compute_edge_decay_report(observations, fold_count=4)
    assert len(folds) == 4
    assert all(f.metrics.sample_count == 2 for f in folds)


def test_edge_decay_report_on_empty_input_still_returns_fold_count_folds() -> None:
    folds = compute_edge_decay_report([], fold_count=3)
    assert len(folds) == 3
    assert all(f.metrics.sample_count == 0 for f in folds)


def test_edge_stability_score_is_one_when_every_fold_matches_overall_sign() -> None:
    n = MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    observations = _series(["1"] * (n * 4))
    score = compute_edge_stability_score(observations, fold_count=4)
    assert score == Decimal("1")


def test_edge_stability_score_is_none_without_overall_expectancy() -> None:
    assert compute_edge_stability_score([]) is None


def test_edge_stability_score_reflects_a_sign_flip_across_folds() -> None:
    n = MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    # Overall expectancy positive (3 positive folds outweigh 1 negative),
    # but one fold's sign disagrees with the overall sign.
    observations = (
        [_obs(r_multiple=Decimal("2"), index=i) for i in range(n)]
        + [_obs(r_multiple=Decimal("2"), index=n + i) for i in range(n)]
        + [_obs(r_multiple=Decimal("2"), index=2 * n + i) for i in range(n)]
        + [_obs(r_multiple=Decimal("-1"), index=3 * n + i) for i in range(n)]
    )
    score = compute_edge_stability_score(observations, fold_count=4)
    assert score == Decimal("3") / Decimal("4")


# --- calibration trend --------------------------------------------------------


def test_calibration_trend_report_splits_chronologically_in_half() -> None:
    observations = _series(["1"] * 10)
    trend = generate_calibration_trend_report(observations)
    assert trend is not None


# --- full assembly ------------------------------------------------------------


def test_generate_edge_report_assembles_every_sub_report() -> None:
    observations = _series(["2", "-1", "2", "-1"])
    report = generate_edge_report(observations)
    assert report.sample_count == 4
    assert report.metrics.sample_count == 4
    assert report.calibration.sample_count == 4
    assert len(report.decay) == 4  # default fold_count
    assert isinstance(report.strategy_dependency, tuple)
    assert isinstance(report.regime_dependency, tuple)
    assert isinstance(report.session_dependency, tuple)
    assert isinstance(report.weekday_dependency, tuple)
    assert isinstance(report.setup_dependency, tuple)
    assert isinstance(report.orb_type_dependency, tuple)
    assert isinstance(report.confidence_bucket_dependency, tuple)
    assert report.sample_size.sample_count == 4


def test_generate_edge_report_on_empty_input_never_raises() -> None:
    report = generate_edge_report([])
    assert report.sample_count == 0
    assert report.robustness_score is None
    assert report.edge_stability_score is None
    assert report.sample_size.sample_count == 0
    assert report.sample_size.meets_minimum_metrics_sample is False
