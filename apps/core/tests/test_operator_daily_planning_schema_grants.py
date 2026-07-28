"""T-SCHEMA: proves the new `aurum_operator` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10) -- the first schema/role this milestone's own top-level
`aurum_core.operator` package has ever needed (`operator_intelligence`,
Milestone 52, remains schema-less). Mirrors
`test_research_scheduler_schema_grants.py`. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def _engine() -> Engine:
    return create_engine(get_settings().operator_database_url)


# --- daily_plan_versions -------------------------------------------------


def test_role_can_insert_and_select_daily_plan_versions() -> None:
    engine = _engine()
    version_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.daily_plan_versions (daily_plan_version_id, "
                "version, parameters_version, plan_date, market_outlook, "
                "overall_readiness, primary_focus, expected_volatility, "
                "portfolio_readiness, created_at) VALUES (:id, 1, 'v1', "
                "CURRENT_DATE, 'outlook', 'ready', 'focus', 'normal', "
                "'ready', :now)"
            ),
            {"id": version_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT overall_readiness FROM operator.daily_plan_versions "
                "WHERE daily_plan_version_id = :id"
            ),
            {"id": version_id},
        ).one()
        assert row.overall_readiness == "ready"
    engine.dispose()


def test_role_cannot_update_daily_plan_versions() -> None:
    engine = _engine()
    version_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.daily_plan_versions (daily_plan_version_id, "
                "version, parameters_version, plan_date, market_outlook, "
                "overall_readiness, primary_focus, expected_volatility, "
                "portfolio_readiness, created_at) VALUES (:id, 1, 'v1', "
                "CURRENT_DATE, 'outlook', 'ready', 'focus', 'normal', "
                "'ready', :now)"
            ),
            {"id": version_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE operator.daily_plan_versions SET overall_readiness = "
                    "'limited' WHERE daily_plan_version_id = :id"
                ),
                {"id": version_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_daily_plan_versions() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM operator.daily_plan_versions"))
        connection.commit()
    engine.dispose()


# --- daily_plan_events -------------------------------------------------


def test_role_can_insert_and_select_daily_plan_events() -> None:
    engine = _engine()
    version_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.daily_plan_events (daily_plan_version_id, "
                "kind, payload, recorded_at) VALUES (:id, 'DailyPlanCreated', "
                "'{}', :now)"
            ),
            {"id": version_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM operator.daily_plan_events WHERE "
                "daily_plan_version_id = :id"
            ),
            {"id": version_id},
        ).one()
        assert row.kind == "DailyPlanCreated"
    engine.dispose()


def test_role_cannot_update_daily_plan_events() -> None:
    engine = _engine()
    version_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.daily_plan_events (daily_plan_version_id, "
                "kind, payload, recorded_at) VALUES (:id, 'DailyPlanCreated', "
                "'{}', :now)"
            ),
            {"id": version_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE operator.daily_plan_events SET kind = 'DailyPlanArchived' "
                    "WHERE daily_plan_version_id = :id"
                ),
                {"id": version_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_daily_plan_events() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM operator.daily_plan_events"))
        connection.commit()
    engine.dispose()


# --- watchlist_entries -------------------------------------------------


def test_role_can_insert_and_select_watchlist_entries() -> None:
    engine = _engine()
    entry_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.watchlist_entries (watchlist_entry_id, "
                "daily_plan_version_id, opportunity_id, edge_id, asset, "
                "direction, priority_rank, priority_level, readiness_level, "
                "activation_conditions, risk_status, time_sensitivity, "
                "invalidation_conditions, created_at) VALUES (:id, "
                "'plan-1', 'opp-1', 'edge-1', 'XAU/USD', 'long', 1, "
                "'high', 'ready', 'conditions', 'clear', 'none', "
                "'invalidation', :now)"
            ),
            {"id": entry_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT priority_level FROM operator.watchlist_entries "
                "WHERE watchlist_entry_id = :id"
            ),
            {"id": entry_id},
        ).one()
        assert row.priority_level == "high"
    engine.dispose()


def test_role_cannot_update_watchlist_entries() -> None:
    engine = _engine()
    entry_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.watchlist_entries (watchlist_entry_id, "
                "daily_plan_version_id, opportunity_id, edge_id, asset, "
                "direction, priority_rank, priority_level, readiness_level, "
                "activation_conditions, risk_status, time_sensitivity, "
                "invalidation_conditions, created_at) VALUES (:id, "
                "'plan-1', 'opp-1', 'edge-1', 'XAU/USD', 'long', 1, "
                "'high', 'ready', 'conditions', 'clear', 'none', "
                "'invalidation', :now)"
            ),
            {"id": entry_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE operator.watchlist_entries SET priority_level = 'low' "
                    "WHERE watchlist_entry_id = :id"
                ),
                {"id": entry_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_watchlist_entries() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM operator.watchlist_entries"))
        connection.commit()
    engine.dispose()


# --- daily_planning_evidence -------------------------------------------------


def test_role_can_insert_and_select_daily_planning_evidence() -> None:
    engine = _engine()
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.daily_planning_evidence "
                "(daily_planning_evidence_id, daily_plan_version_id, "
                "evidence_type, reference_id, claim, created_at) VALUES "
                "(:id, 'plan-1', 'opportunity_ranking', 'ref-1', 'claim', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT evidence_type FROM operator.daily_planning_evidence "
                "WHERE daily_planning_evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.evidence_type == "opportunity_ranking"
    engine.dispose()


def test_role_cannot_update_daily_planning_evidence() -> None:
    engine = _engine()
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO operator.daily_planning_evidence "
                "(daily_planning_evidence_id, daily_plan_version_id, "
                "evidence_type, reference_id, claim, created_at) VALUES "
                "(:id, 'plan-1', 'opportunity_ranking', 'ref-1', 'claim', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE operator.daily_planning_evidence SET claim = "
                    "'other' WHERE daily_planning_evidence_id = :id"
                ),
                {"id": evidence_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_daily_planning_evidence() -> None:
    engine = _engine()
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM operator.daily_planning_evidence"))
        connection.commit()
    engine.dispose()
