"""Historical dataset import/certification tables (Milestone 23 brief,
deliverables 2, 4, 5, 8): `instrument_metadata_versions`,
`dataset_manifests`, `dataset_supersessions`,
`dataset_certification_reports`. Same `marketdata` schema/role as 0005;
only adds tables — no new schema, no new role.

Revision ID: 0024
Revises: 0023
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0024"
down_revision: str | None = "0023"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_marketdata"


def upgrade() -> None:
    op.create_table(
        "instrument_metadata_versions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("canonical_symbol", sa.String(), nullable=False),
        sa.Column("metadata_version", sa.String(), nullable=False),
        sa.Column("asset_class", sa.String(), nullable=False),
        sa.Column("series_type", sa.String(), nullable=False),
        sa.Column("base_currency", sa.String(), nullable=True),
        sa.Column("quote_currency", sa.String(), nullable=True),
        sa.Column("price_precision", sa.SmallInteger(), nullable=True),
        sa.Column("tick_size_mantissa", sa.BigInteger(), nullable=True),
        sa.Column("tick_size_scale", sa.SmallInteger(), nullable=True),
        sa.Column("trading_timezone", sa.String(), nullable=True),
        sa.Column("session_calendar_ref", sa.String(), nullable=True),
        sa.Column("weekend_rule", sa.String(), nullable=True),
        sa.Column("dst_behavior", sa.String(), nullable=True),
        sa.Column("expected_timeframes", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("volume_semantics", sa.String(), nullable=False),
        sa.Column("bid_ask_available", sa.Boolean(), nullable=True),
        sa.Column("provider_symbol_map", JSONB(), nullable=False),
        sa.Column("requires_provider_verification", sa.Boolean(), nullable=False),
        sa.Column("verification_notes", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_instrument_metadata_versions_canonical_symbol",
        "instrument_metadata_versions",
        ["canonical_symbol"],
        schema="marketdata",
    )
    op.create_unique_constraint(
        "uq_instrument_metadata_versions_symbol_version",
        "instrument_metadata_versions",
        ["canonical_symbol", "metadata_version"],
        schema="marketdata",
    )

    op.create_table(
        "dataset_manifests",
        sa.Column("dataset_id", sa.String(), primary_key=True),
        sa.Column("dataset_fingerprint", sa.String(), nullable=False),
        sa.Column("canonical_instrument", sa.String(), nullable=False),
        sa.Column("timeframe", sa.String(), nullable=False),
        sa.Column("source_provider", sa.String(), nullable=False),
        sa.Column("source_dataset_id", sa.String(), nullable=False),
        sa.Column("source_revision", sa.String(), nullable=False),
        sa.Column("source_origin", sa.String(), nullable=False),
        sa.Column("instrument_metadata_version", sa.String(), nullable=False),
        sa.Column("ingestion_config_version", sa.String(), nullable=False),
        sa.Column("code_version", sa.String(), nullable=False),
        sa.Column("row_count", sa.BigInteger(), nullable=False),
        sa.Column("first_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_dataset_manifests_fingerprint",
        "dataset_manifests",
        ["dataset_fingerprint"],
        schema="marketdata",
    )
    op.create_index(
        "ix_dataset_manifests_canonical_instrument",
        "dataset_manifests",
        ["canonical_instrument"],
        schema="marketdata",
    )

    op.create_table(
        "dataset_supersessions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("supersedes_dataset_id", sa.String(), nullable=False),
        sa.Column("superseded_by_dataset_id", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_dataset_supersessions_supersedes",
        "dataset_supersessions",
        ["supersedes_dataset_id"],
        schema="marketdata",
    )

    op.create_table(
        "dataset_certification_reports",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("dataset_id", sa.String(), nullable=False),
        sa.Column("dataset_fingerprint", sa.String(), nullable=False),
        sa.Column("canonical_instrument", sa.String(), nullable=False),
        sa.Column("timeframe", sa.String(), nullable=False),
        sa.Column("source_provider", sa.String(), nullable=False),
        sa.Column("source_revision", sa.String(), nullable=False),
        sa.Column("first_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("total_rows", sa.BigInteger(), nullable=False),
        sa.Column("expected_rows", sa.BigInteger(), nullable=True),
        sa.Column("missing_bar_count", sa.BigInteger(), nullable=False),
        sa.Column("duplicate_count", sa.BigInteger(), nullable=False),
        sa.Column("conflicting_duplicate_count", sa.BigInteger(), nullable=False),
        sa.Column("out_of_order_count", sa.BigInteger(), nullable=False),
        sa.Column("invalid_ohlc_count", sa.BigInteger(), nullable=False),
        sa.Column("invalid_numeric_count", sa.BigInteger(), nullable=False),
        sa.Column("weekend_anomaly_count", sa.BigInteger(), nullable=False),
        sa.Column("session_anomaly_count", sa.BigInteger(), nullable=False),
        sa.Column("max_observed_gap_seconds", sa.BigInteger(), nullable=True),
        sa.Column("timezone_interpretation", sa.String(), nullable=False),
        sa.Column("volume_semantics", sa.String(), nullable=False),
        sa.Column("bid_ask_available", sa.Boolean(), nullable=False),
        sa.Column("certification_status", sa.String(), nullable=False),
        sa.Column("certification_reasons", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("code_version", sa.String(), nullable=False),
        sa.Column("configuration_version", sa.String(), nullable=False),
        sa.Column("certified_at", sa.DateTime(timezone=True), nullable=False),
        schema="marketdata",
    )
    op.create_index(
        "ix_dataset_certification_reports_dataset_id",
        "dataset_certification_reports",
        ["dataset_id"],
        schema="marketdata",
    )

    # Same insert-only grant pattern as 0006's re-grant on new tables in
    # an already-existing schema/role — the role already has SELECT/
    # INSERT via 0005's ALTER DEFAULT PRIVILEGES, repeated explicitly
    # here for auditability of these specific new tables.
    op.execute(
        f"GRANT SELECT, INSERT ON marketdata.instrument_metadata_versions "
        f"TO {_ROLE}"
    )
    op.execute(f"GRANT SELECT, INSERT ON marketdata.dataset_manifests TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON marketdata.dataset_supersessions TO {_ROLE}"
    )
    op.execute(
        f"GRANT SELECT, INSERT ON marketdata.dataset_certification_reports "
        f"TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("dataset_certification_reports", schema="marketdata")
    op.drop_table("dataset_supersessions", schema="marketdata")
    op.drop_table("dataset_manifests", schema="marketdata")
    op.drop_constraint(
        "uq_instrument_metadata_versions_symbol_version",
        "instrument_metadata_versions",
        schema="marketdata",
        type_="unique",
    )
    op.drop_table("instrument_metadata_versions", schema="marketdata")
