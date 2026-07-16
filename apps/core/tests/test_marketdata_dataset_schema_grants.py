"""T-SCHEMA for Milestone 23's new tables: proves `aurum_marketdata`
remains insert-only on `dataset_manifests`, `dataset_certification_
reports`, and `instrument_metadata_versions` — same pattern as
`test_marketdata_schema_grants.py`. Requires a real Postgres with
migrations applied."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_marketdata_role_cannot_update_dataset_manifests() -> None:
    dataset_id = f"grant-test-manifest-{uuid.uuid4().hex[:12]}"
    engine = create_engine(get_settings().marketdata_database_url)
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO marketdata.dataset_manifests "
                "(dataset_id, dataset_fingerprint, canonical_instrument, "
                "timeframe, source_provider, source_dataset_id, "
                "source_revision, source_origin, instrument_metadata_version, "
                "ingestion_config_version, code_version, row_count, "
                "imported_at) VALUES "
                "(:dataset_id, 'fp-1', 'GRANT/TEST', '5m', "
                "'sample', 'ds-1', 'rev-1', 'sample', 'v1', 'v1', 'v1', 0, :ts)"
            ),
            {"dataset_id": dataset_id, "ts": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE marketdata.dataset_manifests "
                    "SET source_revision = 'tampered'"
                )
            )
            connection.commit()
    engine.dispose()


def test_marketdata_role_cannot_delete_dataset_certification_reports() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM marketdata.dataset_certification_reports"))
        connection.commit()
    engine.dispose()


def test_marketdata_role_cannot_update_instrument_metadata_versions() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text(
                "UPDATE marketdata.instrument_metadata_versions "
                "SET verification_notes = 'tampered'"
            )
        )
        connection.commit()
    engine.dispose()


def test_marketdata_role_cannot_delete_dataset_supersessions() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM marketdata.dataset_supersessions"))
        connection.commit()
    engine.dispose()
