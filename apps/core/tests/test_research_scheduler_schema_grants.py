"""T-SCHEMA: proves the `aurum_research_scheduler` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_portfolio_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_research_jobs() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    job_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_scheduler.research_jobs "
                "(job_id, research_domain, manual_priority, created_at, dependencies) "
                "VALUES (:job_id, 'intraday_research', '50', :now, '[]')"
            ),
            {"job_id": job_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT research_domain FROM research_scheduler.research_jobs "
                "WHERE job_id = :job_id"
            ),
            {"job_id": job_id},
        ).one()
        assert row.research_domain == "intraday_research"
    engine.dispose()


def test_role_cannot_update_research_jobs() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    job_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_scheduler.research_jobs "
                "(job_id, research_domain, manual_priority, created_at, dependencies) "
                "VALUES (:job_id, 'intraday_research', '50', :now, '[]')"
            ),
            {"job_id": job_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_scheduler.research_jobs SET research_domain = 'other' "
                    "WHERE job_id = :job_id"
                ),
                {"job_id": job_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_research_jobs() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research_scheduler.research_jobs"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_research_scheduler_events() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    job_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_scheduler.research_scheduler_events "
                "(job_id, kind, payload, recorded_at) "
                "VALUES (:job_id, 'JOB_CREATED', '{}', :now)"
            ),
            {"job_id": job_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_scheduler.research_scheduler_events SET kind = 'other' "
                    "WHERE job_id = :job_id"
                ),
                {"job_id": job_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_research_scheduler_events() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("DELETE FROM research_scheduler.research_scheduler_events")
        )
        connection.commit()
    engine.dispose()


def test_role_cannot_read_portfolio_schema() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM portfolio.portfolio_events"))
    engine.dispose()


def test_other_roles_cannot_read_research_scheduler_schema() -> None:
    """The reverse boundary: `portfolio`'s own role must not gain
    access to `research_scheduler`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().portfolio_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research_scheduler.research_jobs"))
    engine.dispose()
