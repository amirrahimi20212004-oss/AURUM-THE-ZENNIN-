"""intelligence schema, role, and tables (docs/03 §3; DOC-17; DOC-18;
Milestone 3). Append-only throughout — `aurum_intelligence` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10), mirroring
0005's marketdata pattern exactly.

Revision ID: 0007
Revises: 0006
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_intelligence"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS intelligence")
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
        "feature_definitions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("feature_id", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("inputs", JSONB(), nullable=False),
        sa.Column("output_type", sa.String(), nullable=False),
        sa.Column("units", sa.String(), nullable=False),
        sa.Column("parameters", JSONB(), nullable=False),
        sa.Column("config_owner", sa.String(), nullable=False),
        sa.Column("research_status", sa.String(), nullable=False),
        sa.Column("epistemic_tier", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="intelligence",
    )
    op.create_index(
        "ix_feature_definitions_feature_id",
        "feature_definitions",
        ["feature_id"],
        schema="intelligence",
    )
    op.create_unique_constraint(
        "uq_feature_definitions_feature_id_version",
        "feature_definitions",
        ["feature_id", "version"],
        schema="intelligence",
    )

    op.create_table(
        "feature_values",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("feature_id", sa.String(), nullable=False),
        sa.Column("definition_version", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("evaluation_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("value_mantissa", sa.BigInteger(), nullable=True),
        sa.Column("value_scale", sa.SmallInteger(), nullable=True),
        sa.Column("value_int", sa.BigInteger(), nullable=True),
        sa.Column("value_str", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("source_candle_ids", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("engine_version", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="intelligence",
    )
    op.create_index(
        "ix_feature_values_feature_id", "feature_values", ["feature_id"], schema="intelligence"
    )
    op.create_index(
        "ix_feature_values_evaluation_time",
        "feature_values",
        ["evaluation_time"],
        schema="intelligence",
    )
    op.create_index(
        "ix_feature_values_lookup",
        "feature_values",
        ["feature_id", "definition_version", "instrument", "evaluation_time"],
        schema="intelligence",
    )

    op.create_table(
        "feature_vectors",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("feature_vector_ref", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("evaluation_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("vector_schema_version", sa.String(), nullable=False),
        sa.Column("content_hash", sa.String(), nullable=False),
        sa.Column("feature_value_ids", sa.ARRAY(sa.BigInteger()), nullable=False),
        sa.Column("source_candle_ids", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("dataset_versions", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="intelligence",
    )
    op.create_index(
        "ix_feature_vectors_feature_vector_ref",
        "feature_vectors",
        ["feature_vector_ref"],
        unique=True,
        schema="intelligence",
    )
    op.create_index(
        "ix_feature_vectors_evaluation_time",
        "feature_vectors",
        ["evaluation_time"],
        schema="intelligence",
    )
    op.create_index(
        "ix_feature_vectors_lookup",
        "feature_vectors",
        ["instrument", "vector_schema_version", "evaluation_time"],
        schema="intelligence",
    )

    op.create_table(
        "regime_records",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("classification_ref", sa.String(), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("regime", sa.String(), nullable=False),
        sa.Column("taxonomy_version", sa.String(), nullable=False),
        sa.Column("engine_version", sa.String(), nullable=False),
        sa.Column("config_version", sa.String(), nullable=False),
        sa.Column("feature_vector_schema_version", sa.String(), nullable=False),
        sa.Column("evaluation_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("feature_vector_ref", sa.String(), nullable=False),
        sa.Column("condition_trace", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("scores", JSONB(), nullable=False),
        sa.Column("previous_regime", sa.String(), nullable=True),
        sa.Column("dwell_count", sa.Integer(), nullable=False),
        sa.Column("from_regime", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="intelligence",
    )
    op.create_index(
        "ix_regime_records_classification_ref",
        "regime_records",
        ["classification_ref"],
        unique=True,
        schema="intelligence",
    )
    op.create_index(
        "ix_regime_records_instrument_evaluation_time",
        "regime_records",
        ["instrument", "evaluation_time"],
        schema="intelligence",
    )

    # Insert-only (docs/02 P-06/P-10): SELECT+INSERT only, no UPDATE/DELETE.
    op.execute(f"GRANT USAGE ON SCHEMA intelligence TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA intelligence TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA intelligence "
        f"GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA intelligence TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA intelligence "
        f"GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("regime_records", schema="intelligence")
    op.drop_table("feature_vectors", schema="intelligence")
    op.drop_table("feature_values", schema="intelligence")
    op.drop_table("feature_definitions", schema="intelligence")
    op.execute(f"REVOKE ALL ON SCHEMA intelligence FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS intelligence CASCADE")
