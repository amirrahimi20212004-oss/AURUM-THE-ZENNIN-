"""Migration test for 0024 (Milestone 23): proves the new tables exist
with the expected constraints and are plain tables, not TimescaleDB
hypertables (only `candles`, L2, needs hypertable partitioning — see
`marketdata/models.py`'s module docstring). Requires a real Postgres
with migrations applied."""

from sqlalchemy import create_engine, text

from aurum_core.common.config import get_settings

_NEW_TABLES = {
    "instrument_metadata_versions",
    "dataset_manifests",
    "dataset_supersessions",
    "dataset_certification_reports",
}


def test_new_tables_exist_in_marketdata_schema() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'marketdata'"
            )
        ).fetchall()
    engine.dispose()
    existing = {row[0] for row in rows}
    assert existing >= _NEW_TABLES


def test_new_tables_are_not_hypertables() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT hypertable_name FROM timescaledb_information.hypertables "
                "WHERE hypertable_schema = 'marketdata'"
            )
        ).fetchall()
    engine.dispose()
    hypertable_names = {row[0] for row in rows}
    assert hypertable_names == {"candles"}
    assert not (_NEW_TABLES & hypertable_names)


def test_instrument_metadata_versions_has_unique_symbol_version_constraint() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT conname FROM pg_constraint "
                "WHERE conname = 'uq_instrument_metadata_versions_symbol_version'"
            )
        ).fetchone()
    engine.dispose()
    assert row is not None


def test_dataset_manifests_dataset_id_is_primary_key() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT a.attname FROM pg_index i "
                "JOIN pg_attribute a ON a.attrelid = i.indrelid "
                "AND a.attnum = ANY(i.indkey) "
                "WHERE i.indrelid = 'marketdata.dataset_manifests'::regclass "
                "AND i.indisprimary"
            )
        ).fetchall()
    engine.dispose()
    assert {r[0] for r in row} == {"dataset_id"}
