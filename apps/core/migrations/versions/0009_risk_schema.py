"""risk schema, role, and table (docs/03 §3; docs/02 P-05; Milestone 4).
Append-only — `aurum_risk` gets SELECT/INSERT only, no UPDATE/DELETE.

Revision ID: 0009
Revises: 0008
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_risk"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS risk")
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
        "risk_decisions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("candidate_params_hash", sa.String(), nullable=False),
        sa.Column("risk_profile_version", sa.String(), nullable=False),
        sa.Column("decision", sa.String(), nullable=False),
        sa.Column("reason_codes", sa.ARRAY(sa.String()), nullable=True),
        sa.Column("approved_size_mantissa", sa.BigInteger(), nullable=True),
        sa.Column("approved_size_scale", sa.SmallInteger(), nullable=True),
        sa.Column("approved_r_multiple_mantissa", sa.BigInteger(), nullable=True),
        sa.Column("approved_r_multiple_scale", sa.SmallInteger(), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="risk",
    )
    op.create_index(
        "ix_risk_decisions_candidate_params_hash",
        "risk_decisions",
        ["candidate_params_hash"],
        schema="risk",
    )
    op.create_unique_constraint(
        "uq_risk_decisions_hash_profile",
        "risk_decisions",
        ["candidate_params_hash", "risk_profile_version"],
        schema="risk",
    )

    op.execute(f"GRANT USAGE ON SCHEMA risk TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA risk TO {_ROLE}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA risk GRANT SELECT, INSERT ON TABLES TO {_ROLE}")
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA risk TO {_ROLE}")
    op.execute(f"ALTER DEFAULT PRIVILEGES IN SCHEMA risk GRANT USAGE ON SEQUENCES TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("risk_decisions", schema="risk")
    op.execute(f"REVOKE ALL ON SCHEMA risk FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS risk CASCADE")
