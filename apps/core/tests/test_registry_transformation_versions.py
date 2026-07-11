"""Proves `registry.transformation_versions` seeding is idempotent and
insert-only (docs/04 §7). Requires a real Postgres with migrations
applied."""

import pytest

from aurum_core.registry import (
    ensure_transformation_version,
    get_transformation_version,
)


def test_ensure_transformation_version_is_idempotent() -> None:
    first = ensure_transformation_version(
        module="test_module",
        transformation_name="test_transform",
        version="v1",
        description="test description",
    )
    second = ensure_transformation_version(
        module="test_module",
        transformation_name="test_transform",
        version="v1",
        description="a different description string is ignored on the no-op path",
    )
    assert first == second


def test_get_transformation_version_returns_registered_row() -> None:
    ensure_transformation_version(
        module="test_module",
        transformation_name="test_transform_2",
        version="v1",
        description="test description 2",
    )
    row = get_transformation_version(
        module="test_module", transformation_name="test_transform_2", version="v1"
    )
    assert row["module"] == "test_module"
    assert row["transformation_name"] == "test_transform_2"
    assert row["version"] == "v1"


def test_get_transformation_version_raises_for_unknown() -> None:
    with pytest.raises(LookupError):
        get_transformation_version(
            module="test_module", transformation_name="never-registered", version="v1"
        )


def test_marketdata_normalisation_version_is_registered_on_first_use() -> None:
    from datetime import UTC, datetime
    from pathlib import Path

    from aurum_core.marketdata import ingest_historical_bars, normalise_raw_bars
    from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
    from support.marketdata_window import IngestWindow

    fixture_dir = (
        Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"
    )
    window: IngestWindow = {
        "instrument": "XAU/USD",
        "resolution": "1m",
        "start": datetime(2024, 1, 2, 1, 55, tzinfo=UTC),
        "end": datetime(2024, 1, 2, 1, 56, tzinfo=UTC),
    }
    ingest_historical_bars(FixtureFileAdapter(fixture_dir), **window)
    normalise_raw_bars(**window)

    row = get_transformation_version(
        module="marketdata", transformation_name="normalisation", version="v1"
    )
    assert row["version"] == "v1"
