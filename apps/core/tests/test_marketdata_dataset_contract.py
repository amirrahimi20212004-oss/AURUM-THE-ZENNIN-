"""Pure unit tests for `dataset_contract` (Milestone 23, deliverable 1).
No database required — every check here is dataclass `__post_init__`
validation."""

from datetime import UTC, datetime

import pytest
from aurum_contracts import Price

from aurum_core.marketdata.dataset_contract import ImportedBar, PriceQuad

_TS = datetime(2024, 1, 2, 12, 0, tzinfo=UTC)


def _quad(open_s: str, high_s: str, low_s: str, close_s: str) -> PriceQuad:
    return PriceQuad(
        open=Price.from_str(open_s),
        high=Price.from_str(high_s),
        low=Price.from_str(low_s),
        close=Price.from_str(close_s),
    )


def _bar(**overrides: object) -> ImportedBar:
    defaults: dict[str, object] = {
        "canonical_instrument": "XAU/USD",
        "provider_instrument": "XAUUSD",
        "asset_class": "metal",
        "timeframe": "5m",
        "event_timestamp": _TS,
        "source_timestamp_text": "2024-01-02T12:00:00Z",
        "source_timezone_label": "UTC",
        "mid": _quad("1900.00", "1901.00", "1899.00", "1900.50"),
        "bid": None,
        "ask": None,
        "volume_type": "tick_volume",
        "volume_value": 100,
        "source_provider": "sample",
        "source_dataset_id": "ds-1",
        "source_revision": "rev-1",
        "ingestion_timestamp": _TS,
        "quality_status": "ok",
        "quality_flags": (),
    }
    defaults.update(overrides)
    return ImportedBar(**defaults)  # type: ignore[arg-type]


def test_valid_bar_constructs() -> None:
    bar = _bar()
    assert bar.canonical_instrument == "XAU/USD"


def test_price_quad_rejects_invalid_ohlc() -> None:
    with pytest.raises(ValueError, match="high must be"):
        _quad("1900.00", "1899.00", "1899.00", "1900.50")


def test_bar_rejects_invalid_asset_class() -> None:
    with pytest.raises(ValueError, match="asset_class"):
        _bar(asset_class="crypto")


def test_bar_rejects_naive_event_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _bar(event_timestamp=datetime(2024, 1, 2, 12, 0))


def test_volume_value_must_be_none_when_type_unknown() -> None:
    with pytest.raises(ValueError, match="volume_value must be None"):
        _bar(volume_type="unknown", volume_value=5)


def test_negative_volume_value_rejected() -> None:
    with pytest.raises(ValueError, match="volume_value must be >= 0"):
        _bar(volume_value=-1)


def test_flagged_status_requires_flags() -> None:
    with pytest.raises(ValueError, match="quality_flags must be non-empty"):
        _bar(quality_status="flagged", quality_flags=())


def test_ok_status_forbids_flags() -> None:
    with pytest.raises(ValueError, match="quality_flags must be empty"):
        _bar(quality_status="ok", quality_flags=("SOMETHING",))


def test_zero_or_negative_price_rejected_by_price_itself() -> None:
    """NaN/Infinity/zero/negative prices are rejected by
    `aurum_contracts.Price` itself (ADR-0003) — proven here at the
    boundary this module actually depends on, not re-implemented."""
    with pytest.raises(ValueError):
        Price.from_str("0")
    with pytest.raises(ValueError):
        Price.from_str("-1.00")
    with pytest.raises(ValueError):
        Price.from_str("NaN")
    with pytest.raises(ValueError):
        Price.from_str("Infinity")
