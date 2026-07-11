"""T-SCHEMA: proves the `aurum_research` role is genuinely insert-only
and schema-isolated at the database level (docs/02 P-06/P-10). Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_research_role_cannot_update_hypotheses() -> None:
    engine = create_engine(get_settings().research_database_url)
    hypothesis_id = f"grant-test-hyp-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.hypotheses "
                "(hypothesis_id, family_id, statement, mechanism_reasoning, source, "
                "registered_by, registered_at) "
                "VALUES (:id, 'fam', 's', 'm', 'human', 'tester', :now)"
            ),
            {"id": hypothesis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.hypotheses SET statement = 'tampered' "
                    "WHERE hypothesis_id = :id"
                ),
                {"id": hypothesis_id},
            )
            connection.commit()
    engine.dispose()


def test_research_role_cannot_delete_hypothesis_status_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.hypothesis_status_events"))
        connection.commit()
    engine.dispose()


def test_research_role_cannot_read_registry_schema() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM registry.configuration_versions"))
    engine.dispose()


def test_registry_role_cannot_read_research_schema() -> None:
    engine = create_engine(get_settings().registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.hypotheses"))
    engine.dispose()
