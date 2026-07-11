"""Migration test: proves `marketdata.candles` is a real TimescaleDB
hypertable (task scope item 4: "Store canonical candles in TimescaleDB/
PostgreSQL"), not just a plain table — a DB-level fact, not something
`marketdata/models.py` can assert on its own. Requires a real Postgres
with migrations applied."""

from sqlalchemy import create_engine, text

from aurum_core.common.config import get_settings


def test_candles_table_is_a_timescaledb_hypertable() -> None:
    engine = create_engine(get_settings().marketdata_database_url)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT hypertable_name FROM timescaledb_information.hypertables "
                "WHERE hypertable_schema = 'marketdata' "
                "AND hypertable_name = 'candles'"
            )
        ).fetchone()
    engine.dispose()
    assert row is not None, "marketdata.candles is not registered as a hypertable"


def test_raw_bars_and_normalised_bars_are_plain_tables_not_hypertables() -> None:
    """Deliberate scope simplification (marketdata/models.py module
    docstring): only L2 needs hypertable partitioning this milestone."""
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
