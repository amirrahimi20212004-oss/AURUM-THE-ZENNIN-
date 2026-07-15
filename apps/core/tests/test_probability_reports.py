"""`probability.reports` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge import EdgeObservation
from aurum_core.probability.reports import (
    compute_confidence_bucket_probability_report,
    compute_orb_type_probability_report,
    compute_regime_probability_report,
    compute_risk_profile_probability_report,
    compute_session_probability_report,
    compute_strategy_probability_report,
    compute_time_window_probability_report,
    compute_weekday_probability_report,
    find_highest_probability_setups,
    find_largest_calibration_errors,
    find_largest_confidence_changes,
    find_least_stable_strategies,
    find_lowest_probability_setups,
    find_most_stable_strategies,
    find_strongest_edge,
    find_weakest_edge,
    generate_probability_report,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(
    *,
    index: int,
    r_multiple: Decimal | None,
    strategy_id: str = "s",
    market_regime: str | None = None,
    session: str = "london",
    day_of_week: int = 1,
    orb_variant: str | None = None,
    expected_probability: Decimal | None = None,
    time_of_day_seconds: int = 0,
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
        setup_type="t",
        direction="long",
        session=session,
        entry_time=_T0 + timedelta(minutes=index),
        day_of_week=day_of_week,
        time_of_day_seconds=time_of_day_seconds,
        outcome=outcome,  # type: ignore[arg-type]
        r_multiple=r_multiple,
        market_regime=market_regime,
        orb_variant=orb_variant,  # type: ignore[arg-type]
        expected_probability=expected_probability,
    )


# --- conditional-probability reports (one per dimension) -----------------------


def test_strategy_probability_report_groups_by_strategy() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), strategy_id="a"),
        _obs(index=1, r_multiple=Decimal("1"), strategy_id="b"),
    ]
    report = compute_strategy_probability_report(observations)
    assert {g.group_label for g in report} == {"a", "b"}


def test_regime_probability_report_groups_unknown_separately() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), market_regime="bull_trend"),
        _obs(index=1, r_multiple=Decimal("1"), market_regime=None),
    ]
    report = compute_regime_probability_report(observations)
    assert {g.group_label for g in report} == {"bull_trend", "unknown"}


def test_session_probability_report_groups_by_session() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), session="london"),
        _obs(index=1, r_multiple=Decimal("1"), session="new_york"),
    ]
    report = compute_session_probability_report(observations)
    assert {g.group_label for g in report} == {"london", "new_york"}


def test_weekday_probability_report_groups_by_weekday() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), day_of_week=1),
        _obs(index=1, r_multiple=Decimal("1"), day_of_week=5),
    ]
    report = compute_weekday_probability_report(observations)
    assert {g.group_label for g in report} == {"1", "5"}


def test_orb_type_probability_report_groups_not_orb_separately() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), orb_variant="orb_15m"),
        _obs(index=1, r_multiple=Decimal("1"), orb_variant=None),
    ]
    report = compute_orb_type_probability_report(observations)
    assert {g.group_label for g in report} == {"orb_15m", "not_orb"}


def test_confidence_bucket_probability_report_groups_by_bucket() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), expected_probability=Decimal("0.65")),
        _obs(index=1, r_multiple=Decimal("1"), expected_probability=None),
    ]
    report = compute_confidence_bucket_probability_report(observations)
    assert {g.group_label for g in report} == {"0.6", "unknown"}


def test_time_window_probability_report_groups_by_hour() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), time_of_day_seconds=0),
        _obs(index=1, r_multiple=Decimal("1"), time_of_day_seconds=3600),
    ]
    report = compute_time_window_probability_report(observations)
    assert {g.group_label for g in report} == {"00", "01"}


def test_risk_profile_probability_report_defaults_to_unknown() -> None:
    observations = [_obs(index=0, r_multiple=Decimal("1"))]
    report = compute_risk_profile_probability_report(observations)
    assert {g.group_label for g in report} == {"unknown"}


def test_risk_profile_probability_report_with_resolver() -> None:
    observations = [
        _obs(index=0, r_multiple=Decimal("1"), strategy_id="a"),
        _obs(index=1, r_multiple=Decimal("1"), strategy_id="b"),
    ]
    report = compute_risk_profile_probability_report(
        observations,
        risk_profile_of=lambda o: "tight" if o.strategy_id == "a" else "loose",
    )
    assert {g.group_label for g in report} == {"tight", "loose"}


# --- ranking: highest / lowest probability setups -------------------------------


def _alternating_group(
    strategy_id: str, n: int, *, win_every: int, start_index: int
) -> list[EdgeObservation]:
    return [
        _obs(
            index=start_index + i,
            r_multiple=Decimal("1") if i % win_every != 0 else Decimal("-1"),
            strategy_id=strategy_id,
        )
        for i in range(n)
    ]


def test_find_highest_and_lowest_probability_setups() -> None:
    strong = _alternating_group("strong", 30, win_every=10, start_index=0)  # ~90% win
    weak = _alternating_group("weak", 30, win_every=2, start_index=30)  # ~50% win
    grouped = compute_strategy_probability_report(strong + weak)

    highest = find_highest_probability_setups(grouped, top_n=1)
    lowest = find_lowest_probability_setups(grouped, top_n=1)

    assert highest[0].group_label == "strong"
    assert lowest[0].group_label == "weak"


def test_ranking_excludes_groups_with_none_rank_value() -> None:
    """Below `MIN_SAMPLE_SIZE_FOR_PROBABILITY`, `win_probability` is
    `None` — such a group must never be sorted as if it were the
    lowest (or highest) possible value."""
    tiny = [_obs(index=0, r_multiple=Decimal("1"), strategy_id="tiny")]
    grouped = compute_strategy_probability_report(tiny)
    assert find_highest_probability_setups(grouped) == ()
    assert find_lowest_probability_setups(grouped) == ()


# --- ranking: strongest / weakest edge -------------------------------------------


def test_find_strongest_and_weakest_edge() -> None:
    positive = [
        _obs(index=i, r_multiple=Decimal("2"), strategy_id="pos") for i in range(10)
    ]
    negative = [
        _obs(index=10 + i, r_multiple=Decimal("-2"), strategy_id="neg")
        for i in range(10)
    ]
    grouped = compute_strategy_probability_report(positive + negative)

    strongest = find_strongest_edge(grouped, top_n=1)
    weakest = find_weakest_edge(grouped, top_n=1)

    assert strongest[0].group_label == "pos"
    assert weakest[0].group_label == "neg"


# --- ranking: largest calibration errors -----------------------------------------


def test_find_largest_calibration_errors() -> None:
    well_calibrated = [
        _obs(
            index=i,
            r_multiple=Decimal("1") if i % 2 == 0 else Decimal("-1"),
            strategy_id="well",
            expected_probability=Decimal("0.5"),
        )
        for i in range(40)
    ]
    poorly_calibrated = [
        _obs(
            index=40 + i,
            r_multiple=Decimal("1"),
            strategy_id="poor",
            expected_probability=Decimal("0.1"),
        )
        for i in range(40)
    ]
    grouped = compute_strategy_probability_report(well_calibrated + poorly_calibrated)
    largest = find_largest_calibration_errors(grouped, top_n=1)
    assert largest[0].group_label == "poor"


# --- ranking: largest confidence changes -----------------------------------------


def test_find_largest_confidence_changes() -> None:
    stable_confidence = [
        _obs(
            index=i,
            r_multiple=Decimal("1"),
            strategy_id="stable",
            expected_probability=Decimal("0.5"),
        )
        for i in range(10)
    ]
    widening_confidence = [
        _obs(
            index=10 + i,
            r_multiple=Decimal("1"),
            strategy_id="widening",
            expected_probability=Decimal("0.5"),
        )
        for i in range(5)
    ] + [
        _obs(
            index=15 + i,
            r_multiple=Decimal("1"),
            strategy_id="widening",
            expected_probability=(Decimal("0.1") if i % 2 == 0 else Decimal("0.9")),
        )
        for i in range(5)
    ]
    observations = stable_confidence + widening_confidence
    changes = find_largest_confidence_changes(observations, top_n=1)
    assert changes[0].group_label == "widening"


# --- ranking: most / least stable strategies -------------------------------------


def test_find_most_and_least_stable_strategies() -> None:
    n = 5  # MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
    stable = [
        _obs(index=i, r_multiple=Decimal("1"), strategy_id="stable")
        for i in range(n * 4)
    ]
    unstable = [
        _obs(
            index=n * 4 + i,
            r_multiple=Decimal("2") if i < n * 3 else Decimal("-1"),
            strategy_id="unstable",
        )
        for i in range(n * 4)
    ]
    observations = stable + unstable

    most_stable = find_most_stable_strategies(observations, top_n=1)
    least_stable = find_least_stable_strategies(observations, top_n=1)

    assert most_stable[0].group_label == "stable"
    assert most_stable[0].rank_value == Decimal("1")
    assert least_stable[0].group_label == "unstable"


# --- full assembly ----------------------------------------------------------------


def test_generate_probability_report_assembles_every_sub_report() -> None:
    observations = [
        _obs(index=i, r_multiple=Decimal("1") if i % 2 == 0 else Decimal("-1"))
        for i in range(40)
    ]
    report = generate_probability_report(observations)
    assert report.overall.sample_count == 40
    assert isinstance(report.strategy_dependency, tuple)
    assert isinstance(report.regime_dependency, tuple)
    assert isinstance(report.session_dependency, tuple)
    assert isinstance(report.weekday_dependency, tuple)
    assert isinstance(report.orb_type_dependency, tuple)
    assert isinstance(report.confidence_bucket_dependency, tuple)
    assert isinstance(report.risk_profile_dependency, tuple)
    assert isinstance(report.time_window_dependency, tuple)
    assert isinstance(report.highest_probability_setups, tuple)
    assert isinstance(report.lowest_probability_setups, tuple)
    assert isinstance(report.strongest_edge, tuple)
    assert isinstance(report.weakest_edge, tuple)
    assert isinstance(report.largest_calibration_errors, tuple)
    assert isinstance(report.largest_confidence_changes, tuple)
    assert isinstance(report.most_stable_strategies, tuple)
    assert isinstance(report.least_stable_strategies, tuple)


def test_generate_probability_report_on_empty_input_never_raises() -> None:
    report = generate_probability_report([])
    assert report.overall.sample_count == 0
    assert report.strategy_dependency == ()
    assert report.highest_probability_setups == ()
