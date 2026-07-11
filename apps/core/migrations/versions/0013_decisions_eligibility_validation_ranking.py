"""decisions.eligibility_results / validation_results / ranking_results
(Milestone 5's Strategy Eligibility Engine, Candidate Validation, and
Opportunity Ranking Engine). Same schema/role as 0010; only adds tables.

Revision ID: 0013
Revises: 0012
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_pipeline"


def upgrade() -> None:
    op.create_table(
        "eligibility_results",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("reason_codes", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decisions",
    )
    op.create_index(
        "ix_eligibility_results_correlation_id",
        "eligibility_results",
        ["correlation_id"],
        schema="decisions",
    )

    op.create_table(
        "validation_results",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("setup_id", sa.String(), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("reason_codes", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decisions",
    )
    op.create_index(
        "ix_validation_results_correlation_id",
        "validation_results",
        ["correlation_id"],
        schema="decisions",
    )
    op.create_index(
        "ix_validation_results_setup_id",
        "validation_results",
        ["setup_id"],
        schema="decisions",
    )

    op.create_table(
        "ranking_results",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("setup_id", sa.String(), nullable=False),
        sa.Column("strategy_id", sa.String(), nullable=False),
        sa.Column("strategy_version", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=True),
        sa.Column("reason_codes", sa.ARRAY(sa.String()), nullable=False),
        sa.Column("ranking_policy_version", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="decisions",
    )
    op.create_index(
        "ix_ranking_results_correlation_id",
        "ranking_results",
        ["correlation_id"],
        schema="decisions",
    )
    op.create_index(
        "ix_ranking_results_setup_id",
        "ranking_results",
        ["setup_id"],
        schema="decisions",
    )

    op.execute(f"GRANT SELECT, INSERT ON decisions.eligibility_results TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON decisions.validation_results TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON decisions.ranking_results TO {_ROLE}")
    op.execute(f"GRANT USAGE ON decisions.eligibility_results_id_seq TO {_ROLE}")
    op.execute(f"GRANT USAGE ON decisions.validation_results_id_seq TO {_ROLE}")
    op.execute(f"GRANT USAGE ON decisions.ranking_results_id_seq TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("ranking_results", schema="decisions")
    op.drop_table("validation_results", schema="decisions")
    op.drop_table("eligibility_results", schema="decisions")
