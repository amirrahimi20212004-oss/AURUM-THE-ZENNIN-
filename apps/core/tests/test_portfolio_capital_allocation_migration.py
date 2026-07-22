"""Migration `0050` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_research_explainability_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_allocation_sets_rejects_duplicate_allocation_set_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    set_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.allocation_sets (allocation_set_id, version, "
        "parameters_version, cash_reserve_weight, total_opportunities_considered, "
        "total_opportunities_allocated, created_at) VALUES (:id, 1, 'v1', 0.1, "
        "1, 1, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": set_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": set_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_allocation_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    set_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.allocation_events (allocation_set_id, kind, "
        "payload, recorded_at) VALUES (:id, 'AllocationCalculated', '{}', :now) "
        "RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(insert, {"id": set_id, "now": now}).scalar_one()
        second_id = connection.execute(insert, {"id": set_id, "now": now}).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_allocations_rejects_duplicate_allocation_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    allocation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.allocations (allocation_id, allocation_set_id, "
        "opportunity_id, edge_id, rank, allocation_score, recommended_weight, "
        "normalized_weight, components, created_at) VALUES (:id, 'set-1', "
        "'opp-1', 'edge-1', 1, 0.5, 0.5, 0.5, '{}', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": allocation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": allocation_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_allocation_constraints_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    constraint_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.allocation_constraints (allocation_constraint_id, "
        "allocation_set_id, constraint_type, target_reference, limit_value, "
        "observed_value, breached, action_taken, created_at) VALUES (:id, "
        "'set-1', 'cash_reserve', 'portfolio', 0.1, 0.1, false, 'none', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": constraint_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": constraint_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_allocation_history_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.allocation_history (allocation_history_id, "
        "opportunity_id, previous_allocation_id, new_allocation_id, "
        "previous_weight, new_weight, previous_rank, new_rank, "
        "new_allocation_set_version, recorded_at) VALUES (:id, 'opp-1', "
        "'alloc-1', 'alloc-2', 0.1, 0.2, 2, 1, 2, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_allocation_snapshots_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    snapshot_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.allocation_snapshots (allocation_snapshot_id, "
        "allocation_set_id, total_allocated_weight, cash_reserve_weight, "
        "concentration_index, exposure_by_asset, exposure_by_sector, "
        "exposure_by_strategy, opportunity_count, created_at) VALUES (:id, "
        ":set_id, 0.9, 0.1, 0.4, '{}', '{}', '{}', 1, :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": snapshot_id,
                "set_id": f"set-{uuid4().hex[:8]}",
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": snapshot_id,
                    "set_id": f"set-{uuid4().hex[:8]}",
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_allocation_snapshots_rejects_duplicate_allocation_set_id() -> None:
    """`allocation_snapshots.allocation_set_id` is `unique=True` -- one
    snapshot per allocation set (docs/66 §4.5)."""
    engine = create_engine(get_settings().portfolio_database_url)
    shared_set_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.allocation_snapshots (allocation_snapshot_id, "
        "allocation_set_id, total_allocated_weight, cash_reserve_weight, "
        "concentration_index, exposure_by_asset, exposure_by_sector, "
        "exposure_by_strategy, opportunity_count, created_at) VALUES (:id, "
        ":set_id, 0.9, 0.1, 0.4, '{}', '{}', '{}', 1, :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": f"snap-{uuid4().hex[:8]}",
                "set_id": shared_set_id,
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": f"snap-{uuid4().hex[:8]}",
                    "set_id": shared_set_id,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_allocation_sections_content_round_trips_as_jsonb() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    allocation_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocations (allocation_id, "
                "allocation_set_id, opportunity_id, edge_id, rank, "
                "allocation_score, recommended_weight, normalized_weight, "
                "components, created_at) VALUES (:id, 'set-1', 'opp-1', "
                "'edge-1', 1, 0.5, 0.5, 0.5, "
                '\'{"opportunity_rank_score": "0.7"}\', :now)'
            ),
            {"id": allocation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT components FROM portfolio.allocations WHERE "
                "allocation_id = :id"
            ),
            {"id": allocation_id},
        ).one()
        assert row.components == {"opportunity_rank_score": "0.7"}
    engine.dispose()


def test_allocation_constraints_accepts_arbitrary_constraint_type_string() -> None:
    """`constraint_type` has no database-level `CHECK` constraint --
    closed-set documentation happens in Python (`constraints.py`), not
    the schema, mirroring every prior milestone's identical
    convention."""
    engine = create_engine(get_settings().portfolio_database_url)
    constraint_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.allocation_constraints "
                "(allocation_constraint_id, allocation_set_id, constraint_type, "
                "target_reference, limit_value, observed_value, breached, "
                "action_taken, created_at) VALUES (:id, 'set-1', "
                "'a_future_constraint_type', 'portfolio', 0.5, 0.3, false, "
                "'none', :now)"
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
        assert row.constraint_type == "a_future_constraint_type"
    engine.dispose()
