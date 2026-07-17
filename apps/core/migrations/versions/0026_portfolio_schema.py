"""portfolio schema, role, and tables (docs/03 §3; ADR-0026; Milestone
24). Append-only -- `aurum_portfolio` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0026
Revises: 0025
Create Date: 2026-07-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0026"
down_revision: str | None = "0025"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_portfolio"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS portfolio")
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

    # Immutable strategy registrations -- never edited or overwritten.
    # `status` is deliberately NOT a column here (mirrors
    # `discovery.research_units`' own "status is never a mutable column"
    # discipline) -- it is derived from the latest matching row in
    # `portfolio_events`.
    op.create_table(
        "portfolio_registrations",
        sa.Column("strategy_id", sa.String(), primary_key=True),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("instrument", sa.String(), nullable=False),
        sa.Column("asset_class", sa.String(), nullable=False),
        sa.Column("registered_by", sa.String(), nullable=False),
        sa.Column("source_champion_id", sa.String(), nullable=True),
        sa.Column("source_research_unit_id", sa.String(), nullable=True),
        schema="portfolio",
    )

    # Generic, append-only, kind-discriminated audit trail: retirement,
    # allocation computations, dynamic-trigger firings, correlation/
    # concentration/health/stress-test reports all live here -- mirrors
    # discovery_events/challenger_events exactly.
    op.create_table(
        "portfolio_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("subject_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_portfolio_events_subject_id",
        "portfolio_events",
        ["subject_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_portfolio_events_kind", "portfolio_events", ["kind"], schema="portfolio"
    )

    op.execute(f"GRANT USAGE ON SCHEMA portfolio TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA portfolio TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA portfolio GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA portfolio TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA portfolio GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("portfolio_events", schema="portfolio")
    op.drop_table("portfolio_registrations", schema="portfolio")
    op.execute(f"REVOKE ALL ON SCHEMA portfolio FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS portfolio CASCADE")
