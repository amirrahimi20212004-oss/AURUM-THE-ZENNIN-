"""Migration test for the `operator` schema (migration 0054): proves
the primary-key constraints and the `daily_plan_events.id`
autoincrement are real, DB-enforced facts. Mirrors
`test_research_scheduler_migration.py`. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_daily_plan_versions_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().operator_database_url)
    version_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO operator.daily_plan_versions (daily_plan_version_id, "
        "version, parameters_version, plan_date, market_outlook, "
        "overall_readiness, primary_focus, expected_volatility, "
        "portfolio_readiness, created_at) VALUES (:id, 1, 'v1', "
        "CURRENT_DATE, 'outlook', 'ready', 'focus', 'normal', 'ready', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": version_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": version_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_daily_plan_events_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().operator_database_url)
    version_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO operator.daily_plan_events (daily_plan_version_id, kind, "
        "payload, recorded_at) VALUES (:id, 'DailyPlanCreated', '{}', :now) "
        "RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": version_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": version_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_watchlist_entries_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().operator_database_url)
    entry_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO operator.watchlist_entries (watchlist_entry_id, "
        "daily_plan_version_id, opportunity_id, edge_id, asset, direction, "
        "priority_rank, priority_level, readiness_level, activation_conditions, "
        "risk_status, time_sensitivity, invalidation_conditions, created_at) "
        "VALUES (:id, 'plan-1', 'opp-1', 'edge-1', 'XAU/USD', 'long', 1, "
        "'high', 'ready', 'conditions', 'clear', 'none', 'invalidation', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": entry_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": entry_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_daily_planning_evidence_rejects_duplicate_id() -> None:
    engine = create_engine(get_settings().operator_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO operator.daily_planning_evidence "
        "(daily_planning_evidence_id, daily_plan_version_id, evidence_type, "
        "reference_id, claim, created_at) VALUES (:id, 'plan-1', "
        "'opportunity_ranking', 'ref-1', 'claim', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_operator_schema_exists() -> None:
    engine = create_engine(get_settings().operator_database_url)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT schema_name FROM information_schema.schemata "
                "WHERE schema_name = 'operator'"
            )
        ).one_or_none()
        assert row is not None
    engine.dispose()


def test_aurum_operator_role_exists() -> None:
    engine = create_engine(get_settings().operator_database_url)
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT rolname FROM pg_roles WHERE rolname = 'aurum_operator'")
        ).one_or_none()
        assert row is not None
    engine.dispose()
