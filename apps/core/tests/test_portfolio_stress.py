"""`portfolio.stress` tests. Requires a real Postgres with migrations
applied (reads `edge`'s own schema).
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.edge import record_edge_observation
from aurum_core.portfolio.stress import run_portfolio_stress_test


def _strategy_id() -> str:
    return f"portfolio-stress-test-{uuid4().hex[:12]}"


def _record_trades(strategy_id: str, r_multiples: list[Decimal]) -> None:
    for i, r in enumerate(r_multiples):
        record_edge_observation(
            source_reference=f"stress-test-{uuid4().hex[:8]}",
            strategy_id=strategy_id,
            setup_type="test-setup",
            direction="long",
            session="london",
            entry_time=datetime(2026, 5, i + 1, 9, 0, tzinfo=UTC),
            r_multiple=r,
        )


def test_stress_test_raises_on_zero_evidence() -> None:
    with pytest.raises(ValueError, match="zero evidence"):
        run_portfolio_stress_test(
            (_strategy_id(),),
            rng=SeededRng(seed=1),
            resample_count=10,
            as_of=datetime.now(UTC),
        )


def test_stress_test_reports_original_and_worst_case_drawdown() -> None:
    strategy_id = _strategy_id()
    _record_trades(
        strategy_id,
        [
            Decimal("1.0"),
            Decimal("-1.0"),
            Decimal("-1.0"),
            Decimal("2.0"),
            Decimal("-0.5"),
        ],
    )
    report = run_portfolio_stress_test(
        (strategy_id,),
        rng=SeededRng(seed=42),
        resample_count=200,
        as_of=datetime.now(UTC),
    )
    assert report.trade_count == 5
    assert report.worst_case_drawdown_r >= report.original_max_drawdown_r
    assert report.seed == 42
    assert report.resample_count == 200


def test_stress_test_is_reproducible_given_same_seed() -> None:
    strategy_id = _strategy_id()
    _record_trades(strategy_id, [Decimal("1.0"), Decimal("-1.0"), Decimal("2.0")])

    report_one = run_portfolio_stress_test(
        (strategy_id,),
        rng=SeededRng(seed=7),
        resample_count=50,
        as_of=datetime.now(UTC),
    )
    report_two = run_portfolio_stress_test(
        (strategy_id,),
        rng=SeededRng(seed=7),
        resample_count=50,
        as_of=datetime.now(UTC),
    )
    assert report_one.worst_case_drawdown_r == report_two.worst_case_drawdown_r
    assert (
        report_one.expectancy_confidence_interval.lower
        == report_two.expectancy_confidence_interval.lower
    )


def test_stress_test_pools_across_multiple_strategies() -> None:
    strategy_a = _strategy_id()
    strategy_b = _strategy_id()
    _record_trades(strategy_a, [Decimal("1.0"), Decimal("-1.0")])
    _record_trades(strategy_b, [Decimal("0.5"), Decimal("-0.5")])

    report = run_portfolio_stress_test(
        (strategy_a, strategy_b),
        rng=SeededRng(seed=1),
        resample_count=50,
        as_of=datetime.now(UTC),
    )
    assert report.trade_count == 4
