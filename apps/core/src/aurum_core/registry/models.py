"""SQLAlchemy models for the `registry` schema (docs/03 §3, §9; docs/02 P-06).

Insert-only: the `aurum_registry` Postgres role granted by the Alembic
migration has INSERT/SELECT only, no UPDATE/DELETE — enforced at the
database level, not just by convention (T-SCHEMA).

Two tables only, deliberately minimal for Milestone 1: `registry` is
documented to eventually hold strategy/config/risk-profile/feature/
prompt versions and dataset snapshot manifests (docs/03 §9), but with no
strategies, risk engine, feature engine, or AI gateway implemented yet
(all excluded from this milestone's scope), there is nothing real to
version in those categories. `configuration_versions` and
`dataset_snapshot_manifests` are the two categories that genuinely apply
to a fixture-driven walking skeleton — adding empty tables for the rest
now would be exactly the "no placeholder" this project forbids.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `registry` schema only.

    Not shared with `audit`/`pipeline`'s own Base classes: `common` must
    stay stdlib-only (docs/03 §4), so there is no shared cross-schema
    SQLAlchemy base to import — each schema-owning module declares its
    own, which also structurally prevents an accidental cross-schema
    foreign key via a shared metadata object.
    """


class ConfigurationVersion(Base):
    """An immutable, named configuration snapshot (docs/03 §9).

    Milestone 1 seeds exactly one row: the empty Phase-1 pipeline
    configuration (zero strategies enabled) that every fixture-driven
    run's fingerprint references.
    """

    __tablename__ = "configuration_versions"
    __table_args__ = {"schema": "registry"}  # noqa: RUF012

    version: Mapped[str] = mapped_column(String, primary_key=True)
    description: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class TransformationVersion(Base):
    """An immutable, named transformation version (docs/04 §7: "Every
    transformation (normaliser, candle builder, each feature/indicator,
    regime classifier, blackout derivation) has an explicit version
    registered in `registry` and stamped on every row it produces.").

    Added Milestone 2 for `marketdata`'s normaliser and candle builder —
    the first two real transformations to register here (feature/regime
    transformations remain later-phase, out of this milestone's scope).
    Insert-only, keyed by `(module, transformation_name, version)` so a
    given version string is only ever registered once, with a stable
    surrogate id for foreign-key-style references from other tables.
    """

    __tablename__ = "transformation_versions"
    __table_args__ = {"schema": "registry"}  # noqa: RUF012

    id: Mapped[str] = mapped_column(String, primary_key=True)
    module: Mapped[str] = mapped_column(String, nullable=False)
    transformation_name: Mapped[str] = mapped_column(String, nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DatasetSnapshotManifest(Base):
    """An immutable snapshot manifest (docs/04 §6): "Research never runs
    against 'the live tables now'." Milestone 1 seeds one manifest for
    the checked-in fixture candle dataset (apps/core/tests/support/
    fixtures/), giving the fingerprint's `dataset_versions` field a real,
    non-fake reference rather than a null or invented value.
    """

    __tablename__ = "dataset_snapshot_manifests"
    __table_args__ = {"schema": "registry"}  # noqa: RUF012

    manifest_id: Mapped[str] = mapped_column(String, primary_key=True)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    content_hash: Mapped[str] = mapped_column(String, nullable=False)
    row_count: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_by: Mapped[str] = mapped_column(String, nullable=False)
