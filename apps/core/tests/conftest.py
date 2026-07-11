"""Skips DB-dependent tests with a clear, explicit reason when Postgres
isn't reachable, rather than failing with a raw connection-refused
traceback. `make up` (or CI's postgres service container) is what makes
these runnable.
"""

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from aurum_core.common.config import get_settings

_DB_DEPENDENT_FILES = {
    "test_pipeline_integration.py",
    "test_schema_grants.py",
    "test_registry.py",
    "test_audit.py",
    "test_registry_transformation_versions.py",
    "test_marketdata_ingestion.py",
    "test_marketdata_normalisation.py",
    "test_marketdata_candles.py",
    "test_marketdata_integrity.py",
    "test_marketdata_replay.py",
    "test_market_view.py",
    "test_marketdata_lineage.py",
    "test_marketdata_schema_grants.py",
    "test_marketdata_migration.py",
}


def _postgres_is_reachable() -> bool:
    try:
        engine = create_engine(
            get_settings().registry_database_url, connect_args={"connect_timeout": 2}
        )
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except OperationalError:
        return False


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    if _postgres_is_reachable():
        return
    skip_marker = pytest.mark.skip(
        reason="Postgres not reachable at registry_database_url — run `make up` "
        "first (or this is CI's postgres service container)."
    )
    for item in items:
        if item.path.name in _DB_DEPENDENT_FILES:
            item.add_marker(skip_marker)
