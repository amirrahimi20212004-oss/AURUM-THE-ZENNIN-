"""alpha_discovery schema, role, and tables (docs/03 §3; ADR-0037;
Milestone 35). Append-only -- `aurum_alpha_discovery` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0037
Revises: 0036
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0037"
down_revision: str | None = "0036"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_alpha_discovery"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS alpha_discovery")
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
        "alpha_candidates",
        sa.Column("alpha_candidate_id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("source_strategy", sa.String(), nullable=True),
        sa.Column("source_hypothesis", sa.String(), nullable=True),
        sa.Column("source_relationship", sa.String(), nullable=True),
        sa.Column("experiment_id", sa.String(), nullable=True),
        sa.Column("signal_type", sa.String(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_candidates_source_strategy",
        "alpha_candidates",
        ["source_strategy"],
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_candidates_source_hypothesis",
        "alpha_candidates",
        ["source_hypothesis"],
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_candidates_source_relationship",
        "alpha_candidates",
        ["source_relationship"],
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_candidates_experiment_id",
        "alpha_candidates",
        ["experiment_id"],
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_candidates_signal_type",
        "alpha_candidates",
        ["signal_type"],
        schema="alpha_discovery",
    )

    op.create_table(
        "alpha_candidate_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("alpha_candidate_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_candidate_events_alpha_candidate_id",
        "alpha_candidate_events",
        ["alpha_candidate_id"],
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_candidate_events_kind",
        "alpha_candidate_events",
        ["kind"],
        schema="alpha_discovery",
    )

    op.create_table(
        "alpha_evidence",
        sa.Column("evidence_id", sa.String(), primary_key=True),
        sa.Column("alpha_candidate_id", sa.String(), nullable=False),
        sa.Column("evidence_type", sa.String(), nullable=False),
        sa.Column("reference", sa.String(), nullable=False),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_evidence_alpha_candidate_id",
        "alpha_evidence",
        ["alpha_candidate_id"],
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_evidence_evidence_type",
        "alpha_evidence",
        ["evidence_type"],
        schema="alpha_discovery",
    )

    op.create_table(
        "alpha_assessments",
        sa.Column("assessment_id", sa.String(), primary_key=True),
        sa.Column("alpha_candidate_id", sa.String(), nullable=False),
        sa.Column("validation_reference", sa.String(), nullable=True),
        sa.Column("monte_carlo_reference", sa.String(), nullable=True),
        sa.Column("behavioural_reference", sa.String(), nullable=True),
        sa.Column("assessment_result", sa.String(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="alpha_discovery",
    )
    op.create_index(
        "ix_alpha_assessments_alpha_candidate_id",
        "alpha_assessments",
        ["alpha_candidate_id"],
        schema="alpha_discovery",
    )

    op.execute(f"GRANT USAGE ON SCHEMA alpha_discovery TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA alpha_discovery TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA alpha_discovery GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA alpha_discovery TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA alpha_discovery GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("alpha_assessments", schema="alpha_discovery")
    op.drop_table("alpha_evidence", schema="alpha_discovery")
    op.drop_table("alpha_candidate_events", schema="alpha_discovery")
    op.drop_table("alpha_candidates", schema="alpha_discovery")
    op.execute(f"REVOKE ALL ON SCHEMA alpha_discovery FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS alpha_discovery CASCADE")
