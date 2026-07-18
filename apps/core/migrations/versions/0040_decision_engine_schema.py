"""decision_engine schema, role, and tables (docs/03 §3; ADR-0040;
Milestone 38). Append-only -- `aurum_decision_engine` gets SELECT/INSERT
only, no UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0040
Revises: 0039
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0040"
down_revision: str | None = "0039"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_decision_engine"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS decision_engine")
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
        "decisions",
        sa.Column("decision_id", sa.String(), primary_key=True),
        sa.Column("decision_name", sa.String(), nullable=False),
        sa.Column("decision_type", sa.String(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("overall_confidence", sa.Numeric(), nullable=False),
        sa.Column("evidence_grade", sa.String(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="decision_engine",
    )
    op.create_index(
        "ix_decisions_decision_type",
        "decisions",
        ["decision_type"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decisions_priority", "decisions", ["priority"], schema="decision_engine"
    )

    op.create_table(
        "decision_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("decision_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_events_decision_id",
        "decision_events",
        ["decision_id"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_events_kind", "decision_events", ["kind"], schema="decision_engine"
    )

    op.create_table(
        "decision_evidence",
        sa.Column("evidence_id", sa.String(), primary_key=True),
        sa.Column("decision_id", sa.String(), nullable=False),
        sa.Column("source_module", sa.String(), nullable=False),
        sa.Column("source_reference", sa.String(), nullable=False),
        sa.Column("evidence_type", sa.String(), nullable=False),
        sa.Column("weight", sa.Numeric(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_evidence_decision_id",
        "decision_evidence",
        ["decision_id"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_evidence_source_module",
        "decision_evidence",
        ["source_module"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_evidence_evidence_type",
        "decision_evidence",
        ["evidence_type"],
        schema="decision_engine",
    )

    op.create_table(
        "decision_recommendations",
        sa.Column("recommendation_id", sa.String(), primary_key=True),
        sa.Column("decision_id", sa.String(), nullable=False),
        sa.Column("portfolio_id", sa.String(), nullable=True),
        sa.Column("alpha_candidate_id", sa.String(), nullable=True),
        sa.Column("strategy_id", sa.String(), nullable=True),
        sa.Column("recommendation", sa.String(), nullable=False),
        sa.Column("suggested_allocation", sa.Numeric(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_recommendations_decision_id",
        "decision_recommendations",
        ["decision_id"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_recommendations_portfolio_id",
        "decision_recommendations",
        ["portfolio_id"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_recommendations_alpha_candidate_id",
        "decision_recommendations",
        ["alpha_candidate_id"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_recommendations_strategy_id",
        "decision_recommendations",
        ["strategy_id"],
        schema="decision_engine",
    )
    op.create_index(
        "ix_decision_recommendations_recommendation",
        "decision_recommendations",
        ["recommendation"],
        schema="decision_engine",
    )

    op.execute(f"GRANT USAGE ON SCHEMA decision_engine TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA decision_engine TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA decision_engine GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA decision_engine TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA decision_engine GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("decision_recommendations", schema="decision_engine")
    op.drop_table("decision_evidence", schema="decision_engine")
    op.drop_table("decision_events", schema="decision_engine")
    op.drop_table("decisions", schema="decision_engine")
    op.execute(f"REVOKE ALL ON SCHEMA decision_engine FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS decision_engine CASCADE")
