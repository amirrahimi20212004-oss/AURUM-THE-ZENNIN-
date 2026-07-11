"""Dataset snapshot tests (DOC-04 §6; DOC-15 §5.1, §5.4): manifest
construction (`intelligence.snapshots`, re-exported from `research`) and
the holdout read gate (`research.snapshots.assert_not_holdout`).
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.registry import get_dataset_snapshot_manifest
from aurum_core.research import (
    HoldoutViolationError,
    assert_not_holdout,
    create_feature_regime_snapshot,
)
from support.verified_candles import prepare_verified_candles


def test_create_feature_regime_snapshot_is_idempotent_on_content() -> None:
    instrument = "XAU/USD-SNAPSHOT-IDEMPOTENT-TEST"
    start = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    prepare_verified_candles(instrument, start, end)

    first = create_feature_regime_snapshot(
        instrument=instrument,
        timeframe="5m",
        start_time=start,
        end_time=end,
        candle_build_version="v1",
        normalisation_version="v1",
        feature_vector_schema_version="fv-v1",
        holdout_start=None,
        created_by="test-suite",
    )
    second = create_feature_regime_snapshot(
        instrument=instrument,
        timeframe="5m",
        start_time=start,
        end_time=end,
        candle_build_version="v1",
        normalisation_version="v1",
        feature_vector_schema_version="fv-v1",
        holdout_start=None,
        created_by="test-suite",
    )
    assert first == second


def test_create_feature_regime_snapshot_records_row_count_and_versions() -> None:
    instrument = "XAU/USD-SNAPSHOT-MANIFEST-TEST"
    start = datetime(2026, 1, 5, 8, 30, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    prepare_verified_candles(instrument, start, end)

    manifest_id = create_feature_regime_snapshot(
        instrument=instrument,
        timeframe="5m",
        start_time=start,
        end_time=end,
        candle_build_version="v1",
        normalisation_version="v1",
        feature_vector_schema_version="fv-v1",
        holdout_start=None,
        created_by="test-suite",
    )
    manifest = get_dataset_snapshot_manifest(manifest_id)
    assert manifest["row_count"] == 3
    assert manifest["feature_vector_schema_version"] == "fv-v1"
    assert manifest["holdout_start"] is None


def test_create_feature_regime_snapshot_rejects_empty_range() -> None:
    instrument = "XAU/USD-SNAPSHOT-EMPTY-TEST"
    start = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)
    with pytest.raises(ValueError, match="no verified candles"):
        create_feature_regime_snapshot(
            instrument=instrument,
            timeframe="5m",
            start_time=start,
            end_time=start,
            candle_build_version="v1",
            normalisation_version="v1",
            feature_vector_schema_version="fv-v1",
            holdout_start=None,
            created_by="test-suite",
        )


def test_assert_not_holdout_is_a_noop_when_no_holdout_region_exists() -> None:
    instrument = "XAU/USD-HOLDOUT-NONE-TEST"
    start = datetime(2026, 1, 5, 9, 30, tzinfo=UTC)
    end = start + timedelta(minutes=5)
    prepare_verified_candles(instrument, start, end)
    manifest_id = create_feature_regime_snapshot(
        instrument=instrument,
        timeframe="5m",
        start_time=start,
        end_time=end,
        candle_build_version="v1",
        normalisation_version="v1",
        feature_vector_schema_version="fv-v1",
        holdout_start=None,
        created_by="test-suite",
    )
    assert_not_holdout(manifest_id=manifest_id, evaluation_time=end)  # must not raise


def test_assert_not_holdout_raises_inside_the_holdout_region() -> None:
    instrument = "XAU/USD-HOLDOUT-INSIDE-TEST"
    start = datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    holdout_start = start + timedelta(minutes=10)
    prepare_verified_candles(instrument, start, end)
    manifest_id = create_feature_regime_snapshot(
        instrument=instrument,
        timeframe="5m",
        start_time=start,
        end_time=end,
        candle_build_version="v1",
        normalisation_version="v1",
        feature_vector_schema_version="fv-v1",
        holdout_start=holdout_start,
        created_by="test-suite",
    )
    with pytest.raises(HoldoutViolationError):
        assert_not_holdout(manifest_id=manifest_id, evaluation_time=holdout_start)
    with pytest.raises(HoldoutViolationError):
        assert_not_holdout(manifest_id=manifest_id, evaluation_time=end)


def test_assert_not_holdout_allows_reads_before_the_holdout_region() -> None:
    instrument = "XAU/USD-HOLDOUT-BEFORE-TEST"
    start = datetime(2026, 1, 5, 10, 30, tzinfo=UTC)
    end = start + timedelta(minutes=15)
    holdout_start = start + timedelta(minutes=10)
    prepare_verified_candles(instrument, start, end)
    manifest_id = create_feature_regime_snapshot(
        instrument=instrument,
        timeframe="5m",
        start_time=start,
        end_time=end,
        candle_build_version="v1",
        normalisation_version="v1",
        feature_vector_schema_version="fv-v1",
        holdout_start=holdout_start,
        created_by="test-suite",
    )
    assert_not_holdout(
        manifest_id=manifest_id, evaluation_time=holdout_start - timedelta(minutes=1)
    )  # must not raise
