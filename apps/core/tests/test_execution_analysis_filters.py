"""`execution_analysis.filters` tests. Pure functions — no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.execution_analysis.filters import (
    day_of_week,
    group_by_confidence_bucket,
    group_by_instrument,
    group_by_regime,
    group_by_risk_profile,
    group_by_session,
    group_by_strategy,
    group_by_time_window,
    group_by_weekday,
    time_of_day_seconds,
)
from aurum_core.execution_analysis.models import TradeExecutionRecord

_T0 = datetime(2026, 1, 5, 14, 30, 15, tzinfo=UTC)  # a Monday


def _record(
    index: int, entry_time: datetime = _T0, **overrides: object
) -> TradeExecutionRecord:
    base: dict[str, object] = {
        "trade_reference": f"t{index}",
        "strategy_id": "strat-a",
        "direction": "long",
        "entry_time": entry_time,
        "exit_time": entry_time,
        "net_r": Decimal("1"),
        "actual_entry": Decimal("2000"),
    }
    base.update(overrides)
    return TradeExecutionRecord(**base)  # type: ignore[arg-type]


# --- day_of_week / time_of_day_seconds (derived, not stored) --------------------


def test_day_of_week_and_time_of_day_derived_from_entry_time() -> None:
    record = _record(0)
    assert day_of_week(record) == _T0.isoweekday()
    assert time_of_day_seconds(record) == 14 * 3600 + 30 * 60 + 15


# --- strategy / session / regime / weekday --------------------------------------


def test_group_by_strategy() -> None:
    groups = group_by_strategy(
        [_record(0, strategy_id="a"), _record(1, strategy_id="b")]
    )
    assert set(groups) == {"a", "b"}


def test_group_by_session_falls_back_to_unknown() -> None:
    groups = group_by_session([_record(0, session="london"), _record(1, session=None)])
    assert set(groups) == {"london", "unknown"}


def test_group_by_regime_falls_back_to_unknown() -> None:
    groups = group_by_regime(
        [_record(0, market_regime="bull_trend"), _record(1, market_regime=None)]
    )
    assert set(groups) == {"bull_trend", "unknown"}


def test_group_by_weekday() -> None:
    groups = group_by_weekday(
        [
            _record(0, entry_time=_T0),  # Monday
            _record(1, entry_time=_T0 + timedelta(days=4)),  # Friday
        ]
    )
    assert set(groups) == {"1", "5"}


# --- instrument (single-instrument-platform honesty gap) -----------------------


def test_group_by_instrument_falls_back_to_unknown() -> None:
    groups = group_by_instrument(
        [_record(0, instrument="XAU/USD"), _record(1, instrument=None)]
    )
    assert set(groups) == {"XAU/USD", "unknown"}


def test_group_by_instrument_all_unknown_when_never_supplied() -> None:
    groups = group_by_instrument([_record(0), _record(1)])
    assert set(groups) == {"unknown"}


# --- confidence bucket -----------------------------------------------------------


def test_group_by_confidence_bucket() -> None:
    groups = group_by_confidence_bucket(
        [
            _record(0, expected_probability=Decimal("0.65")),
            _record(1, expected_probability=None),
        ]
    )
    assert set(groups) == {"0.6", "unknown"}


def test_group_by_confidence_bucket_rejects_non_positive_bucket_count() -> None:
    with pytest.raises(ValueError, match="bucket_count"):
        group_by_confidence_bucket([], bucket_count=0)


# --- time window -----------------------------------------------------------------


def test_group_by_time_window_default_hourly() -> None:
    groups = group_by_time_window(
        [
            _record(0, entry_time=_T0.replace(hour=0, minute=0, second=0)),
            _record(1, entry_time=_T0.replace(hour=1, minute=0, second=0)),
        ]
    )
    assert set(groups) == {"00", "01"}


def test_group_by_time_window_rejects_non_positive_window_count() -> None:
    with pytest.raises(ValueError, match="window_count"):
        group_by_time_window([], window_count=0)


def test_group_by_time_window_never_unknown() -> None:
    groups = group_by_time_window([_record(0)])
    assert "unknown" not in groups


# --- risk profile (no real data source) -------------------------------------------


def test_group_by_risk_profile_defaults_to_unknown() -> None:
    groups = group_by_risk_profile([_record(0), _record(1)])
    assert set(groups) == {"unknown"}


def test_group_by_risk_profile_with_resolver() -> None:
    groups = group_by_risk_profile(
        [_record(0, strategy_id="a"), _record(1, strategy_id="b")],
        risk_profile_of=lambda r: "tight" if r.strategy_id == "a" else "loose",
    )
    assert set(groups) == {"tight", "loose"}
