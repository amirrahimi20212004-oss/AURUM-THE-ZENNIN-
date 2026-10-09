"""Tests for `intelligence.feature_view.FeatureView` — the read-only,
time-bounded accessor over already-persisted feature values/vectors.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.intelligence import FeatureEngine, build_feature_view
from support.verified_candles import prepare_verified_candles


def _run_engine(instrument: str, start: datetime, evaluation_time: datetime) -> None:
    FeatureEngine(
        instrument=instrument, timeframe="5m", evaluation_time=evaluation_time
    ).evaluate(dataset_versions="test-v1")


def test_feature_view_returns_none_before_anything_computed() -> None:
    instrument = "XAU/USD-FV-NONE-TEST"
    view = build_feature_view(evaluation_time=datetime(2026, 1, 5, 0, 0, tzinfo=UTC))
    assert (
        view.feature(feature_id="candle_return", version="v1", instrument=instrument)
        is None
    )
    assert (
        view.feature_vector(instrument=instrument, vector_schema_version="fv-v1")
        is None
    )


def test_feature_view_serves_the_latest_value_at_or_before_its_bound() -> None:
    instrument = "XAU/USD-FV-LATEST-TEST"
    start = datetime(2026, 1, 5, 5, 0, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    prepare_verified_candles(instrument, start, end)
    _run_engine(instrument, start, start + timedelta(minutes=5))
    _run_engine(instrument, start, start + timedelta(minutes=10))

    view = build_feature_view(evaluation_time=start + timedelta(minutes=10))
    served = view.feature(
        feature_id="candle_return", version="v1", instrument=instrument
    )
    assert served is not None
    assert served.evaluation_time == start + timedelta(minutes=10)


def test_feature_view_respects_its_own_time_bound() -> None:
    instrument = "XAU/USD-FV-BOUND-TEST"
    start = datetime(2026, 1, 5, 5, 30, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    prepare_verified_candles(instrument, start, end)
    _run_engine(instrument, start, start + timedelta(minutes=5))
    _run_engine(instrument, start, start + timedelta(minutes=10))

    # Bounded to the earlier evaluation instant only.
    view = build_feature_view(evaluation_time=start + timedelta(minutes=5))
    served = view.feature(
        feature_id="candle_return", version="v1", instrument=instrument
    )
    assert served is not None
    assert served.evaluation_time == start + timedelta(minutes=5)


def test_feature_view_feature_vector_reassembles_all_entries() -> None:
    instrument = "XAU/USD-FV-VECTOR-TEST"
    start = datetime(2026, 1, 5, 6, 0, tzinfo=UTC)
    end = start + timedelta(minutes=5)
    prepare_verified_candles(instrument, start, end)
    evaluation_time = start + timedelta(minutes=5)
    _run_engine(instrument, start, evaluation_time)

    view = build_feature_view(evaluation_time=evaluation_time)
    # `fv-v4` and 13 entries are `intelligence.engine`'s own current
    # FEATURE_VECTOR_SCHEMA_VERSION and its 13 distinct feature_ids. Both
    # literals here had gone stale: the schema version was last bumped
    # fv-v3 -> fv-v4 by c6bb8f0, which updated thirteen other files but
    # missed this one, and the entry count predates the feature set
    # growing to its current size.
    vector = view.feature_vector(instrument=instrument, vector_schema_version="fv-v4")
    assert vector is not None
    assert vector.instrument == instrument
    assert vector.evaluation_time == evaluation_time
    assert len(vector.entries) == 13
