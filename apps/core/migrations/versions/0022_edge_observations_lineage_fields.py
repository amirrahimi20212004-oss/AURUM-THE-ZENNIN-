"""edge_observations lineage/reference columns (Milestone 17; docs/31
§3 amendment). Additive only -- same schema/role/grants as 0021.
`source_reference` gains a unique constraint (structural idempotency
backstop for `edge.ingestion`); `execution_fingerprint` is added as a
nullable-unique column (Postgres permits any number of NULLs under a
UNIQUE constraint).

Revision ID: 0022
Revises: 0021
Create Date: 2026-07-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_NEW_COLUMNS: tuple[tuple[str, sa.types.TypeEngine[object]], ...] = (
    ("strategy_version", sa.String()),
    ("hypothesis_id", sa.String()),
    ("experiment_id", sa.String()),
    ("family_id", sa.String()),
    ("validation_report_id", sa.String()),
    ("promotion_state", sa.String()),
    ("challenger_id", sa.String()),
    ("feature_engine_version", sa.String()),
    ("feature_vector_schema_version", sa.String()),
    ("regime_taxonomy_version", sa.String()),
    ("regime_engine_version", sa.String()),
    ("regime_record_ref", sa.String()),
    ("dataset_manifest_id", sa.String()),
    ("random_seed", sa.Integer()),
    ("replay_fingerprint", sa.String()),
)


def upgrade() -> None:
    for name, column_type in _NEW_COLUMNS:
        op.add_column(
            "edge_observations",
            sa.Column(name, column_type, nullable=True),
            schema="edge",
        )
    op.add_column(
        "edge_observations",
        sa.Column("execution_fingerprint", sa.String(), nullable=True, unique=True),
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_experiment_id",
        "edge_observations",
        ["experiment_id"],
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_family_id",
        "edge_observations",
        ["family_id"],
        schema="edge",
    )
    op.create_index(
        "ix_edge_observations_challenger_id",
        "edge_observations",
        ["challenger_id"],
        schema="edge",
    )
    # 0021 created a plain (non-unique) index on source_reference; a
    # unique constraint creates its own unique index, so the old
    # non-unique one is now redundant and is dropped rather than left
    # alongside a second index over the identical column.
    op.drop_index(
        "ix_edge_observations_source_reference", "edge_observations", schema="edge"
    )
    op.create_unique_constraint(
        "uq_edge_observations_source_reference",
        "edge_observations",
        ["source_reference"],
        schema="edge",
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_edge_observations_source_reference",
        "edge_observations",
        schema="edge",
        type_="unique",
    )
    op.create_index(
        "ix_edge_observations_source_reference",
        "edge_observations",
        ["source_reference"],
        schema="edge",
    )
    op.drop_index(
        "ix_edge_observations_challenger_id", "edge_observations", schema="edge"
    )
    op.drop_index("ix_edge_observations_family_id", "edge_observations", schema="edge")
    op.drop_index(
        "ix_edge_observations_experiment_id", "edge_observations", schema="edge"
    )
    op.drop_column("edge_observations", "execution_fingerprint", schema="edge")
    for name, _ in reversed(_NEW_COLUMNS):
        op.drop_column("edge_observations", name, schema="edge")
