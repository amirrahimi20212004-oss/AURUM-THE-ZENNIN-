"""T-UNIT for ADR-0009's deterministic identity construction. Pure
functions, no DB."""

from datetime import UTC, datetime

from aurum_core.marketdata.identity import (
    compute_candle_id,
    compute_data_region_ref,
    compute_payload_hash,
)

_CLOSE_TIME = datetime(2026, 7, 10, 12, 5, tzinfo=UTC)


def test_candle_id_is_deterministic() -> None:
    def _compute() -> str:
        return compute_candle_id(
            instrument="XAU/USD",
            timeframe="5m",
            close_time=_CLOSE_TIME,
            candle_build_version="v1",
        )

    assert _compute() == _compute()


def test_candle_id_differs_by_build_version() -> None:
    a = compute_candle_id(
        instrument="XAU/USD",
        timeframe="5m",
        close_time=_CLOSE_TIME,
        candle_build_version="v1",
    )
    b = compute_candle_id(
        instrument="XAU/USD",
        timeframe="5m",
        close_time=_CLOSE_TIME,
        candle_build_version="v2",
    )
    assert a != b


def test_candle_id_differs_by_timeframe() -> None:
    a = compute_candle_id(
        instrument="XAU/USD",
        timeframe="5m",
        close_time=_CLOSE_TIME,
        candle_build_version="v1",
    )
    b = compute_candle_id(
        instrument="XAU/USD",
        timeframe="15m",
        close_time=_CLOSE_TIME,
        candle_build_version="v1",
    )
    assert a != b


def test_candle_id_differs_by_instrument() -> None:
    a = compute_candle_id(
        instrument="XAU/USD",
        timeframe="5m",
        close_time=_CLOSE_TIME,
        candle_build_version="v1",
    )
    b = compute_candle_id(
        instrument="EUR/USD",
        timeframe="5m",
        close_time=_CLOSE_TIME,
        candle_build_version="v1",
    )
    assert a != b


def test_candle_id_is_human_legible() -> None:
    candle_id = compute_candle_id(
        instrument="XAU/USD",
        timeframe="5m",
        close_time=_CLOSE_TIME,
        candle_build_version="v1",
    )
    assert candle_id == "XAU/USD|5m|2026-07-10T12:05:00+00:00|v1"


def test_data_region_ref_is_deterministic() -> None:
    def _compute() -> str:
        return compute_data_region_ref(
            instrument="XAU/USD",
            layer="L2",
            timeframe_or_resolution="5m",
            region_start=datetime(2026, 7, 10, 0, 0, tzinfo=UTC),
            region_end=datetime(2026, 7, 10, 12, 0, tzinfo=UTC),
        )

    assert _compute() == _compute()


def test_data_region_ref_differs_by_layer() -> None:
    def _compute(layer: str) -> str:
        return compute_data_region_ref(
            instrument="XAU/USD",
            layer=layer,
            timeframe_or_resolution="5m",
            region_start=datetime(2026, 7, 10, 0, 0, tzinfo=UTC),
            region_end=datetime(2026, 7, 10, 12, 0, tzinfo=UTC),
        )

    assert _compute("L1") != _compute("L2")


def test_payload_hash_is_deterministic() -> None:
    payload = {
        "open": "1900.00",
        "high": "1905.00",
        "low": "1899.00",
        "close": "1903.50",
    }
    assert compute_payload_hash(payload) == compute_payload_hash(dict(payload))


def test_payload_hash_is_order_independent() -> None:
    a = {"open": "1900.00", "high": "1905.00"}
    b = {"high": "1905.00", "open": "1900.00"}
    assert compute_payload_hash(a) == compute_payload_hash(b)


def test_payload_hash_differs_on_content_change() -> None:
    a = {"open": "1900.00", "high": "1905.00"}
    b = {"open": "1900.01", "high": "1905.00"}
    assert compute_payload_hash(a) != compute_payload_hash(b)
