"""T-SCHEMA: proves the *existing* `aurum_portfolio` role is genuinely
insert-only against the six new capital-allocation tables too (docs/02
P-06/P-10). No new role/schema this milestone. Mirrors
`test_research_explainability_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def _engine() -> Engine:
    return create_engine(get_settings().portfolio_database_url)


# --- allocation_sets -------------------------------------------------


def test_role_can_insert_and_select_allocation_sets() -> None:
    engine = _engine()
    set_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_sets (allocation_set_id, "
                "version, parameters_version, cash_reserve_weight, "
                "total_opportunities_considered, total_opportunities_allocated, "
                "created_at) VALUES (:id, 1, 'v1', 0.1, 1, 1, :now)"
            ),
            {"id": set_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT parameters_version FROM portfolio.allocation_sets WHERE "
                "allocation_set_id = :id"
            ),
            {"id": set_id},
        ).one()
        assert row.parameters_version == "v1"
    engine.dispose()


def test_role_cannot_update_allocation_sets() -> None:
    engine = _engine()
    set_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_sets (allocation_set_id, "
                "version, parameters_version, cash_reserve_weight, "
                "total_opportunities_considered, total_opportunities_allocated, "
                "created_at) VALUES (:id, 1, 'v1', 0.1, 1, 1, :now)"
            ),
            {"id": set_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.allocation_sets SET version = 2 WHERE "
                    "allocation_set_id = :id"
                ),
                {"id": set_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_allocation_sets() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.allocation_sets"))
        connection.commit()
    engine.dispose()


# --- allocation_events -------------------------------------------------


def test_role_can_insert_and_select_allocation_events() -> None:
    engine = _engine()
    set_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_events (allocation_set_id, "
                "kind, payload, recorded_at) VALUES (:id, 'AllocationCalculated', "
                "'{}', :now)"
            ),
            {"id": set_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM portfolio.allocation_events WHERE "
                "allocation_set_id = :id"
            ),
            {"id": set_id},
        ).one()
        assert row.kind == "AllocationCalculated"
    engine.dispose()


def test_role_cannot_update_allocation_events() -> None:
    engine = _engine()
    set_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_events (allocation_set_id, "
                "kind, payload, recorded_at) VALUES (:id, 'AllocationCalculated', "
                "'{}', :now)"
            ),
            {"id": set_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.allocation_events SET kind = 'x' WHERE "
                    "allocation_set_id = :id"
                ),
                {"id": set_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_allocation_events() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.allocation_events"))
        connection.commit()
    engine.dispose()


# --- allocations -------------------------------------------------


def test_role_can_insert_and_select_allocations() -> None:
    engine = _engine()
    allocation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocations (allocation_id, "
                "allocation_set_id, opportunity_id, edge_id, rank, "
                "allocation_score, recommended_weight, normalized_weight, "
                "components, created_at) VALUES (:id, 'set-1', 'opp-1', "
                "'edge-1', 1, 0.5, 0.5, 0.5, '{}', :now)"
            ),
            {"id": allocation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT rank FROM portfolio.allocations WHERE allocation_id = :id"),
            {"id": allocation_id},
        ).one()
        assert row.rank == 1
    engine.dispose()


def test_role_cannot_update_allocations() -> None:
    engine = _engine()
    allocation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocations (allocation_id, "
                "allocation_set_id, opportunity_id, edge_id, rank, "
                "allocation_score, recommended_weight, normalized_weight, "
                "components, created_at) VALUES (:id, 'set-1', 'opp-1', "
                "'edge-1', 1, 0.5, 0.5, 0.5, '{}', :now)"
            ),
            {"id": allocation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.allocations SET rank = 2 WHERE "
                    "allocation_id = :id"
                ),
                {"id": allocation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_allocations() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.allocations"))
        connection.commit()
    engine.dispose()


# --- allocation_constraints -------------------------------------------------


def test_role_can_insert_and_select_allocation_constraints() -> None:
    engine = _engine()
    constraint_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_constraints "
                "(allocation_constraint_id, allocation_set_id, constraint_type, "
                "target_reference, limit_value, observed_value, breached, "
                "action_taken, created_at) VALUES (:id, 'set-1', 'cash_reserve', "
                "'portfolio', 0.1, 0.1, false, 'none', :now)"
            ),
            {"id": constraint_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT constraint_type FROM portfolio.allocation_constraints "
                "WHERE allocation_constraint_id = :id"
            ),
            {"id": constraint_id},
        ).one()
        assert row.constraint_type == "cash_reserve"
    engine.dispose()


def test_role_cannot_update_allocation_constraints() -> None:
    engine = _engine()
    constraint_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_constraints "
                "(allocation_constraint_id, allocation_set_id, constraint_type, "
                "target_reference, limit_value, observed_value, breached, "
                "action_taken, created_at) VALUES (:id, 'set-1', 'cash_reserve', "
                "'portfolio', 0.1, 0.1, false, 'none', :now)"
            ),
            {"id": constraint_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.allocation_constraints SET breached = true "
                    "WHERE allocation_constraint_id = :id"
                ),
                {"id": constraint_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_allocation_constraints() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.allocation_constraints"))
        connection.commit()
    engine.dispose()


# --- allocation_history -------------------------------------------------


def test_role_can_insert_and_select_allocation_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_history "
                "(allocation_history_id, opportunity_id, previous_allocation_id, "
                "new_allocation_id, previous_weight, new_weight, previous_rank, "
                "new_rank, new_allocation_set_version, recorded_at) VALUES "
                "(:id, 'opp-1', 'alloc-1', 'alloc-2', 0.1, 0.2, 2, 1, 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_rank FROM portfolio.allocation_history WHERE "
                "allocation_history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_rank == 1
    engine.dispose()


def test_role_cannot_update_allocation_history() -> None:
    engine = _engine()
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_history "
                "(allocation_history_id, opportunity_id, previous_allocation_id, "
                "new_allocation_id, previous_weight, new_weight, previous_rank, "
                "new_rank, new_allocation_set_version, recorded_at) VALUES "
                "(:id, 'opp-1', 'alloc-1', 'alloc-2', 0.1, 0.2, 2, 1, 2, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.allocation_history SET new_rank = 5 WHERE "
                    "allocation_history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_allocation_history() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.allocation_history"))
        connection.commit()
    engine.dispose()


# --- allocation_snapshots -------------------------------------------------


def test_role_can_insert_and_select_allocation_snapshots() -> None:
    engine = _engine()
    snapshot_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_snapshots "
                "(allocation_snapshot_id, allocation_set_id, "
                "total_allocated_weight, cash_reserve_weight, "
                "concentration_index, exposure_by_asset, exposure_by_sector, "
                "exposure_by_strategy, opportunity_count, created_at) VALUES "
                "(:id, :set_id, 0.9, 0.1, 0.4, '{}', '{}', '{}', 1, :now)"
            ),
            {
                "id": snapshot_id,
                "set_id": f"set-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT opportunity_count FROM portfolio.allocation_snapshots "
                "WHERE allocation_snapshot_id = :id"
            ),
            {"id": snapshot_id},
        ).one()
        assert row.opportunity_count == 1
    engine.dispose()


def test_role_cannot_update_allocation_snapshots() -> None:
    engine = _engine()
    snapshot_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_snapshots "
                "(allocation_snapshot_id, allocation_set_id, "
                "total_allocated_weight, cash_reserve_weight, "
                "concentration_index, exposure_by_asset, exposure_by_sector, "
                "exposure_by_strategy, opportunity_count, created_at) VALUES "
                "(:id, :set_id, 0.9, 0.1, 0.4, '{}', '{}', '{}', 1, :now)"
            ),
            {
                "id": snapshot_id,
                "set_id": f"set-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.allocation_snapshots SET opportunity_count "
                    "= 2 WHERE allocation_snapshot_id = :id"
                ),
                {"id": snapshot_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_allocation_snapshots() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.allocation_snapshots"))
        connection.commit()
    engine.dispose()
