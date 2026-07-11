"""SQLAlchemy models for the `intelligence` schema (docs/03 §3; DOC-17;
DOC-18; Milestone 3). Append-only throughout, like every other schema in
this project: the `aurum_intelligence` Postgres role has INSERT/SELECT
only, no UPDATE/DELETE (docs/02 P-06/P-10) — a feature recomputation or
regime-config change is always a new version's rows, never a mutation of
existing ones.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import ARRAY, BigInteger, DateTime, SmallInteger, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `intelligence` schema only (see
    `aurum_core.registry.models.Base` for why this isn't shared)."""


class FeatureDefinition(Base):
    """The authoritative feature registry entry (DOC-18 §5). Keyed by a
    surrogate `id`; the natural key is `(feature_id, version)` — a
    feature_id is stable forever, but each semantic change to
    description/inputs/parameters gets a new version row (append-only,
    DOC-18 §6), never an edit of the old one.
    """

    __tablename__ = "feature_definitions"
    __table_args__ = {"schema": "intelligence"}  # noqa: RUF012

    id: Mapped[str] = mapped_column(String, primary_key=True)
    feature_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    purpose: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    inputs: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    output_type: Mapped[str] = mapped_column(String, nullable=False)
    units: Mapped[str] = mapped_column(String, nullable=False)
    parameters: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    config_owner: Mapped[str] = mapped_column(String, nullable=False)
    research_status: Mapped[str] = mapped_column(String, nullable=False)
    epistemic_tier: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class FeatureValueRow(Base):
    """One feature's computed value at one evaluation instant (L3, DOC-18
    §7-§8). Exactly one of `value_mantissa`/`value_scale`, `value_int`,
    `value_str` is populated, matching `output_type`; all three are
    `None` when `status != "OK"` (FE-P12 — no invented value)."""

    __tablename__ = "feature_values"
    __table_args__ = {"schema": "intelligence"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    feature_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    definition_version: Mapped[str] = mapped_column(String, nullable=False)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    evaluation_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    value_mantissa: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    value_scale: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    value_int: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    value_str: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False)
    source_candle_ids: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    engine_version: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class FeatureVectorRow(Base):
    """The assembled, ordered, content-hashed feature vector (L3, DOC-18
    §8). `feature_value_ids` is the lineage pointer to the exact
    `feature_values` rows this vector's entries came from, in canonical
    order."""

    __tablename__ = "feature_vectors"
    __table_args__ = {"schema": "intelligence"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    feature_vector_ref: Mapped[str] = mapped_column(
        String, nullable=False, unique=True, index=True
    )
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    evaluation_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    vector_schema_version: Mapped[str] = mapped_column(String, nullable=False)
    content_hash: Mapped[str] = mapped_column(String, nullable=False)
    feature_value_ids: Mapped[list[int]] = mapped_column(
        ARRAY(BigInteger), nullable=False
    )
    source_candle_ids: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    dataset_versions: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RegimeRecordRow(Base):
    """The full regime classification record (L3, DOC-17 §8; ADR-0011).
    `classification_ref` (not `correlation_id`) is this engine's own
    internal audit identifier, deterministically constructed (ADR-0011),
    unique per classification.
    """

    __tablename__ = "regime_records"
    __table_args__ = {"schema": "intelligence"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    classification_ref: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    regime: Mapped[str] = mapped_column(String, nullable=False)
    taxonomy_version: Mapped[str] = mapped_column(String, nullable=False)
    engine_version: Mapped[str] = mapped_column(String, nullable=False)
    config_version: Mapped[str] = mapped_column(String, nullable=False)
    feature_vector_schema_version: Mapped[str] = mapped_column(String, nullable=False)
    evaluation_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    feature_vector_ref: Mapped[str] = mapped_column(String, nullable=False)
    condition_trace: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    scores: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    previous_regime: Mapped[str | None] = mapped_column(String, nullable=True)
    dwell_count: Mapped[int] = mapped_column(nullable=False)
    from_regime: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
