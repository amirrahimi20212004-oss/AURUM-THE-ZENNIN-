"""marketdata schema, role, and tables (docs/03 §3; docs/04 §1; Milestone
2). `candles` is a TimescaleDB hypertable partitioned on `close_time`
(task scope: "Store canonical candles in TimescaleDB/PostgreSQL" — L0/L1
are plain indexed tables on the same Timescale-enabled instance; see
`marketdata/models.py` module docstring for why only L2 needs Timescale's
hypertable machinery in this milestone).

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_marketdata"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS marketdata")
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{_ROLE}') THEN
                CREATE ROLE {_ROLE} LOGIN PASSWORD '{_ROLE}';
            END IF;
        END
        $$;
        """
    )

    # Append-only event log (see marketdata/models.py ImportBatchEvent
    # docstring for why this is not a mutable status column).
    op.create_table(
        "import_batches",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("vendor", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=False),
        sa.Column("requested_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("requested_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("adapter_version", sa.String(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("records_fetched", sa.Integer(), nullable=True),
        sa.Column("records_inserted", sa.Integer(), nullable=True),
        sa.Column("records_duplicate", sa.Integer(), nullable=True),
        sa.Column("records_rejected", sa.Integer(), nullable=True),
        sa.Column("error_detail", sa.String(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_import_batches_batch_id",
        "import_batches",
        ["batch_id"],
        schema="marketdata",
    )

    op.create_table(
        "raw_bars",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.String(), nullable=False),
        sa.Column("vendor", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=False),
        sa.Column("vendor_open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload_hash", sa.String(), nullable=False),
        sa.Column("raw_payload", JSONB(), nullable=False),
        sa.Column("vendor_sequence", sa.String(), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_raw_bars_batch_id", "raw_bars", ["batch_id"], schema="marketdata"
    )
    op.create_index(
        "ix_raw_bars_vendor_open_time",
        "raw_bars",
        ["vendor_open_time"],
        schema="marketdata",
    )
    op.create_unique_constraint(
        "uq_raw_bars_natural_key",
        "raw_bars",
        ["vendor", "instrument", "resolution", "vendor_open_time"],
        schema="marketdata",
    )

    op.create_table(
        "import_rejections",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("layer", sa.String(), nullable=False),
        sa.Column("batch_id", sa.String(), nullable=True),
        sa.Column("source_raw_id", sa.BigInteger(), nullable=True),
        sa.Column("reason_code", sa.String(), nullable=False),
        sa.Column("detail", sa.String(), nullable=False),
        sa.Column("vendor", sa.String(), nullable=True),
        sa.Column("instrument", sa.String(), nullable=True),
        sa.Column("resolution", sa.String(), nullable=True),
        sa.Column("raw_payload", JSONB(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_import_rejections_batch_id",
        "import_rejections",
        ["batch_id"],
        schema="marketdata",
    )

    op.create_table(
        "normalised_bars",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source_raw_id", sa.BigInteger(), nullable=False),
        sa.Column("vendor", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("open_scale", sa.SmallInteger(), nullable=False),
        sa.Column("high_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("high_scale", sa.SmallInteger(), nullable=False),
        sa.Column("low_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("low_scale", sa.SmallInteger(), nullable=False),
        sa.Column("close_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("close_scale", sa.SmallInteger(), nullable=False),
        sa.Column("volume", sa.BigInteger(), nullable=True),
        sa.Column("normalisation_version", sa.String(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("normalised_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_normalised_bars_source_raw_id",
        "normalised_bars",
        ["source_raw_id"],
        schema="marketdata",
    )
    op.create_index(
        "ix_normalised_bars_open_time",
        "normalised_bars",
        ["open_time"],
        schema="marketdata",
    )
    op.create_unique_constraint(
        "uq_normalised_bars_natural_key",
        "normalised_bars",
        ["instrument", "resolution", "open_time", "normalisation_version"],
        schema="marketdata",
    )

    # candles (L2) — TimescaleDB hypertable partitioned on close_time.
    # Composite primary key (id, close_time): Timescale requires every
    # unique index on a hypertable to include the partitioning column.
    op.create_table(
        "candles",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("close_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("candle_id", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("timeframe", sa.String(), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("open_scale", sa.SmallInteger(), nullable=False),
        sa.Column("high_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("high_scale", sa.SmallInteger(), nullable=False),
        sa.Column("low_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("low_scale", sa.SmallInteger(), nullable=False),
        sa.Column("close_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("close_scale", sa.SmallInteger(), nullable=False),
        sa.Column("volume", sa.BigInteger(), nullable=True),
        sa.Column("candle_build_version", sa.String(), nullable=False),
        sa.Column("source_l1_ids", sa.ARRAY(sa.BigInteger()), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", "close_time"),
        schema="marketdata",
    )
    op.execute(
        "SELECT create_hypertable("
        "'marketdata.candles', 'close_time', if_not_exists => TRUE)"
    )
    op.create_index(
        "ix_candles_candle_id", "candles", ["candle_id"], schema="marketdata"
    )
    op.create_index(
        "ix_candles_instrument_timeframe_close_time",
        "candles",
        ["instrument", "timeframe", "close_time"],
        schema="marketdata",
    )
    op.create_unique_constraint(
        "uq_candles_natural_key",
        "candles",
        ["instrument", "timeframe", "close_time", "candle_build_version"],
        schema="marketdata",
    )

    op.create_table(
        "data_quality_states",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("data_region", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("layer", sa.String(), nullable=False),
        sa.Column("timeframe_or_resolution", sa.String(), nullable=False),
        sa.Column("region_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("region_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("previous_state", sa.String(), nullable=False),
        sa.Column("new_state", sa.String(), nullable=False),
        sa.Column("reasons", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("check_name", sa.String(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_data_quality_states_instrument",
        "data_quality_states",
        ["instrument"],
        schema="marketdata",
    )
    op.create_index(
        "ix_data_quality_states_region_end",
        "data_quality_states",
        ["region_end"],
        schema="marketdata",
    )

    # Insert-only (docs/02 P-06/P-10): SELECT+INSERT only, no UPDATE/DELETE.
    op.execute(f"GRANT USAGE ON SCHEMA marketdata TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA marketdata TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA marketdata "
        f"GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA marketdata TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA marketdata "
        f"GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("data_quality_states", schema="marketdata")
    op.drop_table("candles", schema="marketdata")
    op.drop_table("normalised_bars", schema="marketdata")
    op.drop_table("import_rejections", schema="marketdata")
    op.drop_table("raw_bars", schema="marketdata")
    op.drop_table("import_batches", schema="marketdata")
    op.execute(f"REVOKE ALL ON SCHEMA marketdata FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS marketdata CASCADE")
