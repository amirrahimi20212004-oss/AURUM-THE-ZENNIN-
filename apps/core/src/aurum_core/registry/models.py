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

from sqlalchemy import ARRAY, BigInteger, DateTime, String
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


class Parameter(Base):
    """A parameter's stable catalogue entry (ADR-0012, implementing
    ADR-0005): the unified FP-xx registry DOC-14 (bare names), DOC-17
    (RP-xx), and DOC-18 (FP-xx) all resolve into. `display_alias` carries
    the document-local mnemonic (`"k"`, `"RP-06"`, `"atr_period"`) for
    human cross-referencing — it is a label, never the identity;
    `parameter_id` (e.g. `"FP-0001"`) is what any recorded decision,
    feature definition, or regime config actually binds to. Allowed
    min/max are stored the same exact way any computed value is
    (mantissa+scale, ADR-0010) — a pure integer count is simply scale=0.
    """

    __tablename__ = "parameters"
    __table_args__ = {"schema": "registry"}  # noqa: RUF012

    parameter_id: Mapped[str] = mapped_column(String, primary_key=True)
    display_alias: Mapped[str] = mapped_column(String, nullable=False)
    owner_module: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    unit: Mapped[str] = mapped_column(String, nullable=False)
    allowed_min_mantissa: Mapped[int | None] = mapped_column(nullable=True)
    allowed_min_scale: Mapped[int | None] = mapped_column(nullable=True)
    allowed_max_mantissa: Mapped[int | None] = mapped_column(nullable=True)
    allowed_max_scale: Mapped[int | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ParameterVersion(Base):
    """A parameter's versioned *value* (ADR-0012). Insert-only: changing
    a parameter's value is a new version row, never an update — a
    recorded decision's fingerprint continues to resolve to the exact
    version it read (docs/04 §8), the same corrections discipline every
    other registry artifact follows.
    """

    __tablename__ = "parameter_versions"
    __table_args__ = {"schema": "registry"}  # noqa: RUF012

    id: Mapped[str] = mapped_column(String, primary_key=True)
    parameter_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[str] = mapped_column(String, nullable=False)
    value_mantissa: Mapped[int] = mapped_column(nullable=False)
    value_scale: Mapped[int] = mapped_column(nullable=False)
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

    Extended Milestone 3 (docs/04 §6's full field list: "time range,
    layer versions used") for `research`'s feature/regime snapshots —
    reusing this existing table rather than creating a parallel one in
    the `research` schema, since a snapshot manifest is registry's own
    concept regardless of which module creates one. New columns are
    nullable so the Milestone 1 seed row (which predates them) remains
    valid without a backfill.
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
    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    end_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    candle_build_version: Mapped[str | None] = mapped_column(String, nullable=True)
    normalisation_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_vector_schema_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    holdout_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    """DOC-15 §5.4: the final-holdout boundary. `None` means the manifest
    has no holdout carve-out (e.g. Milestone 1's fixture manifest).
    `research.snapshots.assert_not_holdout` refuses reads at/after this
    instant outside an explicit, logged unlock."""


class StrategyRegistration(Base):
    """The Strategy Registry's immutable catalogue entry (Milestone 5) —
    docs/03 §3's "Immutable strategy... versions" extended to a
    strategy's own structural declaration: what regimes/sessions it
    supports, what it requires from Feature/Regime/News. Natural key
    `(strategy_id, version)`: a change to any structural field is always
    a new version row, never an edit of this one (P-06). Operational
    status (validation/research/health/activation) lives separately in
    `StrategyStateEvent` — those change over time without becoming a new
    version.
    """

    __tablename__ = "strategy_registrations"
    __table_args__ = {"schema": "registry"}  # noqa: RUF012

    id: Mapped[str] = mapped_column(String, primary_key=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[str] = mapped_column(String, nullable=False)
    implementation_status: Mapped[str] = mapped_column(String, nullable=False)
    supported_regimes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    prohibited_regimes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    supported_sessions: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    required_features: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    required_market_context: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False
    )
    required_news_context: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class StrategyStateEvent(Base):
    """Append-only operational-status transition log for one
    `(strategy_id, version)` — `validation_status`, `research_status`,
    `health_state`, `activation_state` all change here, never by
    mutating `StrategyRegistration` (mirrors
    `research.models.HypothesisStatusEvent`'s pattern). The *current*
    state is always "the latest event for this (strategy_id, version)"."""

    __tablename__ = "strategy_state_events"
    __table_args__ = {"schema": "registry"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[str] = mapped_column(String, nullable=False)
    validation_status: Mapped[str] = mapped_column(String, nullable=False)
    research_status: Mapped[str] = mapped_column(String, nullable=False)
    health_state: Mapped[str] = mapped_column(String, nullable=False)
    activation_state: Mapped[str] = mapped_column(String, nullable=False)
    note: Mapped[str] = mapped_column(String, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
