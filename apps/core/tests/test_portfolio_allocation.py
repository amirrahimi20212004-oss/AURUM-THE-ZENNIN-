"""`portfolio.allocation` tests -- the full orchestration: registry
(eligible strategies) + performance + budgeting + correlation +
concentration into one recorded `AllocationResult`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.challenger import seed_initial_champion
from aurum_core.edge import record_edge_observation
from aurum_core.portfolio.allocation import (
    NoEligibleStrategiesError,
    compute_and_record_allocation,
)
from aurum_core.portfolio.parameters import research_portfolio_parameters
from aurum_core.portfolio.registry import register_strategy
from aurum_core.portfolio.triggers import fire_trigger


def _strategy_id() -> str:
    return f"portfolio-alloc-test-{uuid4().hex[:12]}"


def _register_and_champion(strategy_id: str) -> None:
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"lookback": DecimalValue.from_str("14")},
        created_by="test-suite",
    )


def _record_trades(strategy_id: str, r_multiples: list[Decimal]) -> None:
    for i, r in enumerate(r_multiples):
        record_edge_observation(
            source_reference=f"alloc-test-{uuid4().hex[:8]}",
            strategy_id=strategy_id,
            setup_type="test-setup",
            direction="long",
            session="london",
            entry_time=datetime(2026, 3, i + 1, 9, 0, tzinfo=UTC),
            r_multiple=r,
        )


def test_no_registrations_raises() -> None:
    """Scoped to a `strategy_ids` tuple guaranteed to match nothing --
    the shared test database is persistent (docs/42 note: other tests
    leave active registrations behind), so this must not rely on the
    database being empty."""
    with pytest.raises(NoEligibleStrategiesError):
        compute_and_record_allocation(
            trigger="MANUAL",
            as_of=datetime.now(UTC),
            computed_by="test-suite",
            strategy_ids=(_strategy_id(),),
        )


def test_registration_without_champion_is_ineligible() -> None:
    strategy_id = _strategy_id()
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    with pytest.raises(NoEligibleStrategiesError):
        compute_and_record_allocation(
            trigger="MANUAL",
            as_of=datetime.now(UTC),
            computed_by="test-suite",
            strategy_ids=(strategy_id,),
        )


def test_single_eligible_strategy_gets_full_weight() -> None:
    strategy_id = _strategy_id()
    _register_and_champion(strategy_id)
    _record_trades(strategy_id, [Decimal("1.0"), Decimal("-1.0"), Decimal("2.0")])

    fire_trigger(trigger="MANUAL", fired_by="test-suite", fired_at=datetime.now(UTC))
    result = compute_and_record_allocation(
        trigger="MANUAL",
        as_of=datetime.now(UTC),
        computed_by="test-suite",
        strategy_ids=(strategy_id,),
    )

    assert result.eligible_strategy_ids == (strategy_id,)
    assert result.weights[strategy_id] == Decimal(1)


def test_single_strategy_budget_equals_pf01_default() -> None:
    """`docs/42` §6's identity: with exactly one eligible strategy, the
    assigned capital budget equals PF-01's own default value exactly --
    the same value RSK-01 defaults to."""
    strategy_id = _strategy_id()
    _register_and_champion(strategy_id)
    _record_trades(strategy_id, [Decimal("1.0"), Decimal("-1.0")])

    result = compute_and_record_allocation(
        trigger="MANUAL",
        as_of=datetime.now(UTC),
        computed_by="test-suite",
        strategy_ids=(strategy_id,),
    )
    params = research_portfolio_parameters()
    assert (
        result.budgets[strategy_id].to_decimal()
        == params.total_allocatable_risk_fraction.to_decimal()
    )


def test_multi_strategy_weights_sum_to_one() -> None:
    strategy_a = _strategy_id()
    strategy_b = _strategy_id()
    _register_and_champion(strategy_a)
    _register_and_champion(strategy_b)
    _record_trades(strategy_a, [Decimal("1.0"), Decimal("-1.0"), Decimal("2.0")])
    _record_trades(strategy_b, [Decimal("0.5"), Decimal("-0.5"), Decimal("1.0")])

    result = compute_and_record_allocation(
        trigger="MANUAL",
        as_of=datetime.now(UTC),
        computed_by="test-suite",
        strategy_ids=(strategy_a, strategy_b),
    )
    assert set(result.eligible_strategy_ids) == {strategy_a, strategy_b}
    assert sum(result.weights.values()) == Decimal(1)
    budget_total = sum((b.to_decimal() for b in result.budgets.values()), Decimal(0))
    expected_total = (
        research_portfolio_parameters().total_allocatable_risk_fraction.to_decimal()
    )
    assert abs(budget_total - expected_total) <= Decimal("0.00000001")


def test_ineligible_strategy_excluded_but_disclosed() -> None:
    eligible = _strategy_id()
    ineligible = _strategy_id()
    _register_and_champion(eligible)
    register_strategy(
        strategy_id=ineligible,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    _record_trades(eligible, [Decimal("1.0"), Decimal("-1.0")])

    result = compute_and_record_allocation(
        trigger="MANUAL",
        as_of=datetime.now(UTC),
        computed_by="test-suite",
        strategy_ids=(eligible, ineligible),
    )
    assert result.eligible_strategy_ids == (eligible,)
    assert result.ineligible_strategy_ids == (ineligible,)


def test_concentration_is_reported_and_breached_for_single_strategy() -> None:
    strategy_id = _strategy_id()
    _register_and_champion(strategy_id)
    _record_trades(strategy_id, [Decimal("1.0")])

    result = compute_and_record_allocation(
        trigger="MANUAL",
        as_of=datetime.now(UTC),
        computed_by="test-suite",
        strategy_ids=(strategy_id,),
    )
    assert result.concentration.herfindahl_index == Decimal(1)
    assert result.concentration.breached is True
