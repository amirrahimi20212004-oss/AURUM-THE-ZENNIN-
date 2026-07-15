"""`probability.statistics` tests. Pure functions — no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.edge import EdgeObservation
from aurum_core.probability.statistics import (
    compute_frequentist_loss_rate,
    compute_frequentist_win_rate,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _obs(*, index: int, outcome: str) -> EdgeObservation:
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
    )


def _series(outcomes: list[str]) -> list[EdgeObservation]:
    return [_obs(index=i, outcome=o) for i, o in enumerate(outcomes)]


def test_frequentist_win_rate_is_wins_over_resolved() -> None:
    observations = _series(["win", "win", "win", "loss"])
    assert compute_frequentist_win_rate(observations) == Decimal("0.75")


def test_frequentist_win_rate_is_none_with_no_resolved_observations() -> None:
    observations = _series(["breakeven", "unresolved"])
    assert compute_frequentist_win_rate(observations) is None


def test_frequentist_loss_rate_is_the_exact_complement_of_win_rate() -> None:
    observations = _series(["win", "win", "win", "loss"])
    win_rate = compute_frequentist_win_rate(observations)
    loss_rate = compute_frequentist_loss_rate(observations)
    assert win_rate is not None
    assert loss_rate is not None
    assert win_rate + loss_rate == Decimal("1")


def test_frequentist_loss_rate_is_none_with_no_resolved_observations() -> None:
    assert compute_frequentist_loss_rate([]) is None


def test_frequentist_win_rate_excludes_breakeven_and_unresolved() -> None:
    with_extras = _series(["win", "loss", "breakeven", "unresolved"])
    without_extras = _series(["win", "loss"])
    assert compute_frequentist_win_rate(with_extras) == compute_frequentist_win_rate(
        without_extras
    )
