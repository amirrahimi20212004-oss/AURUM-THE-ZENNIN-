"""Tests for `intelligence.feature_view.FeatureView` — the read-only,
time-bounded accessor over already-persisted feature values/vectors.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.intelligence import (
    FEATURE_VECTOR_SCHEMA_VERSION,
    FeatureEngine,
    build_feature_view,
)
from support.verified_candles import prepare_verified_candles

_FV_V4_ENTRIES = (
    ("candle_return", "v1"),
    ("close_price", "v1"),
    ("true_range", "v1"),
    ("rolling_range", "v1"),
    ("candle_body", "v1"),
    ("candle_upper_wick", "v1"),
    ("candle_lower_wick", "v1"),
    ("distance_from_prev_high", "v1"),
    ("distance_from_prev_low", "v1"),
    ("session_id", "v1"),
    ("rolling_data_availability", "v1"),
    ("atr", "v1"),
    ("ema_close_1h", "v2"),
)
"""The fv-v4 canonical order, written out rather than read back from the
engine, so a schema bump that forgets this test fails here instead of
passing against whatever the engine now emits."""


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
    """docs/84 §9 F4: this used to ask for `fv-v1` (10 entries) — the
    schema three bumps ago. On a database that still held fv-v1 rows for
    this fixed instrument name from an older run it passed against stale
    data; on a fresh database it failed. It now binds to the engine's
    current schema and checks the exact ordered (feature_id, version)
    set, which is stricter than the old entry count."""
    instrument = "XAU/USD-FV-VECTOR-TEST"
    start = datetime(2026, 1, 5, 6, 0, tzinfo=UTC)
    end = start + timedelta(minutes=5)
    prepare_verified_candles(instrument, start, end)
    evaluation_time = start + timedelta(minutes=5)
    _run_engine(instrument, start, evaluation_time)

    assert FEATURE_VECTOR_SCHEMA_VERSION == "fv-v4"
    view = build_feature_view(evaluation_time=evaluation_time)
    vector = view.feature_vector(
        instrument=instrument, vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION
    )
    assert vector is not None
    assert vector.instrument == instrument
    assert vector.evaluation_time == evaluation_time
    assert vector.vector_schema_version == FEATURE_VECTOR_SCHEMA_VERSION
    assert (
        tuple((e.feature_id, e.definition_version) for e in vector.entries)
        == _FV_V4_ENTRIES
    )


def test_feature_view_never_serves_a_superseded_schema() -> None:
    """The engine writes only the current schema; asking for an old one
    for a freshly computed instrument returns nothing rather than a
    vector of the wrong shape."""
    instrument = "XAU/USD-FV-SUPERSEDED-TEST"
    start = datetime(2026, 1, 5, 6, 30, tzinfo=UTC)
    prepare_verified_candles(instrument, start, start + timedelta(minutes=5))
    evaluation_time = start + timedelta(minutes=5)
    _run_engine(instrument, start, evaluation_time)

    view = build_feature_view(evaluation_time=evaluation_time)
    for old in ("fv-v1", "fv-v2", "fv-v3"):
        assert (
            view.feature_vector(instrument=instrument, vector_schema_version=old)
            is None
        )
