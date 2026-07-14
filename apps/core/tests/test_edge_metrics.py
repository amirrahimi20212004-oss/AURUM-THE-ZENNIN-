"""`edge.metrics` tests. Pure functions — no database required."""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.edge.metrics import (
    MIN_SAMPLE_SIZE_FOR_EDGE_METRICS,
    compute_confidence_score,
    compute_consistency_score,
    compute_edge_score,
    compute_expectancy,
    compute_kelly_fraction,
    compute_loss_rate,
    compute_max_drawdown,
    compute_payoff_ratio,
    compute_profit_factor,
    compute_recovery_factor,
    compute_risk_of_ruin,
    compute_sample_adequacy_score,
    compute_sharpe_ratio,
    compute_sortino_ratio,
    compute_ulcer_index,
    compute_win_rate,
    generate_edge_metrics,
)
from aurum_core.edge.observations import EdgeObservation

_T = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(*, r_multiple: Decimal | None, index: int = 0) -> EdgeObservation:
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
    )


def _series(values: list[str]) -> list[EdgeObservation]:
    return [_obs(r_multiple=Decimal(v), index=i) for i, v in enumerate(values)]


# --- expectancy / win / loss rate -------------------------------------------


def test_expectancy_is_mean_r_across_resolved_trades() -> None:
    observations = _series(["2", "-1", "2", "-1"])
    assert compute_expectancy(observations) == Decimal("0.5")


def test_win_rate_includes_breakeven_in_denominator() -> None:
    observations = _series(["1", "-1", "0"])
    assert compute_win_rate(observations) == Decimal("1") / Decimal("3")
    assert compute_loss_rate(observations) == Decimal("1") / Decimal("3")


def test_expectancy_is_none_with_no_resolved_trades() -> None:
    assert compute_expectancy([_obs(r_multiple=None, index=0)]) is None


# --- profit factor / payoff ratio -------------------------------------------


def test_profit_factor_matches_research_metrics_formula() -> None:
    observations = _series(["3", "-1"])
    assert compute_profit_factor(observations) == Decimal("3")


def test_profit_factor_is_none_with_no_losses() -> None:
    observations = _series(["2"])
    assert compute_profit_factor(observations) is None


def test_payoff_ratio_compares_average_win_to_average_loss() -> None:
    observations = _series(["4", "2", "-1", "-3"])
    # average win = 3, average loss = 2 -> ratio 1.5
    assert compute_payoff_ratio(observations) == Decimal("1.5")


def test_payoff_ratio_is_none_without_both_a_win_and_a_loss() -> None:
    assert compute_payoff_ratio(_series(["1", "2"])) is None


# --- Kelly fraction (research only) -----------------------------------------


def test_kelly_fraction_matches_textbook_formula() -> None:
    # p=0.6, b=2 -> f* = 0.6 - 0.4/2 = 0.4
    fraction = compute_kelly_fraction(
        win_rate=Decimal("0.6"), payoff_ratio=Decimal("2")
    )
    assert fraction == Decimal("0.4")


def test_kelly_fraction_can_be_negative_and_is_reported_honestly() -> None:
    # p=0.3, b=1 -> f* = 0.3 - 0.7/1 = -0.4
    fraction = compute_kelly_fraction(
        win_rate=Decimal("0.3"), payoff_ratio=Decimal("1")
    )
    assert fraction == Decimal("-0.4")


def test_kelly_fraction_is_none_without_inputs() -> None:
    assert compute_kelly_fraction(win_rate=None, payoff_ratio=Decimal("2")) is None
    assert (
        compute_kelly_fraction(win_rate=Decimal("0.5"), payoff_ratio=Decimal("0"))
        is None
    )


# --- Sharpe / Sortino --------------------------------------------------------


def test_sharpe_ratio_is_none_below_two_observations() -> None:
    assert compute_sharpe_ratio(_series(["1"])) is None


def test_sharpe_ratio_is_none_with_zero_variance() -> None:
    assert compute_sharpe_ratio(_series(["1", "1", "1"])) is None


def test_sharpe_ratio_is_positive_for_a_positive_edge() -> None:
    sharpe = compute_sharpe_ratio(_series(["2", "-1", "1.5", "-0.5"]))
    assert sharpe is not None
    assert sharpe > 0


def test_sortino_ratio_is_none_below_two_downside_observations() -> None:
    assert compute_sortino_ratio(_series(["1", "2", "-1"])) is None


def test_sortino_ratio_ignores_upside_dispersion() -> None:
    sortino = compute_sortino_ratio(_series(["1", "5", "-1", "-1"]))
    assert sortino is not None


# --- drawdown / ulcer / recovery --------------------------------------------


def test_max_drawdown_tracks_peak_to_trough() -> None:
    # cumulative: 2, 1, 3, 0 -> peak sequence 2,2,3,3 -> drawdowns 0,1,0,3
    observations = _series(["2", "-1", "2", "-3"])
    assert compute_max_drawdown(observations) == Decimal("3")


