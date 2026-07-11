"""Integration tests for `intelligence.engine.FeatureEngine` (DOC-18
§6-§9): deterministic replay/idempotency, warm-up states, lineage,
look-ahead prevention, and the duplicate-computation boundary. Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select

from aurum_core.intelligence import FEATURE_IDS_IN_CANONICAL_ORDER, FeatureEngine
from aurum_core.intelligence.db import session_scope
from aurum_core.intelligence.feature_registry import list_feature_definitions
from aurum_core.intelligence.models import FeatureValueRow, FeatureVectorRow
from support.verified_candles import prepare_verified_candles


def test_feature_engine_produces_exactly_one_entry_per_registered_feature() -> None:
    instrument = "XAU/USD-FE-BASIC-TEST"
    start = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
    end = start + timedelta(minutes=60)
    prepare_verified_candles(instrument, start, end)

    evaluation_time = start + timedelta(minutes=25)
    engine = FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    )
    vector = engine.evaluate(dataset_versions="test-v1")

    entry_ids = [entry.feature_id for entry in vector.entries]
    assert entry_ids == list(FEATURE_IDS_IN_CANONICAL_ORDER)
    assert len(entry_ids) == len(
        set(entry_ids)
    ), "duplicate feature computation detected"


def test_feature_engine_first_candle_ever_is_warmup_for_multi_candle_features() -> None:
    instrument = "XAU/USD-FE-WARMUP-TEST"
    start = datetime(2026, 1, 5, 1, 0, tzinfo=UTC)
    end = start + timedelta(minutes=5)
    prepare_verified_candles(instrument, start, end)

    evaluation_time = start + timedelta(minutes=5)
    engine = FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    )
    vector = engine.evaluate(dataset_versions="test-v1")

    by_id = {str(entry.feature_id): entry for entry in vector.entries}
    assert by_id["true_range"].status == "WARMUP"
    assert by_id["true_range"].value is None
    assert by_id["distance_from_prev_high"].status == "WARMUP"
    assert by_id["distance_from_prev_low"].status == "WARMUP"
    assert by_id["rolling_range"].status == "WARMUP"
    # No warm-up needed for single-candle features:
    assert by_id["candle_return"].status == "OK"
    assert by_id["candle_body"].status == "OK"
    assert by_id["session_id"].status == "OK"
    assert by_id["rolling_data_availability"].status == "OK"


def test_feature_engine_is_idempotent_on_repeated_evaluation() -> None:
    instrument = f"XAU/USD-FE-IDEMPOTENT-TEST-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 5, 2, 0, tzinfo=UTC)
    end = start + timedelta(minutes=30)
    prepare_verified_candles(instrument, start, end)
    evaluation_time = start + timedelta(minutes=25)

    first = FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    ).evaluate(dataset_versions="test-v1")
    second = FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    ).evaluate(dataset_versions="test-v1")

    assert first.content_hash() == second.content_hash()
    assert first.entries == second.entries

    with session_scope() as session:
        vector_rows = (
            session.execute(
                select(FeatureVectorRow).where(
                    FeatureVectorRow.instrument == instrument
                )
            )
            .scalars()
            .all()
        )
    assert (
        len(vector_rows) == 1
    ), "second evaluate() must reassemble, not insert a duplicate row"


def test_feature_engine_bootstrap_does_not_duplicate_feature_definitions() -> None:
    instrument = "XAU/USD-FE-BOOTSTRAP-TEST"
    start = datetime(2026, 1, 5, 2, 30, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    prepare_verified_candles(instrument, start, end)

    for offset in (5, 10):
        FeatureEngine(
            instrument=instrument,
            timeframe="5m",
            evaluation_time=start + timedelta(minutes=offset),
        ).evaluate(dataset_versions="test-v1")

    definitions = [d for d in list_feature_definitions() if d["version"] == "v1"]
    feature_ids = [d["feature_id"] for d in definitions]
    assert len(feature_ids) == len(
        set(feature_ids)
    ), "bootstrap must not re-register duplicates"


def test_feature_engine_look_ahead_prevention() -> None:
    """Candles that exist in storage *after* `evaluation_time` must have
    zero effect: neither served to feature computation nor counted in
    lineage (T-LOOKAHEAD, inherited from `marketdata.MarketView`)."""
    instrument = "XAU/USD-FE-LOOKAHEAD-TEST"
    start = datetime(2026, 1, 5, 3, 0, tzinfo=UTC)
    end = start + timedelta(minutes=30)  # 6 candles built, all in storage up front
    prepare_verified_candles(instrument, start, end)

    early_evaluation_time = start + timedelta(
        minutes=15
    )  # only 3 candles should be visible
    vector = FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=early_evaluation_time
    ).evaluate(dataset_versions="test-v1")

    assert vector.evaluation_time == early_evaluation_time
    assert len(vector.source_candle_ids) == 3


def test_feature_engine_lineage_resolves_to_real_persisted_rows() -> None:
    instrument = f"XAU/USD-FE-LINEAGE-TEST-{uuid4().hex[:8]}"
    start = datetime(2026, 1, 5, 4, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    prepare_verified_candles(instrument, start, end)
    evaluation_time = start + timedelta(minutes=15)

    vector = FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    ).evaluate(dataset_versions="test-v1")

    with session_scope() as session:
        vector_row = session.execute(
            select(FeatureVectorRow).where(
                FeatureVectorRow.instrument == instrument,
                FeatureVectorRow.evaluation_time == evaluation_time,
            )
        ).scalar_one()
        value_rows = (
            session.execute(
                select(FeatureValueRow).where(
                    FeatureValueRow.id.in_(vector_row.feature_value_ids)
                )
            )
            .scalars()
            .all()
        )

    assert len(value_rows) == len(vector.entries)
    persisted_feature_ids = {row.feature_id for row in value_rows}
    assert persisted_feature_ids == set(FEATURE_IDS_IN_CANONICAL_ORDER)
    assert all(row.instrument == instrument for row in value_rows)
    assert set(vector_row.source_candle_ids) == set(vector.source_candle_ids)
