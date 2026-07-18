"""Migration `0039` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_research_orchestrator_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_portfolios_rejects_duplicate_portfolio_id() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    portfolio_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio_intelligence.portfolios "
        "(portfolio_id, name, base_currency, notes, created_at) "
        "VALUES (:id, 'n', 'USD', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": portfolio_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": portfolio_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_portfolio_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    portfolio_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio_intelligence.portfolio_events "
        "(portfolio_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": portfolio_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": portfolio_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_portfolio_positions_rejects_duplicate_position_id() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    position_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio_intelligence.portfolio_positions "
        "(position_id, portfolio_id, asset_symbol, position_direction, "
        "allocation_percentage, created_at) "
        "VALUES (:id, 'pf-1', 'XAUUSD', 'long', 5.0, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": position_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": position_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_portfolio_recommendations_rejects_duplicate_recommendation_id() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    recommendation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio_intelligence.portfolio_recommendations "
        "(recommendation_id, portfolio_id, alpha_candidate_id, strategy_id, "
        "confidence, recommendation_type, priority, notes, created_at) "
        "VALUES (:id, 'pf-1', 'alpha-1', NULL, 0.8, 'increase', 1, NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": recommendation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": recommendation_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()
