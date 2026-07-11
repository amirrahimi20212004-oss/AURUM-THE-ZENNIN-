"""Persistence tests for `intelligence.regime` (DOC-17 §6, §9, §11):
append-only idempotency and proof that no persisted `RegimeRecord` can
ever carry an active (non-`"uncertain"`) classification while B-06
remains open. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime

from aurum_contracts import (
    CandleId,
    DecimalValue,
    FeatureId,
    FeatureValueEntry,
    FeatureVector,
)
from sqlalchemy import select

from aurum_core.intelligence.db import session_scope
from aurum_core.intelligence.models import RegimeRecordRow
from aurum_core.intelligence.regime import (
    RegimeEngine,
    get_latest_regime_record,
    persist_regime_record,
)


def _feature_vector(instrument: str, evaluation_time: datetime) -> FeatureVector:
    return FeatureVector(
        instrument=instrument,
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v1",
        entries=(
            FeatureValueEntry(
                feature_id=FeatureId("candle_return"),
                definition_version="v1",
                value=DecimalValue.from_str("0"),
                status="OK",
            ),
        ),
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )


def test_persist_regime_record_is_idempotent_on_classification_ref() -> None:
    instrument = "XAU/USD-REGIME-IDEMPOTENT-TEST"
    evaluation_time = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
    record = RegimeEngine().classify(
        feature_vector=_feature_vector(instrument, evaluation_time),
        previous_regime_record=None,
    )

    first_id = persist_regime_record(record=record, instrument=instrument)
    second_id = persist_regime_record(record=record, instrument=instrument)
    assert first_id == second_id

    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeRecordRow).where(RegimeRecordRow.instrument == instrument)
            )
            .scalars()
            .all()
        )
    assert len(rows) == 1


def test_get_latest_regime_record_returns_none_before_any_classification() -> None:
    instrument = "XAU/USD-REGIME-NONE-TEST"
    result = get_latest_regime_record(
        instrument=instrument, evaluation_time=datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
    )
    assert result is None


def test_get_latest_regime_record_round_trips_and_feeds_next_classification() -> None:
    instrument = "XAU/USD-REGIME-ROUNDTRIP-TEST"
    t1 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
    t2 = datetime(2026, 1, 5, 12, 5, tzinfo=UTC)
    engine = RegimeEngine()

    record1 = engine.classify(
        feature_vector=_feature_vector(instrument, t1), previous_regime_record=None
    )
    persist_regime_record(record=record1, instrument=instrument)

    previous = get_latest_regime_record(instrument=instrument, evaluation_time=t2)
    assert previous is not None
    assert previous.regime == "uncertain"
    assert previous.dwell_count == 0

    record2 = engine.classify(
        feature_vector=_feature_vector(instrument, t2), previous_regime_record=previous
    )
    assert record2.dwell_count == 1  # previous was uncertain, dwell accumulates


def test_no_persisted_regime_record_is_ever_non_uncertain() -> None:
    """DOC-17 §11's T-PROP requirement made concrete against real
    storage: run many classifications across a range of previous states
    and prove every single persisted row is `"uncertain"` — there is no
    way, today, for an active Tier-A/Tier-B classification to reach the
    database."""
    instrument = "XAU/USD-REGIME-NEVER-ACTIVE-TEST"
    engine = RegimeEngine()
    previous = None
    for minute in range(0, 50, 5):
        evaluation_time = datetime(2026, 1, 5, 13, minute, tzinfo=UTC)
        record = engine.classify(
            feature_vector=_feature_vector(instrument, evaluation_time),
            previous_regime_record=previous,
        )
        persist_regime_record(record=record, instrument=instrument)
        previous = record

    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeRecordRow).where(RegimeRecordRow.instrument == instrument)
            )
            .scalars()
            .all()
        )
    assert len(rows) == 10
    assert all(row.regime == "uncertain" for row in rows)
