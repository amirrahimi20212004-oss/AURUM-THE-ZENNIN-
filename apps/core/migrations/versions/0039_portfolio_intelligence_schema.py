"""portfolio_intelligence schema, role, and tables (docs/03 §3;
ADR-0039; Milestone 37). Append-only --
`aurum_portfolio_intelligence` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10).

Revision ID: 0039
Revises: 0038
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0039"
down_revision: str | None = "0038"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_portfolio_intelligence"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS portfolio_intelligence")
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
        "portfolios",
        sa.Column("portfolio_id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("base_currency", sa.String(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio_intelligence",
    )

    op.create_table(
        "portfolio_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("portfolio_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio_intelligence",
    )
    op.create_index(
        "ix_portfolio_events_portfolio_id",
        "portfolio_events",
        ["portfolio_id"],
        schema="portfolio_intelligence",
    )
    op.create_index(
        "ix_portfolio_events_kind",
        "portfolio_events",
        ["kind"],
        schema="portfolio_intelligence",
    )

    op.create_table(
        "portfolio_positions",
        sa.Column("position_id", sa.String(), primary_key=True),
        sa.Column("portfolio_id", sa.String(), nullable=False),
        sa.Column("asset_symbol", sa.String(), nullable=False),
        sa.Column("position_direction", sa.String(), nullable=False),
        sa.Column("allocation_percentage", sa.Numeric(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio_intelligence",
    )
    op.create_index(
        "ix_portfolio_positions_portfolio_id",
        "portfolio_positions",
        ["portfolio_id"],
        schema="portfolio_intelligence",
    )
    op.create_index(
        "ix_portfolio_positions_asset_symbol",
        "portfolio_positions",
        ["asset_symbol"],
        schema="portfolio_intelligence",
    )

    op.create_table(
        "portfolio_recommendations",
        sa.Column("recommendation_id", sa.String(), primary_key=True),
        sa.Column("portfolio_id", sa.String(), nullable=False),
        sa.Column("alpha_candidate_id", sa.String(), nullable=True),
        sa.Column("strategy_id", sa.String(), nullable=True),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("recommendation_type", sa.String(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio_intelligence",
    )
    op.create_index(
        "ix_portfolio_recommendations_portfolio_id",
        "portfolio_recommendations",
        ["portfolio_id"],
        schema="portfolio_intelligence",
    )
    op.create_index(
        "ix_portfolio_recommendations_alpha_candidate_id",
        "portfolio_recommendations",
        ["alpha_candidate_id"],
        schema="portfolio_intelligence",
    )
    op.create_index(
        "ix_portfolio_recommendations_strategy_id",
        "portfolio_recommendations",
        ["strategy_id"],
        schema="portfolio_intelligence",
    )

    op.execute(f"GRANT USAGE ON SCHEMA portfolio_intelligence TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA portfolio_intelligence TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA portfolio_intelligence GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(
        f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA portfolio_intelligence TO {_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA portfolio_intelligence GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("portfolio_recommendations", schema="portfolio_intelligence")
    op.drop_table("portfolio_positions", schema="portfolio_intelligence")
    op.drop_table("portfolio_events", schema="portfolio_intelligence")
    op.drop_table("portfolios", schema="portfolio_intelligence")
    op.execute(f"REVOKE ALL ON SCHEMA portfolio_intelligence FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS portfolio_intelligence CASCADE")
