"""capital-allocation tables within the *existing* `portfolio` schema
(docs/03 §3; ADR-0050; Milestone 48). No new bounded context -- same
schema `portfolio`, same role `aurum_portfolio` (already SELECT/INSERT-
only via migration `0026`'s own default-privilege grant; this migration
adds explicit grants for the new tables defensively, mirroring every
prior migration's own convention). A new `portfolio` subpackage
(`capital_allocation`) alongside the existing flat `portfolio.allocation`
module (Milestone 24) -- deliberately named differently to avoid a
literal Python module collision and a genuine conceptual one (strategy-
level capital budgeting vs. opportunity-level allocation
recommendations; ADR-0050 Context).

Revision ID: 0050
Revises: 0049
Create Date: 2026-07-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0050"
down_revision: str | None = "0049"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_portfolio"


def upgrade() -> None:
    op.create_table(
        "allocation_sets",
        sa.Column("allocation_set_id", sa.String(), primary_key=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parameters_version", sa.String(), nullable=False),
        sa.Column("cash_reserve_weight", sa.Numeric(), nullable=False),
        sa.Column("total_opportunities_considered", sa.Integer(), nullable=False),
        sa.Column("total_opportunities_allocated", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_allocation_sets_version",
        "allocation_sets",
        ["version"],
        schema="portfolio",
    )

    op.create_table(
        "allocation_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_allocation_events_allocation_set_id",
        "allocation_events",
        ["allocation_set_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_allocation_events_kind", "allocation_events", ["kind"], schema="portfolio"
    )

    op.create_table(
        "allocations",
        sa.Column("allocation_id", sa.String(), primary_key=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("opportunity_id", sa.String(), nullable=False),
        sa.Column("edge_id", sa.String(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("allocation_score", sa.Numeric(), nullable=False),
        sa.Column("recommended_weight", sa.Numeric(), nullable=False),
        sa.Column("normalized_weight", sa.Numeric(), nullable=False),
        sa.Column("components", JSONB(), nullable=False),
        sa.Column("supporting_explanation_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_allocations_allocation_set_id",
        "allocations",
        ["allocation_set_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_allocations_opportunity_id",
        "allocations",
        ["opportunity_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_allocations_edge_id", "allocations", ["edge_id"], schema="portfolio"
    )

    op.create_table(
        "allocation_constraints",
        sa.Column("allocation_constraint_id", sa.String(), primary_key=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False),
        sa.Column("constraint_type", sa.String(), nullable=False),
        sa.Column("target_reference", sa.String(), nullable=False),
        sa.Column("limit_value", sa.Numeric(), nullable=False),
        sa.Column("observed_value", sa.Numeric(), nullable=False),
        sa.Column("breached", sa.Boolean(), nullable=False),
        sa.Column("action_taken", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_allocation_constraints_allocation_set_id",
        "allocation_constraints",
        ["allocation_set_id"],
        schema="portfolio",
    )
    op.create_index(
        "ix_allocation_constraints_constraint_type",
        "allocation_constraints",
        ["constraint_type"],
        schema="portfolio",
    )

    op.create_table(
        "allocation_history",
        sa.Column("allocation_history_id", sa.String(), primary_key=True),
        sa.Column("opportunity_id", sa.String(), nullable=False),
        sa.Column("previous_allocation_id", sa.String(), nullable=False),
        sa.Column("new_allocation_id", sa.String(), nullable=False),
        sa.Column("previous_weight", sa.Numeric(), nullable=False),
        sa.Column("new_weight", sa.Numeric(), nullable=False),
        sa.Column("previous_rank", sa.Integer(), nullable=False),
        sa.Column("new_rank", sa.Integer(), nullable=False),
        sa.Column("new_allocation_set_version", sa.Integer(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_allocation_history_opportunity_id",
        "allocation_history",
        ["opportunity_id"],
        schema="portfolio",
    )

    op.create_table(
        "allocation_snapshots",
        sa.Column("allocation_snapshot_id", sa.String(), primary_key=True),
        sa.Column("allocation_set_id", sa.String(), nullable=False, unique=True),
        sa.Column("total_allocated_weight", sa.Numeric(), nullable=False),
        sa.Column("cash_reserve_weight", sa.Numeric(), nullable=False),
        sa.Column("concentration_index", sa.Numeric(), nullable=False),
        sa.Column("exposure_by_asset", JSONB(), nullable=False),
        sa.Column("exposure_by_sector", JSONB(), nullable=False),
        sa.Column("exposure_by_strategy", JSONB(), nullable=False),
        sa.Column("opportunity_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="portfolio",
    )
    op.create_index(
        "ix_allocation_snapshots_allocation_set_id",
        "allocation_snapshots",
        ["allocation_set_id"],
        schema="portfolio",
    )

    op.execute(f"GRANT SELECT, INSERT ON portfolio.allocation_sets TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.allocation_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.allocations TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.allocation_constraints TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.allocation_history TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON portfolio.allocation_snapshots TO {_ROLE}")


def downgrade() -> None:
    op.drop_table("allocation_snapshots", schema="portfolio")
    op.drop_table("allocation_history", schema="portfolio")
    op.drop_table("allocation_constraints", schema="portfolio")
    op.drop_table("allocations", schema="portfolio")
    op.drop_table("allocation_events", schema="portfolio")
    op.drop_table("allocation_sets", schema="portfolio")
