"""Proves require_utc enforces docs/04 §5: UTC, timezone-aware, never naive."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from aurum_core.common.time import require_utc


def test_require_utc_accepts_aware_utc_datetime() -> None:
    value = datetime(2026, 7, 10, 12, 0, tzinfo=UTC)
    assert require_utc(value, field_name="test_field") is value


def test_require_utc_rejects_naive_datetime() -> None:
    naive = datetime(2026, 7, 10, 12, 0)
    with pytest.raises(ValueError, match="timezone-aware"):
        require_utc(naive, field_name="test_field")


def test_require_utc_rejects_non_utc_timezone() -> None:
    non_utc = datetime(2026, 7, 10, 12, 0, tzinfo=timezone(timedelta(hours=2)))
    with pytest.raises(ValueError, match="must be UTC"):
        require_utc(non_utc, field_name="test_field")
