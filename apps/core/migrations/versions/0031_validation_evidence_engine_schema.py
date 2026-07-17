"""validation_evidence_engine schema, role, and tables (docs/03 §3;
ADR-0031; Milestone 29). Append-only --
`aurum_validation_evidence_engine` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0031
Revises: 0030
Create Date: 2026-07-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0031"
down_revision: str | None = "0030"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_validation_evidence_engine"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS validation_evidence_engine")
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
        "validations",
        sa.Column("validation_id", sa.String(), primary_key=True),
        sa.Column("related_hypothesis_id", sa.String(), nullable=False),
        sa.Column("validation_type", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        schema="validation_evidence_engine",
    )
    op.create_index(
        "ix_validations_related_hypothesis_id",
        "validations",
        ["related_hypothesis_id"],
        schema="validation_evidence_engine",
    )
    op.create_index(
        "ix_validations_validation_type",
        "validations",
        ["validation_type"],
        schema="validation_evidence_engine",
    )

    op.create_table(
        "validation_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("validation_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="validation_evidence_engine",
    )
    op.create_index(
        "ix_validation_events_validation_id",
        "validation_events",
        ["validation_id"],
        schema="validation_evidence_engine",
    )
    op.create_index(
        "ix_validation_events_kind",
        "validation_events",
        ["kind"],
        schema="validation_evidence_engine",
    )

    op.execute(f"GRANT USAGE ON SCHEMA validation_evidence_engine TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA validation_evidence_engine TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA validation_evidence_engine GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(
        f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA validation_evidence_engine TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA validation_evidence_engine GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("validation_events", schema="validation_evidence_engine")
    op.drop_table("validations", schema="validation_evidence_engine")
    op.execute(f"REVOKE ALL ON SCHEMA validation_evidence_engine FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS validation_evidence_engine CASCADE")
