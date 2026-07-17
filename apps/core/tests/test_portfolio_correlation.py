"""`portfolio.correlation` tests. Requires a real Postgres with
migrations applied (reads `edge`'s own schema).
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.edge import record_edge_observation
from aurum_core.portfolio.correlation import compute_strategy_correlation


def _strategy_id() -> str:
    return f"portfolio-corr-test-{uuid4().hex[:12]}"


def _record(strategy_id: str, r_multiple: Decimal, *, day: int) -> None:
    record_edge_observation(
        source_reference=f"corr-test-{uuid4().hex[:8]}",
        strategy_id=strategy_id,
        setup_type="test-setup",
        direction="long",
        session="london",
        entry_time=datetime(2026, 2, day, 9, 0, tzinfo=UTC),
        r_multiple=r_multiple,
    )


def test_correlation_is_none_below_min_observations() -> None:
    strategy_a = _strategy_id()
    strategy_b = _strategy_id()
    for day in range(1, 4):
        _record(strategy_a, Decimal("1.0"), day=day)
        _record(strategy_b, Decimal("1.0"), day=day)

    result = compute_strategy_correlation(
        (strategy_a, strategy_b),
        as_of=datetime(2026, 2, 28, tzinfo=UTC),
        lookback_days=90,
        min_observations=30,
    )
    assert result[(strategy_a, strategy_b)] is None


def test_perfectly_correlated_series_returns_one() -> None:
    strategy_a = _strategy_id()
    strategy_b = _strategy_id()
    values = [Decimal("1.0"), Decimal("-1.0"), Decimal("2.0"), Decimal("-0.5")]
    for day, value in enumerate(values, start=1):
        _record(strategy_a, value, day=day)
        _record(strategy_b, value, day=day)

    result = compute_strategy_correlation(
        (strategy_a, strategy_b),
        as_of=datetime(2026, 2, 28, tzinfo=UTC),
        lookback_days=90,
        min_observations=2,
    )
    correlation = result[(strategy_a, strategy_b)]
    assert correlation is not None
    assert correlation == Decimal(1)


def test_inversely_correlated_series_returns_negative_one() -> None:
    strategy_a = _strategy_id()
    strategy_b = _strategy_id()
    values = [Decimal("1.0"), Decimal("-1.0"), Decimal("2.0"), Decimal("-0.5")]
    for day, value in enumerate(values, start=1):
        _record(strategy_a, value, day=day)
        _record(strategy_b, -value, day=day)

    result = compute_strategy_correlation(
        (strategy_a, strategy_b),
        as_of=datetime(2026, 2, 28, tzinfo=UTC),
        lookback_days=90,
        min_observations=2,
    )
    correlation = result[(strategy_a, strategy_b)]
    assert correlation is not None
    assert correlation == Decimal(-1)


def test_lookback_window_excludes_old_observations() -> None:
    strategy_a = _strategy_id()
    strategy_b = _strategy_id()
    # Far outside any reasonable lookback window.
    _record(strategy_a, Decimal("1.0"), day=1)
    _record(strategy_b, Decimal("1.0"), day=1)

    result = compute_strategy_correlation(
        (strategy_a, strategy_b),
        as_of=datetime(2026, 6, 1, tzinfo=UTC),
        lookback_days=1,
        min_observations=1,
    )
    assert result[(strategy_a, strategy_b)] is None
