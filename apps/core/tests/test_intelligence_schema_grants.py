"""T-SCHEMA: proves the `aurum_intelligence` role is genuinely
insert-only and schema-isolated at the database level (docs/02
P-06/P-10), same pattern as `test_marketdata_schema_grants.py`. Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_intelligence_role_cannot_update_feature_definitions() -> None:
    engine = create_engine(get_settings().intelligence_database_url)
    row_id = str(uuid4())
    feature_id = f"grant-test-feature-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO intelligence.feature_definitions "
                "(id, feature_id, version, name, purpose, description, inputs, "
                "output_type, units, parameters, config_owner, research_status, "
                "epistemic_tier, status, created_at) "
                "VALUES (:id, :feature_id, 'v1', 'n', 'p', 'd', '[]'::jsonb, "
                "'decimal', 'price', '[]'::jsonb, 'intelligence', 'descriptive', "
                "'F', 'active', :now)"
            ),
            {"id": row_id, "feature_id": feature_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE intelligence.feature_definitions SET status = 'retired' "
                    "WHERE id = :id"
                ),
                {"id": row_id},
            )
            connection.commit()
    engine.dispose()


def test_intelligence_role_cannot_delete_feature_values() -> None:
    engine = create_engine(get_settings().intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM intelligence.feature_values"))
        connection.commit()
    engine.dispose()


def test_intelligence_role_cannot_update_regime_records() -> None:
    engine = create_engine(get_settings().intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("UPDATE intelligence.regime_records SET regime = 'tampered'")
        )
        connection.commit()
    engine.dispose()


def test_intelligence_role_cannot_read_registry_schema() -> None:
    engine = create_engine(get_settings().intelligence_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM registry.configuration_versions"))
    engine.dispose()


def test_registry_role_cannot_read_intelligence_schema() -> None:
    engine = create_engine(get_settings().registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM intelligence.feature_values"))
    engine.dispose()


def test_marketdata_role_cannot_read_intelligence_schema() -> None:
    """Enforces the import-boundary correction made this milestone at the
    database level too: `marketdata` has no legitimate reason to read
    `intelligence`'s tables."""
    engine = create_engine(get_settings().marketdata_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM intelligence.feature_values"))
    engine.dispose()
