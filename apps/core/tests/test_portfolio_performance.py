"""`portfolio.performance` tests. Requires a real Postgres with
migrations applied (reads `edge`'s own schema).
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.edge import record_edge_observation
from aurum_core.portfolio.performance import (
    aggregate_strategy_performance,
    compute_r_multiple_volatility,
)


def _strategy_id() -> str:
    return f"portfolio-perf-test-{uuid4().hex[:12]}"


def _record(strategy_id: str, r_multiple: Decimal, *, index: int) -> None:
    record_edge_observation(
        source_reference=f"perf-test-{uuid4().hex[:8]}",
        strategy_id=strategy_id,
        setup_type="test-setup",
        direction="long",
        session="london",
        entry_time=datetime(2026, 1, index + 1, 9, 0, tzinfo=UTC),
        r_multiple=r_multiple,
    )


def test_compute_r_multiple_volatility_returns_none_for_single_observation() -> None:
    strategy_id = _strategy_id()
    _record(strategy_id, Decimal("1.0"), index=0)
    from aurum_core.edge import list_edge_observations

    observations = list(list_edge_observations(strategy_id=strategy_id))
    assert compute_r_multiple_volatility(observations) is None


def test_compute_r_multiple_volatility_nonzero_for_varying_r_multiples() -> None:
    strategy_id = _strategy_id()
    for i, r in enumerate([Decimal("1.0"), Decimal("-1.0"), Decimal("2.0")]):
        _record(strategy_id, r, index=i)
    from aurum_core.edge import list_edge_observations

    observations = list(list_edge_observations(strategy_id=strategy_id))
    volatility = compute_r_multiple_volatility(observations)
    assert volatility is not None
    assert volatility > 0


def test_aggregate_strategy_performance_reuses_edge_metrics() -> None:
    strategy_id = _strategy_id()
    for i, r in enumerate([Decimal("1.0"), Decimal("-1.0"), Decimal("1.5")]):
        _record(strategy_id, r, index=i)

    performance = aggregate_strategy_performance(strategy_id)
    assert performance.strategy_id == strategy_id
    assert performance.observation_count == 3
    assert performance.metrics.sample_count == 3
    assert performance.r_multiple_volatility is not None
    assert performance.cost_adjusted_edge_retained_pct is None
    assert performance.research_promotion_status is None


def test_aggregate_strategy_performance_handles_unknown_research_unit_gracefully() -> (
    None
):
    strategy_id = _strategy_id()
    _record(strategy_id, Decimal("1.0"), index=0)
    performance = aggregate_strategy_performance(
        strategy_id, source_research_unit_id="does-not-exist"
    )
    assert performance.research_promotion_status is None


def test_aggregate_strategy_performance_with_no_observations() -> None:
    strategy_id = _strategy_id()
    performance = aggregate_strategy_performance(strategy_id)
    assert performance.observation_count == 0
    assert performance.r_multiple_volatility is None
