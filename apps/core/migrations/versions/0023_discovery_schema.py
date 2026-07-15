"""discovery schema, role, and tables (docs/03 §3; ADR-0021; Milestone
20). Append-only -- `aurum_discovery` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10).

Revision ID: 0023
Revises: 0022
Create Date: 2026-07-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_discovery"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS discovery")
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

    # Immutable research-unit definitions -- never edited or overwritten.
    # `promotion_status` and `evidence_grade` are deliberately NOT columns
    # here (mirrors `challenger.champions`/`challengers`' own "status is
    # never a mutable column" discipline) -- both are derived from the
    # latest matching row in `discovery_events`.
    op.create_table(
        "research_units",
        sa.Column("unit_id", sa.String(), primary_key=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("creator", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hypothesis_type", sa.String(), nullable=False),
        sa.Column("expected_behaviour", sa.String(), nullable=False),
        sa.Column("required_features", JSONB(), nullable=False),
        sa.Column("target_instrument_class", sa.String(), nullable=False),
        sa.Column("supported_timeframes", JSONB(), nullable=False),
        sa.Column("required_market_regime", sa.String(), nullable=True),
        sa.Column("expected_holding_horizon", sa.String(), nullable=False),
        sa.Column("reproducibility_fingerprint", sa.String(), nullable=False),
        schema="discovery",
    )
    op.create_index(
        "ix_discovery_research_units_hypothesis_type",
        "research_units",
        ["hypothesis_type"],
        schema="discovery",
    )
    op.create_index(
        "ix_discovery_research_units_target_instrument_class",
        "research_units",
        ["target_instrument_class"],
        schema="discovery",
    )

    # Generic, append-only, kind-discriminated audit trail: lifecycle
    # transitions, promotion recommendations, and evidence-report
    # snapshots all live here -- mirrors challenger_events/shadow_events/
    # paper_events exactly.
    op.create_table(
        "discovery_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("subject_id", sa.String(), nullable=False),
        sa.Column("correlation_id", sa.String(), nullable=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="discovery",
    )
    op.create_index(
        "ix_discovery_events_subject_id",
        "discovery_events",
        ["subject_id"],
        schema="discovery",
    )
    op.create_index(
        "ix_discovery_events_kind", "discovery_events", ["kind"], schema="discovery"
    )
    op.create_index(
        "ix_discovery_events_correlation_id",
        "discovery_events",
        ["correlation_id"],
        schema="discovery",
    )

    op.execute(f"GRANT USAGE ON SCHEMA discovery TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA discovery TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA discovery GRANT SELECT, INSERT ON TABLES TO {_ROLE}"
    )
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA discovery TO {_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA discovery GRANT USAGE ON SEQUENCES TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("discovery_events", schema="discovery")
    op.drop_table("research_units", schema="discovery")
    op.execute(f"REVOKE ALL ON SCHEMA discovery FROM {_ROLE}")
    op.execute(f"DROP ROLE IF EXISTS {_ROLE}")
    op.execute("DROP SCHEMA IF EXISTS discovery CASCADE")
