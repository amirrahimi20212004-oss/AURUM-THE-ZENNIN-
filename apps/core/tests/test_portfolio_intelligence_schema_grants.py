"""T-SCHEMA: proves the `aurum_portfolio_intelligence` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_research_orchestrator_schema_grants.py`. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_portfolios() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    portfolio_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio_intelligence.portfolios "
                "(portfolio_id, name, base_currency, notes, created_at) "
                "VALUES (:id, 'n', 'USD', NULL, :now)"
            ),
            {"id": portfolio_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT base_currency FROM portfolio_intelligence.portfolios "
                "WHERE portfolio_id = :id"
            ),
            {"id": portfolio_id},
        ).one()
        assert row.base_currency == "USD"
    engine.dispose()


def test_role_cannot_update_portfolios() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    portfolio_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio_intelligence.portfolios "
                "(portfolio_id, name, base_currency, notes, created_at) "
                "VALUES (:id, 'n', 'USD', NULL, :now)"
            ),
            {"id": portfolio_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio_intelligence.portfolios SET name = 'other' "
                    "WHERE portfolio_id = :id"
                ),
                {"id": portfolio_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_portfolios() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio_intelligence.portfolios"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_portfolio_events() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    portfolio_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio_intelligence.portfolio_events "
                "(portfolio_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": portfolio_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio_intelligence.portfolio_events SET kind = 'other' "
                    "WHERE portfolio_id = :id"
                ),
                {"id": portfolio_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_portfolio_events() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio_intelligence.portfolio_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_portfolio_positions() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    position_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio_intelligence.portfolio_positions "
                "(position_id, portfolio_id, asset_symbol, position_direction, "
                "allocation_percentage, created_at) "
                "VALUES (:id, 'pf-1', 'XAUUSD', 'long', 5.0, :now)"
            ),
            {"id": position_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT asset_symbol FROM portfolio_intelligence.portfolio_positions "
                "WHERE position_id = :id"
            ),
            {"id": position_id},
        ).one()
        assert row.asset_symbol == "XAUUSD"
    engine.dispose()


def test_role_cannot_update_portfolio_positions() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    position_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio_intelligence.portfolio_positions "
                "(position_id, portfolio_id, asset_symbol, position_direction, "
                "allocation_percentage, created_at) "
                "VALUES (:id, 'pf-1', 'XAUUSD', 'long', 5.0, :now)"
            ),
            {"id": position_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio_intelligence.portfolio_positions "
                    "SET asset_symbol = 'other' WHERE position_id = :id"
                ),
                {"id": position_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_portfolio_positions() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("DELETE FROM portfolio_intelligence.portfolio_positions")
        )
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_portfolio_recommendations() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    recommendation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio_intelligence.portfolio_recommendations "
                "(recommendation_id, portfolio_id, alpha_candidate_id, strategy_id, "
                "confidence, recommendation_type, priority, notes, created_at) "
                "VALUES (:id, 'pf-1', 'alpha-1', NULL, 0.8, 'increase', 1, NULL, :now)"
            ),
            {"id": recommendation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT recommendation_type FROM "
                "portfolio_intelligence.portfolio_recommendations "
                "WHERE recommendation_id = :id"
            ),
            {"id": recommendation_id},
        ).one()
        assert row.recommendation_type == "increase"
    engine.dispose()


def test_role_cannot_update_portfolio_recommendations() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    recommendation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio_intelligence.portfolio_recommendations "
                "(recommendation_id, portfolio_id, alpha_candidate_id, strategy_id, "
                "confidence, recommendation_type, priority, notes, created_at) "
                "VALUES (:id, 'pf-1', 'alpha-1', NULL, 0.8, 'increase', 1, NULL, :now)"
            ),
            {"id": recommendation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio_intelligence.portfolio_recommendations "
                    "SET recommendation_type = 'other' WHERE recommendation_id = :id"
                ),
                {"id": recommendation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_portfolio_recommendations() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("DELETE FROM portfolio_intelligence.portfolio_recommendations")
        )
        connection.commit()
    engine.dispose()


def test_role_cannot_read_research_orchestrator_schema() -> None:
    engine = create_engine(get_settings().portfolio_intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research_orchestrator.workflows"))
    engine.dispose()


def test_other_roles_cannot_read_portfolio_intelligence_schema() -> None:
    """The reverse boundary: `research_orchestrator`'s own role must not
    gain access to `portfolio_intelligence`'s tables -- schema isolation
    is bidirectional."""
    engine = create_engine(get_settings().research_orchestrator_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM portfolio_intelligence.portfolios"))
    engine.dispose()
