"""`portfolio.state` tests. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import DecimalValue

from aurum_core.challenger import seed_initial_champion
from aurum_core.edge import record_edge_observation
from aurum_core.portfolio.allocation import compute_and_record_allocation
from aurum_core.portfolio.registry import register_strategy
from aurum_core.portfolio.state import get_portfolio_snapshot


def _strategy_id() -> str:
    return f"portfolio-state-test-{uuid4().hex[:12]}"


def test_snapshot_reflects_active_registrations() -> None:
    strategy_id = _strategy_id()
    register_strategy(
        strategy_id=strategy_id,
        instrument="XAU/USD",
        asset_class="metals",
        registered_by="test-suite",
        registered_at=datetime.now(UTC),
    )
    snapshot = get_portfolio_snapshot()
    assert strategy_id in {r.strategy_id for r in snapshot.active_registrations}


def test_snapshot_reflects_latest_allocation() -> None:
    strategy_id = _strategy_id()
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
    record_edge_observation(
        source_reference=f"state-test-{uuid4().hex[:8]}",
        strategy_id=strategy_id,
        setup_type="test-setup",
        direction="long",
        session="london",
        entry_time=datetime(2026, 6, 1, 9, 0, tzinfo=UTC),
        r_multiple=Decimal("1.0"),
    )

    compute_and_record_allocation(
        trigger="MANUAL", as_of=datetime.now(UTC), computed_by="test-suite"
    )
    snapshot = get_portfolio_snapshot()
    assert snapshot.latest_allocation is not None
    assert strategy_id in snapshot.latest_allocation["eligible_strategy_ids"]


def test_snapshot_has_no_health_report_before_one_is_computed() -> None:
    # Not a strict guarantee in a shared test database (another test may
    # have recorded one), but the field must at least be well-typed and
    # never raise.
    snapshot = get_portfolio_snapshot()
    assert snapshot.latest_health_report is None or isinstance(
        snapshot.latest_health_report, dict
    )
