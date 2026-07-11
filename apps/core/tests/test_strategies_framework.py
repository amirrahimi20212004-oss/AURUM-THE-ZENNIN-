"""`strategies.framework` — `SetupCandidate`/`NoTrade` validation and
`StrategyContext` construction (docs/03 §6). Pure, no database required.
"""

from datetime import UTC, datetime, timedelta

import pytest
from aurum_contracts import DecimalValue

from aurum_core.strategies.framework import (
    CandleLike,
    NoTrade,
    SetupCandidate,
    StrategyContext,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _candidate(
    *,
    direction: str = "long",
    entry: str = "1900.00",
    stop: str = "1895.00",
    target: str = "1910.00",
) -> SetupCandidate:
    return SetupCandidate(
        strategy_id="test-strategy",
        strategy_version="v1",
        direction=direction,  # type: ignore[arg-type]
        entry_type="market",
        entry_price=DecimalValue.from_str(entry),
        stop_price=DecimalValue.from_str(stop),
        target_price=DecimalValue.from_str(target),
        entry_valid_until=_NOW + timedelta(minutes=5),
        trigger_candle_id="c0",
        source_candle_ids=("c0",),
        rule_trace=("R-01",),
        parameters_used=(),
        regime_record_ref=None,
        feature_vector_ref=None,
        evaluation_time=_NOW,
    )


def test_setup_candidate_accepts_valid_long_geometry() -> None:
    candidate = _candidate(
        direction="long", entry="1900.00", stop="1895.00", target="1910.00"
    )
    assert candidate.planned_r_multiple == 2  # (1910-1900)/(1900-1895) = 10/5 = 2


def test_setup_candidate_accepts_valid_short_geometry() -> None:
    candidate = _candidate(
        direction="short", entry="1900.00", stop="1905.00", target="1890.00"
    )
    assert candidate.planned_r_multiple == 2


def test_setup_candidate_rejects_degenerate_long_geometry() -> None:
    with pytest.raises(ValueError, match="stop < entry < target"):
        _candidate(direction="long", entry="1900.00", stop="1905.00", target="1910.00")


def test_setup_candidate_rejects_degenerate_short_geometry() -> None:
    with pytest.raises(ValueError, match="target < entry < stop"):
        _candidate(direction="short", entry="1900.00", stop="1895.00", target="1910.00")


def test_setup_candidate_rejects_entry_valid_until_before_evaluation_time() -> None:
    with pytest.raises(ValueError, match="entry_valid_until"):
        SetupCandidate(
            strategy_id="test-strategy",
            strategy_version="v1",
            direction="long",
            entry_type="market",
            entry_price=DecimalValue.from_str("1900.00"),
            stop_price=DecimalValue.from_str("1895.00"),
            target_price=DecimalValue.from_str("1910.00"),
            entry_valid_until=_NOW - timedelta(minutes=5),
            trigger_candle_id="c0",
            source_candle_ids=("c0",),
            rule_trace=("R-01",),
            parameters_used=(),
            regime_record_ref=None,
            feature_vector_ref=None,
            evaluation_time=_NOW,
        )


def test_setup_candidate_rejects_empty_rule_trace() -> None:
    with pytest.raises(ValueError, match="rule_trace"):
        SetupCandidate(
            strategy_id="test-strategy",
            strategy_version="v1",
            direction="long",
            entry_type="market",
            entry_price=DecimalValue.from_str("1900.00"),
            stop_price=DecimalValue.from_str("1895.00"),
            target_price=DecimalValue.from_str("1910.00"),
            entry_valid_until=_NOW + timedelta(minutes=5),
            trigger_candle_id="c0",
            source_candle_ids=("c0",),
            rule_trace=(),
            parameters_used=(),
            regime_record_ref=None,
            feature_vector_ref=None,
            evaluation_time=_NOW,
        )


def test_no_trade_requires_at_least_one_reason_code() -> None:
    with pytest.raises(ValueError, match="reason_codes"):
        NoTrade(
            strategy_id="test-strategy",
            strategy_version="v1",
            reason_codes=(),
            evaluation_time=_NOW,
        )


def test_no_trade_accepts_valid_construction() -> None:
    no_trade = NoTrade(
        strategy_id="test-strategy",
        strategy_version="v1",
        reason_codes=("NO_SETUP",),
        evaluation_time=_NOW,
    )
    assert no_trade.reason_codes == ("NO_SETUP",)


class _FakeMarketView:
    @property
    def evaluation_time(self) -> datetime:
        return _NOW

    def candles(
        self, *, instrument: str, timeframe: str, start: datetime
    ) -> tuple[CandleLike, ...]:
        return ()


class _FakeFeatureView:
    @property
    def evaluation_time(self) -> datetime:
        return _NOW

    def feature(self, *, feature_id: str, version: str, instrument: str) -> None:
        return None


def test_strategy_context_accepts_structurally_matching_views() -> None:
    """Proves the `Protocol`-based decoupling actually works at runtime:
    plain fake objects satisfy `MarketViewLike`/`FeatureViewLike` without
    `strategies` importing `marketdata`/`intelligence` (docs/03 §4)."""
    context = StrategyContext(
        instrument="XAU/USD",
        evaluation_time=_NOW,
        market_view=_FakeMarketView(),
        feature_view=_FakeFeatureView(),
        regime_record=None,
        config_version="test-config-v1",
        parameters={},
    )
    assert context.instrument == "XAU/USD"
    assert context.regime_record is None


def test_strategy_context_rejects_empty_instrument() -> None:
    with pytest.raises(ValueError, match="instrument"):
        StrategyContext(
            instrument="",
            evaluation_time=_NOW,
            market_view=_FakeMarketView(),
            feature_view=_FakeFeatureView(),
            regime_record=None,
            config_version="test-config-v1",
            parameters={},
        )


def test_strategy_context_rejects_naive_evaluation_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        StrategyContext(
            instrument="XAU/USD",
            evaluation_time=datetime(2026, 1, 5, 12, 0),
            market_view=_FakeMarketView(),
            feature_view=_FakeFeatureView(),
            regime_record=None,
            config_version="test-config-v1",
            parameters={},
        )
