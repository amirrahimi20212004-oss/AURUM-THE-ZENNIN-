"""`feature_mining.feature` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    FeatureError,
    MarketBar,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _bar(**overrides: object) -> MarketBar:
    base: dict[str, object] = {
        "timestamp": _T0,
        "open": Decimal("100"),
        "high": Decimal("101"),
        "low": Decimal("99"),
        "close": Decimal("100.5"),
    }
    base.update(overrides)
    return MarketBar(**base)  # type: ignore[arg-type]


def test_market_bar_rejects_naive_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _bar(timestamp=datetime(2026, 1, 5, 12, 0))


def test_market_bar_rejects_non_utc_timestamp() -> None:
    with pytest.raises(ValueError, match="UTC"):
        _bar(timestamp=datetime(2026, 1, 5, 12, 0, tzinfo=timezone(timedelta(hours=5))))


def test_market_bar_rejects_non_finite_open() -> None:
    with pytest.raises(FeatureError, match="finite"):
        _bar(open=Decimal("NaN"))


def test_market_bar_rejects_non_finite_volume() -> None:
    with pytest.raises(FeatureError, match="finite"):
        _bar(volume=Decimal("Infinity"))


def test_market_bar_rejects_high_below_low() -> None:
    with pytest.raises(FeatureError, match="high must be"):
        _bar(high=Decimal("90"), low=Decimal("99"))


def test_market_bar_accepts_optional_volume_and_spread() -> None:
    bar = _bar(volume=Decimal("1000"), spread=Decimal("0.2"))
    assert bar.volume == Decimal("1000")
    assert bar.spread == Decimal("0.2")


def test_market_bar_defaults_volume_and_spread_to_none() -> None:
    bar = _bar()
    assert bar.volume is None
    assert bar.spread is None


def test_context_rejects_empty_instrument() -> None:
    with pytest.raises(FeatureError, match="instrument"):
        FeatureComputationContext(
            bars=(_bar(),), instrument="  ", timeframe="H1", evaluation_time=_T0
        )


def test_context_rejects_empty_timeframe() -> None:
    with pytest.raises(FeatureError, match="timeframe"):
        FeatureComputationContext(
            bars=(_bar(),), instrument="XAUUSD", timeframe=" ", evaluation_time=_T0
        )


def test_context_rejects_session_open_after_session_close() -> None:
    with pytest.raises(FeatureError, match="session_open must precede"):
        FeatureComputationContext(
            bars=(_bar(),),
            instrument="XAUUSD",
            timeframe="H1",
            evaluation_time=_T0,
            session_open=_T0,
            session_close=_T0,
        )


def test_context_constructs_with_valid_fields() -> None:
    context = FeatureComputationContext(
        bars=(_bar(),), instrument="XAUUSD", timeframe="H1", evaluation_time=_T0
    )
    assert context.instrument == "XAUUSD"
    assert context.dataset_fingerprint is None
