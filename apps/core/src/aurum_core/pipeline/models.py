"""SQLAlchemy models for the `decisions` schema, owned by `pipeline`
alone (docs/03 §3 note: "Sole owner of `decisions`; `signals` does not
write here" — ADR-0006).

Append-only: the `aurum_pipeline` Postgres role has INSERT/SELECT only.
`veto decision records` (docs/03 §3) and `setup candidates` are not
modelled yet — risk and strategies do not exist (excluded from this
milestone). Only `no_trade_records` and `fingerprints` are real for a
walking skeleton with zero enabled strategies.
"""

from datetime import datetime

from sqlalchemy import ARRAY, DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `decisions` schema only (see
    `aurum_core.registry.models.Base` for why this isn't shared)."""


class NoTradeRecordRow(Base):
    __tablename__ = "no_trade_records"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    record_id: Mapped[str] = mapped_column(String, primary_key=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reason_codes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class FingerprintRow(Base):
    __tablename__ = "fingerprints"
    __table_args__ = {"schema": "decisions"}  # noqa: RUF012

    correlation_id: Mapped[str] = mapped_column(String, primary_key=True)
    clock_mode: Mapped[str] = mapped_column(String, nullable=False)
    evaluation_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    source_candle_ids: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    configuration_version: Mapped[str] = mapped_column(String, nullable=False)
    dataset_versions: Mapped[str] = mapped_column(String, nullable=False)
    application_commit_hash: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str | None] = mapped_column(String, nullable=True)
    risk_profile_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_definition_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    feature_engine_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_schema_version: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_vector_schema_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    feature_configuration_version: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    news_calendar_version: Mapped[str | None] = mapped_column(String, nullable=True)
    rng_seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
