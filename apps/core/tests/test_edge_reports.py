"""`edge.reports` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge.reports import (
    MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY,
    compute_edge_decay_report,
    compute_edge_stability_score,
    compute_regime_dependency_report,
    compute_robustness_score,
    compute_session_dependency_report,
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
        source_reference="src",
        recorded_at=_T0 + timedelta(minutes=index),
        strategy_id="s",
        setup_type="t",
        direction="long",
        session=session,
        entry_time=_T0 + timedelta(minutes=index),
        day_of_week=day_of_week,
        time_of_day_seconds=0,
        outcome=outcome,  # type: ignore[arg-type]
        r_multiple=r_multiple,
        market_regime=market_regime,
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
    assert isinstance(report.regime_dependency, tuple)
    assert isinstance(report.session_dependency, tuple)
    assert isinstance(report.weekday_dependency, tuple)


def test_generate_edge_report_on_empty_input_never_raises() -> None:
    report = generate_edge_report([])
    assert report.sample_count == 0
    assert report.robustness_score is None
    assert report.edge_stability_score is None
