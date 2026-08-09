"""Persistence tests for `intelligence.regime` (DOC-17 §6, §9, §11;
DOC-10; Milestone 9): append-only idempotency, round-tripping real
(non-`"uncertain"`) classifications through storage, and proof that
Tier B still can never reach the database even though real Tier-A
regimes now can. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_contracts import (
    TIER_B_REGIMES,
    CandleId,
    DecimalValue,
    FeatureId,
    FeatureValueEntry,
    FeatureVector,
)
from sqlalchemy import select

from aurum_core.intelligence.db import session_scope
from aurum_core.intelligence.engine import CURRENT_FEATURE_VERSIONS
from aurum_core.intelligence.models import RegimeRecordRow
from aurum_core.intelligence.regime import (
    RegimeEngine,
    get_latest_regime_record,
    get_regime_record_by_ref,
    persist_regime_record,
)


def _entry(feature_id: str, value: str) -> FeatureValueEntry:
    return FeatureValueEntry(
        feature_id=FeatureId(feature_id),
        # Read the real version rather than pinning a literal: a feature
        # version bump otherwise desynchronises silently, surfacing as
        # INSUFFICIENT_DATA/uncertain far from its actual cause.
        definition_version=CURRENT_FEATURE_VERSIONS.get(feature_id, "v1"),
        value=DecimalValue.from_str(value),
        status="OK",
    )


def _insufficient_vector(instrument: str, evaluation_time: datetime) -> FeatureVector:
    """Deliberately missing every feature `RegimeEngine` needs -- the
    real engine's own `INSUFFICIENT_DATA` path, still real behaviour,
    not a fake stub."""
    return FeatureVector(
        instrument=instrument,
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v3",
        entries=(_entry("candle_return", "0"),),
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )


def _bull_trend_vector(instrument: str, evaluation_time: datetime) -> FeatureVector:
    return FeatureVector(
        instrument=instrument,
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v3",
        entries=(
            _entry("close_price", "1920"),
            _entry("atr", "5"),
            _entry("true_range", "5"),
            _entry("rolling_range", "20"),
            _entry("ema_close_1h", "1900"),
            _entry("rolling_data_availability", "1.0"),
        ),
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )


def test_persist_regime_record_is_idempotent_on_classification_ref() -> None:
    instrument = f"XAU/USD-REGIME-IDEMPOTENT-TEST-{uuid4().hex[:8]}"
    evaluation_time = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
    record = RegimeEngine().classify(
        feature_vector=_bull_trend_vector(instrument, evaluation_time),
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
    assert rows[0].regime == "bull_trend"


def test_get_latest_regime_record_returns_none_before_any_classification() -> None:
    instrument = f"XAU/USD-REGIME-NONE-TEST-{uuid4().hex[:8]}"
    result = get_latest_regime_record(
        instrument=instrument, evaluation_time=datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
    )
    assert result is None


def test_get_latest_regime_record_round_trips_a_real_regime_and_feeds_next_classification() -> (
    None
):
    instrument = f"XAU/USD-REGIME-ROUNDTRIP-TEST-{uuid4().hex[:8]}"
    t1 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)
    t2 = datetime(2026, 1, 5, 12, 5, tzinfo=UTC)
    engine = RegimeEngine()

    record1 = engine.classify(
        feature_vector=_bull_trend_vector(instrument, t1), previous_regime_record=None
    )
    assert record1.regime == "bull_trend"
    persist_regime_record(record=record1, instrument=instrument)

    previous = get_latest_regime_record(instrument=instrument, evaluation_time=t2)
    assert previous is not None
    assert previous.regime == "bull_trend"
    assert previous.dwell_count == 1

    record2 = engine.classify(
        feature_vector=_bull_trend_vector(instrument, t2),
        previous_regime_record=previous,
    )
    assert record2.regime == "bull_trend"
    assert record2.dwell_count == 2  # unchanged regime, dwell accumulates


def test_get_latest_regime_record_round_trips_uncertain_and_dwell_tracks_correctly() -> (
    None
):
    instrument = f"XAU/USD-REGIME-UNCERTAIN-ROUNDTRIP-TEST-{uuid4().hex[:8]}"
    t1 = datetime(2026, 1, 5, 13, 0, tzinfo=UTC)
    t2 = datetime(2026, 1, 5, 13, 5, tzinfo=UTC)
    engine = RegimeEngine()

    record1 = engine.classify(
        feature_vector=_insufficient_vector(instrument, t1), previous_regime_record=None
    )
    assert record1.regime == "uncertain"
    assert record1.dwell_count == 0
    persist_regime_record(record=record1, instrument=instrument)

    previous = get_latest_regime_record(instrument=instrument, evaluation_time=t2)
    assert previous is not None
    assert previous.regime == "uncertain"

    record2 = engine.classify(
        feature_vector=_insufficient_vector(instrument, t2),
        previous_regime_record=previous,
    )
    assert record2.regime == "uncertain"
    assert record2.dwell_count == 1


def test_persisted_regime_records_can_be_real_tier_a_regimes() -> None:
    """The Milestone 9 activation, made concrete against real storage:
    unlike the pre-activation stub, a real classification genuinely
    reaches the database now -- this is the whole point of activating
    the engine."""
    instrument = f"XAU/USD-REGIME-REAL-ACTIVE-TEST-{uuid4().hex[:8]}"
    engine = RegimeEngine()
    previous = None
    seen_regimes: set[str] = set()
    for minute in range(0, 50, 5):
        evaluation_time = datetime(2026, 1, 5, 14, minute, tzinfo=UTC)
        record = engine.classify(
            feature_vector=_bull_trend_vector(instrument, evaluation_time),
            previous_regime_record=previous,
        )
        persist_regime_record(record=record, instrument=instrument)
        previous = record
        seen_regimes.add(record.regime)

    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeRecordRow).where(RegimeRecordRow.instrument == instrument)
            )
            .scalars()
            .all()
        )
    assert len(rows) == 10
    assert seen_regimes == {"bull_trend"}
    assert all(row.regime == "bull_trend" for row in rows)
    assert [
        row.dwell_count for row in sorted(rows, key=lambda r: r.evaluation_time)
    ] == list(range(1, 11))


def test_no_persisted_regime_record_is_ever_tier_b() -> None:
    """DOC-17 §11's T-PROP requirement made concrete against real
    storage: Tier B remains structurally unreachable even now that real
    Tier-A classification is active."""
    instrument = f"XAU/USD-REGIME-NEVER-TIER-B-TEST-{uuid4().hex[:8]}"
    engine = RegimeEngine()
    previous = None
    for minute in range(0, 50, 5):
        evaluation_time = datetime(2026, 1, 5, 15, minute, tzinfo=UTC)
        # Alternate between a real, sufficient vector and an
        # insufficient one to exercise both code paths against storage.
        vector = (
            _bull_trend_vector(instrument, evaluation_time)
            if minute % 10 == 0
            else _insufficient_vector(instrument, evaluation_time)
        )
        record = engine.classify(feature_vector=vector, previous_regime_record=previous)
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
    assert {row.regime for row in rows}.isdisjoint(TIER_B_REGIMES)


# --- Milestone 11: get_regime_record_by_ref --------------------------------


def test_get_regime_record_by_ref_round_trips() -> None:
    instrument = f"XAU/USD-REGIME-BY-REF-TEST-{uuid4().hex[:8]}"
    evaluation_time = datetime(2026, 1, 5, 16, 0, tzinfo=UTC)
    record = RegimeEngine().classify(
        feature_vector=_bull_trend_vector(instrument, evaluation_time),
        previous_regime_record=None,
    )
    persist_regime_record(record=record, instrument=instrument)

    fetched = get_regime_record_by_ref(record.classification_ref)
    assert fetched is not None
    assert fetched.classification_ref == record.classification_ref
    assert fetched.regime == "bull_trend"


def test_get_regime_record_by_ref_returns_none_for_unknown_ref() -> None:
    assert get_regime_record_by_ref(f"never-existed-{uuid4().hex[:8]}") is None
