"""Migration test for the `research_scheduler` schema (migration 0028):
proves the primary-key constraint on `research_jobs.job_id` and the
`research_scheduler_events.id` autoincrement are real, DB-enforced
facts. Mirrors `test_portfolio_migration.py`. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_research_jobs_rejects_duplicate_job_id() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    job_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_scheduler.research_jobs "
        "(job_id, research_domain, manual_priority, created_at, dependencies) "
        "VALUES (:job_id, 'intraday_research', '50', :now, '[]')"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"job_id": job_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"job_id": job_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_research_scheduler_events_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().research_scheduler_database_url)
    job_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_scheduler.research_scheduler_events "
        "(job_id, kind, payload, recorded_at) "
        "VALUES (:job_id, 'JOB_CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"job_id": job_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"job_id": job_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
