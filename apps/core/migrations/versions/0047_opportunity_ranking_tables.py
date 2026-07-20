"""opportunity-ranking tables within the *existing* `research` schema
(docs/03 §3; ADR-0047; Milestone 45). No new bounded context -- same
schema `research`, same role `aurum_research` (already SELECT/INSERT-
only via migration `0008`'s own default-privilege grant; this migration
adds explicit grants for the new tables defensively, mirroring every
prior migration's own convention). A second `research` subpackage
alongside `edge_lifecycle` (migration `0046`).

Revision ID: 0047
Revises: 0046
Create Date: 2026-07-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0047"
down_revision: str | None = "0046"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_research"


def upgrade() -> None:
    op.create_table(
        "opportunities",
        sa.Column("opportunity_id", sa.String(), primary_key=True),
        sa.Column("edge_id", sa.String(), nullable=False),
        sa.Column("regime_context", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_opportunities_edge_id", "opportunities", ["edge_id"], schema="research"
    )

    op.create_table(
        "opportunity_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("opportunity_id", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_opportunity_events_opportunity_id",
        "opportunity_events",
        ["opportunity_id"],
        schema="research",
    )
    op.create_index(
        "ix_opportunity_events_kind",
        "opportunity_events",
        ["kind"],
        schema="research",
    )

    op.create_table(
        "opportunity_scores",
        sa.Column("opportunity_score_id", sa.String(), primary_key=True),
        sa.Column("opportunity_id", sa.String(), nullable=False),
        sa.Column("components", JSONB(), nullable=False),
        sa.Column("weights", JSONB(), nullable=False),
        sa.Column("overall_score", sa.Numeric(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_opportunity_scores_opportunity_id",
        "opportunity_scores",
        ["opportunity_id"],
        schema="research",
    )

    op.create_table(
        "opportunity_rankings",
        sa.Column("opportunity_ranking_id", sa.String(), primary_key=True),
        sa.Column("opportunity_id", sa.String(), nullable=False),
        sa.Column("edge_id", sa.String(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("overall_score", sa.Numeric(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("ranking_version", sa.Integer(), nullable=False),
        sa.Column("evaluation_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_opportunity_rankings_opportunity_id",
        "opportunity_rankings",
        ["opportunity_id"],
        schema="research",
    )
    op.create_index(
        "ix_opportunity_rankings_edge_id",
        "opportunity_rankings",
        ["edge_id"],
        schema="research",
    )
    op.create_index(
        "ix_opportunity_rankings_ranking_version",
        "opportunity_rankings",
        ["ranking_version"],
        schema="research",
    )

    op.create_table(
        "opportunity_ranking_history",
        sa.Column("opportunity_ranking_history_id", sa.String(), primary_key=True),
        sa.Column("opportunity_id", sa.String(), nullable=False),
        sa.Column("previous_opportunity_ranking_id", sa.String(), nullable=False),
        sa.Column("new_opportunity_ranking_id", sa.String(), nullable=False),
        sa.Column("previous_rank", sa.Integer(), nullable=False),
        sa.Column("new_rank", sa.Integer(), nullable=False),
        sa.Column("previous_overall_score", sa.Numeric(), nullable=False),
        sa.Column("new_overall_score", sa.Numeric(), nullable=False),
        sa.Column("new_ranking_version", sa.Integer(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        schema="research",
    )
    op.create_index(
        "ix_opportunity_ranking_history_opportunity_id",
        "opportunity_ranking_history",
        ["opportunity_id"],
        schema="research",
    )
    op.create_index(
        "ix_opportunity_ranking_history_new_ranking_version",
        "opportunity_ranking_history",
        ["new_ranking_version"],
        schema="research",
    )

    op.execute(f"GRANT SELECT, INSERT ON research.opportunities TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.opportunity_events TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.opportunity_scores TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON research.opportunity_rankings TO {_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT ON research.opportunity_ranking_history TO {_ROLE}"
    )


def downgrade() -> None:
    op.drop_table("opportunity_ranking_history", schema="research")
    op.drop_table("opportunity_rankings", schema="research")
    op.drop_table("opportunity_scores", schema="research")
    op.drop_table("opportunity_events", schema="research")
    op.drop_table("opportunities", schema="research")
