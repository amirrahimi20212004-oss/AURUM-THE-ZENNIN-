"""`probability.engine` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge import EdgeObservation
from aurum_core.probability.engine import estimate_probability
from aurum_core.probability.validation import MIN_SAMPLE_SIZE_FOR_PROBABILITY

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(
    *, index: int, outcome: str, expected_probability: Decimal | None = None
) -> EdgeObservation:
    r_multiple = {
        "win": Decimal("1"),
        "loss": Decimal("-1"),
        "breakeven": Decimal("0"),
    }.get(outcome)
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


def _alternating(
    n: int, *, expected_probability: Decimal | None = None
) -> list[EdgeObservation]:
    return [
        _obs(
            index=i,
            outcome="win" if i % 2 == 0 else "loss",
            expected_probability=expected_probability,
        )
        for i in range(n)
    ]


# --- never-fabricate rule (below threshold) -------------------------------------


def test_below_minimum_sample_win_probability_is_none() -> None:
    observations = _alternating(MIN_SAMPLE_SIZE_FOR_PROBABILITY - 1)
    estimate = estimate_probability(observations)
    assert estimate.win_probability is None
    assert estimate.loss_probability is None
    assert estimate.confidence_interval is None
    assert estimate.evidence_grade == "INSUFFICIENT_SAMPLE"


def test_below_minimum_sample_still_reports_sample_size() -> None:
    observations = _alternating(5)
    estimate = estimate_probability(observations)
    assert estimate.sample_count == 5
    assert estimate.resolved_count == 5


def test_below_minimum_sample_posterior_is_still_computed() -> None:
    """The posterior itself is auditable raw math (clearly reflecting a
    small `alpha`/`beta`), even though the reader-facing win_probability
    is withheld."""
    observations = _alternating(4)
    estimate = estimate_probability(observations)
    assert estimate.posterior is not None
    assert estimate.posterior.alpha + estimate.posterior.beta == Decimal(6)  # 1+1+4


# --- at/above minimum sample -----------------------------------------------------


def test_at_minimum_sample_win_probability_is_populated() -> None:
    observations = _alternating(MIN_SAMPLE_SIZE_FOR_PROBABILITY)
    estimate = estimate_probability(observations)
    assert estimate.win_probability is not None
    assert estimate.confidence_interval is not None
    assert estimate.evidence_grade == "SUPPORTED"


def test_win_and_loss_probability_are_exact_complements() -> None:
    observations = _alternating(50)
    estimate = estimate_probability(observations)
    assert estimate.win_probability is not None
    assert estimate.loss_probability is not None
    assert estimate.win_probability + estimate.loss_probability == Decimal(1)


def test_expected_r_multiple_matches_edge_metrics_expectancy() -> None:
    observations = _alternating(50)
    estimate = estimate_probability(observations)
    assert estimate.expected_r_multiple == estimate.edge_metrics.expectancy


def test_expected_drawdown_matches_edge_metrics_max_drawdown() -> None:
    observations = _alternating(50)
    estimate = estimate_probability(observations)
    assert estimate.expected_drawdown == estimate.edge_metrics.max_drawdown


def test_expected_profit_factor_matches_edge_metrics() -> None:
    observations = _alternating(50)
    estimate = estimate_probability(observations)
    assert estimate.expected_profit_factor == estimate.edge_metrics.profit_factor


def test_expected_payoff_ratio_matches_edge_metrics() -> None:
    observations = _alternating(50)
    estimate = estimate_probability(observations)
    assert estimate.expected_payoff_ratio == estimate.edge_metrics.payoff_ratio


def test_calibration_error_matches_edge_calibration() -> None:
    observations = _alternating(50, expected_probability=Decimal("0.5"))
    estimate = estimate_probability(observations)
    assert estimate.calibration_error == estimate.calibration.calibration_error


# --- calibration status -----------------------------------------------------------


def test_calibration_status_unsupported_without_stated_probabilities() -> None:
    """50 resolved (win/loss) observations already clears
    `MIN_SAMPLE_SIZE_FOR_CALIBRATION` (30) — but with no
    `expected_probability` stated anywhere, `calibration_error` is
    structurally `None` (nothing to compare), so the status is
    `UNSUPPORTED`, not `INSUFFICIENT_SAMPLE` (that distinction is
    `edge.evidence`'s own, reused here unchanged)."""
    observations = _alternating(50)  # no expected_probability supplied anywhere
    estimate = estimate_probability(observations)
    assert estimate.calibration.calibration_error is None
    assert estimate.calibration_status == "UNSUPPORTED"


def test_calibration_status_insufficient_sample_below_calibration_minimum() -> None:
    observations = _alternating(10, expected_probability=Decimal("0.5"))
    estimate = estimate_probability(observations)
    assert estimate.calibration_status == "INSUFFICIENT_SAMPLE"


def test_calibration_status_supported_with_enough_stated_probabilities() -> None:
    observations = _alternating(50, expected_probability=Decimal("0.5"))
    estimate = estimate_probability(observations)
    assert estimate.calibration_status == "SUPPORTED"


# --- data freshness ----------------------------------------------------------------


def test_data_freshness_on_empty_observations() -> None:
    estimate = estimate_probability([])
    assert estimate.data_freshness.earliest_recorded_at is None
    assert estimate.data_freshness.latest_recorded_at is None
    assert estimate.data_freshness.span_days is None


def test_data_freshness_reflects_actual_recorded_at_span() -> None:
    observations = _alternating(50)
    estimate = estimate_probability(observations)
    assert estimate.data_freshness.earliest_recorded_at == observations[0].recorded_at
    assert estimate.data_freshness.latest_recorded_at == observations[-1].recorded_at
    assert estimate.data_freshness.span_days is not None
    assert estimate.data_freshness.span_days > Decimal(0)


# --- custom min_sample_size --------------------------------------------------------


def test_custom_min_sample_size_lowers_the_threshold() -> None:
    observations = _alternating(10)
    estimate = estimate_probability(observations, min_sample_size=10)
    assert estimate.win_probability is not None
    assert estimate.evidence_grade == "SUPPORTED"


def test_custom_min_sample_size_raises_the_threshold() -> None:
    observations = _alternating(40)
    estimate = estimate_probability(observations, min_sample_size=50)
    assert estimate.win_probability is None
    assert estimate.evidence_grade == "INSUFFICIENT_SAMPLE"


# --- determinism / replay ------------------------------------------------------------


def test_estimate_probability_is_deterministic_across_repeated_calls() -> None:
    observations = _alternating(50, expected_probability=Decimal("0.55"))
    first = estimate_probability(observations)
    second = estimate_probability(observations)
    assert first == second
