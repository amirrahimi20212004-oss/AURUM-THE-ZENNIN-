"""decisions schema, role, and tables — owned by pipeline alone, ADR-0006
(docs/03 §3; docs/02 P-06)

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_pipeline"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS decisions")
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

    op.create_table(
        "no_trade_records",
        sa.Column("record_id", sa.String(), primary_key=True),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("reason_codes", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decisions",
    )
    op.create_index(
        "ix_no_trade_records_correlation_id",
        "no_trade_records",
        ["correlation_id"],
        schema="decisions",
    )

    op.create_table(
        "fingerprints",
        sa.Column("correlation_id", sa.String(), primary_key=True),
        sa.Column("clock_mode", sa.String(), nullable=False),
        sa.Column("evaluation_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_candle_ids", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("configuration_version", sa.String(), nullable=False),
        sa.Column("dataset_versions", sa.String(), nullable=False),
        sa.Column("application_commit_hash", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=True),
        sa.Column("risk_profile_version", sa.String(), nullable=True),
        sa.Column("feature_definition_version", sa.String(), nullable=True),
        sa.Column("feature_engine_version", sa.String(), nullable=True),
        sa.Column("feature_schema_version", sa.String(), nullable=True),
        sa.Column("feature_vector_schema_version", sa.String(), nullable=True),
        sa.Column("feature_configuration_version", sa.String(), nullable=True),
        sa.Column("news_calendar_version", sa.String(), nullable=True),
        sa.Column("rng_seed", sa.Integer(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decisions",
    )

    # Insert-only (docs/02 P-06/P-10): SELECT+INSERT only, no UPDATE/DELETE.
    op.execute(f"GRANT USAGE ON SCHEMA decisions TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA decisions TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA decisions "
        f"GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("fingerprints", schema="decisions")
    op.drop_index(
        "ix_no_trade_records_correlation_id",
        table_name="no_trade_records",
        schema="decisions",
    )
    op.drop_table("no_trade_records", schema="decisions")
    op.execute(f"REVOKE ALL ON SCHEMA decisions FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS decisions CASCADE")
