"""`feature_mining.temporal` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.temporal import (
    compute_daily_position,
    compute_monthly_position,
    compute_session_position,
    compute_time_since_session_open,
    compute_time_until_session_close,
    compute_weekly_position,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)  # Monday


def _bar() -> MarketBar:
    return MarketBar(
        timestamp=_T0,
        open=Decimal("100"),
        high=Decimal("101"),
        low=Decimal("99"),
        close=Decimal("100"),
    )


def _context(
    evaluation_time: datetime, **overrides: object
) -> FeatureComputationContext:
    base: dict[str, object] = {
        "bars": (_bar(),),
        "instrument": "XAUUSD",
        "timeframe": "H1",
        "evaluation_time": evaluation_time,
    }
    base.update(overrides)
    return FeatureComputationContext(**base)  # type: ignore[arg-type]


def test_session_position_midpoint() -> None:
    session_open = _T0
    session_close = _T0 + timedelta(hours=8)
    evaluation_time = _T0 + timedelta(hours=4)
    context = _context(
        evaluation_time, session_open=session_open, session_close=session_close
    )
    value, status, _ = compute_session_position(context)
    assert status == "OK"
    assert value == Decimal("0.5")


def test_session_position_unavailable_without_session_bounds() -> None:
    context = _context(_T0)
    value, status, _ = compute_session_position(context)
    assert status == "UNAVAILABLE"
    assert value is None


def test_time_since_session_open() -> None:
    session_open = _T0
    evaluation_time = _T0 + timedelta(hours=2)
    context = _context(evaluation_time, session_open=session_open)
    value, status, _ = compute_time_since_session_open(context)
    assert status == "OK"
    assert value == Decimal(7200)


def test_time_until_session_close() -> None:
    session_close = _T0 + timedelta(hours=2)
    context = _context(_T0, session_close=session_close)
    value, status, _ = compute_time_until_session_close(context)
    assert status == "OK"
    assert value == Decimal(7200)


def test_daily_position_at_midday() -> None:
    evaluation_time = _T0 + timedelta(hours=12)
    context = _context(evaluation_time)
    value, status, _ = compute_daily_position(context)
    assert status == "OK"
    assert value == Decimal("0.5")


def test_weekly_position_on_monday_midnight_is_zero() -> None:
    context = _context(_T0)
    value, status, _ = compute_weekly_position(context)
    assert status == "OK"
    assert value == Decimal("0")


def test_weekly_position_on_wednesday() -> None:
    evaluation_time = _T0 + timedelta(days=2)  # Wednesday 00:00
    context = _context(evaluation_time)
    value, status, _ = compute_weekly_position(context)
    assert status == "OK"
    assert value == Decimal(2) / Decimal(7)


def test_monthly_position_on_first_of_month_is_zero() -> None:
    context = _context(datetime(2026, 1, 1, tzinfo=UTC))
    value, status, _ = compute_monthly_position(context)
    assert status == "OK"
    assert value == Decimal("0")


def test_monthly_position_midway_through_january() -> None:
    evaluation_time = datetime(2026, 1, 16, tzinfo=UTC)  # 15 days into a 31-day month
    context = _context(evaluation_time)
    value, status, _ = compute_monthly_position(context)
    assert status == "OK"
    assert value == Decimal(15) / Decimal(31)


def test_temporal_features_resolve_through_engine() -> None:
    context = _context(
        _T0 + timedelta(hours=4),
        session_open=_T0,
        session_close=_T0 + timedelta(hours=8),
    )
    for feature_id in (
        "FM-TEMP-001",
        "FM-TEMP-002",
        "FM-TEMP-003",
        "FM-TEMP-004",
        "FM-TEMP-005",
        "FM-TEMP-006",
    ):
        result = compute_feature(feature_id=feature_id, version="v1", context=context)
        assert result.status == "OK", feature_id
