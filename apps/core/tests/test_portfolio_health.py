"""`portfolio.health` tests. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.edge import record_edge_observation
from aurum_core.portfolio.health import compute_portfolio_health


def _strategy_id() -> str:
    return f"portfolio-health-test-{uuid4().hex[:12]}"


def _record_trades(
    strategy_id: str, r_multiples: list[Decimal], *, month: int = 4
) -> None:
    for i, r in enumerate(r_multiples):
        record_edge_observation(
            source_reference=f"health-test-{uuid4().hex[:8]}",
            strategy_id=strategy_id,
            setup_type="test-setup",
            direction="long",
            session="london",
            entry_time=datetime(2026, month, i + 1, 9, 0, tzinfo=UTC),
            r_multiple=r,
        )


def test_health_score_excludes_performance_component_below_min_observations() -> None:
    strategy_id = _strategy_id()
    _record_trades(strategy_id, [Decimal("1.0")])

    report = compute_portfolio_health(
        (strategy_id,),
        weights_by_strategy={strategy_id: Decimal(1)},
        as_of=datetime(2026, 4, 30, tzinfo=UTC),
        correlation_lookback_days=90,
        min_observations_for_correlation=30,
        health_score_min_observations=20,
    )
    assert report.performance_component is None
    assert report.correlation_component is None
    # Concentration alone still contributes -- composite score is always
    # computable.
    assert report.composite_score == report.concentration_component


def test_health_score_concentration_component_reflects_hhi() -> None:
    strategy_id = _strategy_id()
    report = compute_portfolio_health(
        (strategy_id,),
        weights_by_strategy={strategy_id: Decimal(1)},
        as_of=datetime(2026, 4, 30, tzinfo=UTC),
        correlation_lookback_days=90,
        min_observations_for_correlation=30,
        health_score_min_observations=20,
    )
    # HHI = 1 for a single fully-concentrated strategy -> component = 0.
    assert report.concentration_component == Decimal(0)


def test_health_score_includes_correlation_component_with_two_strategies() -> None:
    strategy_a = _strategy_id()
    strategy_b = _strategy_id()
    _record_trades(strategy_a, [Decimal("1.0"), Decimal("-1.0"), Decimal("2.0")])
    _record_trades(strategy_b, [Decimal("-1.0"), Decimal("1.0"), Decimal("-2.0")])

    report = compute_portfolio_health(
        (strategy_a, strategy_b),
        weights_by_strategy={strategy_a: Decimal("0.5"), strategy_b: Decimal("0.5")},
        as_of=datetime(2026, 4, 30, tzinfo=UTC),
        correlation_lookback_days=90,
        min_observations_for_correlation=2,
        health_score_min_observations=20,
    )
    assert report.correlation_component is not None
