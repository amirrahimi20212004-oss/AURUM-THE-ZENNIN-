"""registry.parameters / parameter_versions (ADR-0012, implements
ADR-0005) + dataset_snapshot_manifests extension (docs/04 §6 full field
list; Milestone 3). Same schema/role as 0001; only adds tables/columns.

Revision ID: 0006
Revises: 0005
Create Date: 2026-07-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

_ROLE = "aurum_registry"


def upgrade() -> None:
    op.create_table(
        "parameters",
        sa.Column("parameter_id", sa.String(), primary_key=True),
        sa.Column("display_alias", sa.String(), nullable=False),
        sa.Column("owner_module", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("unit", sa.String(), nullable=False),
        sa.Column("allowed_min_mantissa", sa.BigInteger(), nullable=True),
        sa.Column("allowed_min_scale", sa.SmallInteger(), nullable=True),
        sa.Column("allowed_max_mantissa", sa.BigInteger(), nullable=True),
        sa.Column("allowed_max_scale", sa.SmallInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="registry",
    )

    op.create_table(
        "parameter_versions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("parameter_id", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=False),
        sa.Column("value_mantissa", sa.BigInteger(), nullable=False),
        sa.Column("value_scale", sa.SmallInteger(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema="registry",
    )
    op.create_index(
        "ix_parameter_versions_parameter_id",
        "parameter_versions",
        ["parameter_id"],
        schema="registry",
    )
    op.create_unique_constraint(
        "uq_parameter_versions_parameter_id_version",
        "parameter_versions",
        ["parameter_id", "version"],
        schema="registry",
    )

    op.add_column(
        "dataset_snapshot_manifests",
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
        schema="registry",
    )
    op.add_column(
        "dataset_snapshot_manifests",
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
        schema="registry",
    )
    op.add_column(
        "dataset_snapshot_manifests",
        sa.Column("candle_build_version", sa.String(), nullable=True),
        schema="registry",
    )
    op.add_column(
        "dataset_snapshot_manifests",
        sa.Column("normalisation_version", sa.String(), nullable=True),
        schema="registry",
    )
    op.add_column(
        "dataset_snapshot_manifests",
        sa.Column("feature_vector_schema_version", sa.String(), nullable=True),
        schema="registry",
    )
    op.add_column(
        "dataset_snapshot_manifests",
        sa.Column("holdout_start", sa.DateTime(timezone=True), nullable=True),
        schema="registry",
    )

    # Same insert-only grant pattern as 0004's transformation_versions —
    # the role already has SELECT/INSERT on "ALL TABLES IN SCHEMA
    # registry" via 0001's ALTER DEFAULT PRIVILEGES, repeated explicitly
    # here for auditability of these specific tables/columns.
    op.execute(f"GRANT SELECT, INSERT ON registry.parameters TO {_ROLE}")
    op.execute(f"GRANT SELECT, INSERT ON registry.parameter_versions TO {_ROLE}")


def downgrade() -> None:
    op.drop_column("dataset_snapshot_manifests", "holdout_start", schema="registry")
    op.drop_column(
        "dataset_snapshot_manifests", "feature_vector_schema_version", schema="registry"
    )
    op.drop_column(
        "dataset_snapshot_manifests", "normalisation_version", schema="registry"
    )
    op.drop_column(
        "dataset_snapshot_manifests", "candle_build_version", schema="registry"
    )
    op.drop_column("dataset_snapshot_manifests", "end_time", schema="registry")
    op.drop_column("dataset_snapshot_manifests", "start_time", schema="registry")
    op.drop_constraint(
        "uq_parameter_versions_parameter_id_version",
        "parameter_versions",
        schema="registry",
        type_="unique",
    )
    op.drop_table("parameter_versions", schema="registry")
    op.drop_table("parameters", schema="registry")
