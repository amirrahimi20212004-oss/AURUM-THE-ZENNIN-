"""T-SCHEMA: proves the `aurum_marketdata` role is genuinely insert-only
and schema-isolated at the database level (docs/02 P-06/P-10), same
pattern as `test_schema_grants.py`. Requires a real Postgres with
migrations applied."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_marketdata_role_cannot_update_candles() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO marketdata.candles "
                "(close_time, candle_id, instrument, timeframe, open_time, "
                "open_mantissa, open_scale, high_mantissa, high_scale, "
                "low_mantissa, low_scale, close_mantissa, close_scale, "
                "candle_build_version, source_l1_ids, is_synthetic, created_at) "
                "VALUES (:ct, 'grant-test-1', 'GRANT/TEST', '5m', :ct, "
                "190000, 2, 190100, 2, 189900, 2, 190050, 2, 'v1', '{}', true, :ct)"
            ),
            {"ct": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text("UPDATE marketdata.candles SET candle_build_version = 'tampered'")
            )
            connection.commit()
    engine.dispose()


def test_marketdata_role_cannot_delete_raw_bars() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM marketdata.raw_bars"))
        connection.commit()
    engine.dispose()


def test_marketdata_role_cannot_read_registry_schema() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM registry.configuration_versions"))
    engine.dispose()


def test_registry_role_cannot_read_marketdata_schema() -> None:
    engine = create_engine(get_settings().registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM marketdata.candles"))
    engine.dispose()


def test_marketdata_role_cannot_update_import_batches() -> None:
    """import_batches is an append-only event log (see `ImportBatchEvent`
    docstring) — no role, including the schema's own, may UPDATE it."""
    engine = create_engine(get_settings().marketdata_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("UPDATE marketdata.import_batches SET event_type = 'tampered'")
        )
        connection.commit()
    engine.dispose()