def test_ulcer_index_is_zero_for_a_monotonically_rising_curve() -> None:
    observations = _series(["1", "1", "1"])
    assert compute_ulcer_index(observations) == Decimal("0")


def test_ulcer_index_is_positive_when_a_drawdown_occurs() -> None:
    observations = _series(["2", "-1"])
    ulcer = compute_ulcer_index(observations)
    assert ulcer is not None
    assert ulcer > 0


def test_recovery_factor_is_none_with_zero_drawdown() -> None:
    assert compute_recovery_factor(_series(["1", "1"])) is None


def test_recovery_factor_divides_net_r_by_max_drawdown() -> None:
    observations = _series(["2", "-1", "3"])
    # net R = 4; peak/drawdown sequence: cum 2,1,4 peak 2,2,4 dd 0,1,0 -> max_dd=1
    assert compute_recovery_factor(observations) == Decimal("4")


# --- risk of ruin ------------------------------------------------------------


def test_risk_of_ruin_decreases_with_more_risk_units_given_positive_edge() -> None:
    small = compute_risk_of_ruin(
        win_rate=Decimal("0.6"), loss_rate=Decimal("0.4"), risk_units=Decimal("5")
    )
    large = compute_risk_of_ruin(
        win_rate=Decimal("0.6"), loss_rate=Decimal("0.4"), risk_units=Decimal("20")
    )
    assert small is not None and large is not None
    assert large < small


def test_risk_of_ruin_is_none_for_non_positive_risk_units() -> None:
    assert (
        compute_risk_of_ruin(
            win_rate=Decimal("0.6"), loss_rate=Decimal("0.4"), risk_units=Decimal("0")
        )
        is None
    )


def test_risk_of_ruin_is_none_when_edge_is_at_least_one() -> None:
    assert (
        compute_risk_of_ruin(
            win_rate=Decimal("1"), loss_rate=Decimal("0"), risk_units=Decimal("5")
        )
        is None
    )


# --- composite scores --------------------------------------------------------


def test_sample_adequacy_score_ramps_linearly_to_one() -> None:
    half = compute_sample_adequacy_score(
        _series(["1"] * (MIN_SAMPLE_SIZE_FOR_EDGE_METRICS // 2))
    )
    assert half == Decimal(MIN_SAMPLE_SIZE_FOR_EDGE_METRICS // 2) / Decimal(
        MIN_SAMPLE_SIZE_FOR_EDGE_METRICS
    )
    full = compute_sample_adequacy_score(
        _series(["1"] * MIN_SAMPLE_SIZE_FOR_EDGE_METRICS)
    )
    assert full == Decimal("1")


def test_sample_adequacy_score_never_exceeds_one() -> None:
    over = compute_sample_adequacy_score(
        _series(["1"] * (MIN_SAMPLE_SIZE_FOR_EDGE_METRICS * 2))
    )
    assert over == Decimal("1")


def test_edge_score_is_bounded_and_centered_at_half_for_zero_expectancy() -> None:
    assert compute_edge_score(Decimal("0")) == Decimal("0.5")
    assert compute_edge_score(Decimal("-1")) == Decimal("0")
    assert compute_edge_score(Decimal("1")) == Decimal("1")
    assert compute_edge_score(Decimal("-5")) == Decimal("0")  # clamped
    assert compute_edge_score(None) is None


def test_consistency_score_is_bounded() -> None:
    assert compute_consistency_score(Decimal("10")) == Decimal("1")  # clamped
    assert compute_consistency_score(Decimal("0")) == Decimal("0")
    assert compute_consistency_score(None) is None


def test_confidence_score_multiplies_adequacy_and_calibration() -> None:
    score = compute_confidence_score(
        sample_adequacy_score=Decimal("0.5"), calibration_error=Decimal("0.2")
    )
    assert score == Decimal("0.5") * Decimal("0.8")


def test_confidence_score_is_none_without_calibration_error() -> None:
    assert (
        compute_confidence_score(
            sample_adequacy_score=Decimal("1"), calibration_error=None
        )
        is None
    )


# --- full assembly ------------------------------------------------------------


def test_generate_edge_metrics_assembles_every_field() -> None:
    observations = _series(["2", "-1", "2", "-1", "0"])
    metrics = generate_edge_metrics(observations)
    assert metrics.sample_count == 5
    assert metrics.resolved_count == 5
    assert metrics.expected_value == metrics.expected_r == metrics.expectancy
    assert metrics.win_rate is not None
    assert metrics.sample_adequacy_score is not None


def test_generate_edge_metrics_on_empty_input_is_all_honest_nones() -> None:
    metrics = generate_edge_metrics([])
    assert metrics.sample_count == 0
    assert metrics.expectancy is None
    assert metrics.win_rate is None
    assert metrics.sample_adequacy_score == Decimal("0")
