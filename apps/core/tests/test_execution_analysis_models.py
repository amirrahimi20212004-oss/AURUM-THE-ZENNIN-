"""`execution_analysis.models` validation tests. Pure functions — no
database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.execution_analysis.models import TradeExecutionRecord

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _record(**overrides: object) -> TradeExecutionRecord:
    base: dict[str, object] = {
        "trade_reference": "t1",
        "strategy_id": "strat-a",
        "direction": "long",
        "entry_time": _T0,
        "exit_time": _T0 + timedelta(hours=1),
        "net_r": Decimal("1"),
        "actual_entry": Decimal("2000"),
    }
    base.update(overrides)
    return TradeExecutionRecord(**base)  # type: ignore[arg-type]


def test_record_with_only_required_fields() -> None:
    record = _record()
    assert record.strategy_id == "strat-a"
    assert record.risk_per_unit is None
    assert record.expected_entry is None


def test_rejects_empty_trade_reference() -> None:
    with pytest.raises(ValueError, match="trade_reference"):
        _record(trade_reference="")


def test_rejects_empty_strategy_id() -> None:
    with pytest.raises(ValueError, match="strategy_id"):
        _record(strategy_id="   ")


def test_rejects_invalid_direction() -> None:
    with pytest.raises(ValueError, match="direction"):
        _record(direction="sideways")


def test_rejects_naive_entry_time() -> None:
    with pytest.raises(ValueError, match="entry_time"):
        _record(entry_time=datetime(2026, 1, 5, 12, 0))


def test_rejects_naive_exit_time() -> None:
    with pytest.raises(ValueError, match="exit_time"):
        _record(exit_time=datetime(2026, 1, 5, 13, 0))


def test_rejects_exit_time_before_entry_time() -> None:
    with pytest.raises(ValueError, match="exit_time"):
        _record(exit_time=_T0 - timedelta(hours=1))


def test_accepts_missing_exit_time() -> None:
    record = _record(exit_time=None)
    assert record.exit_time is None


def test_rejects_non_positive_risk_per_unit() -> None:
    with pytest.raises(ValueError, match="risk_per_unit"):
        _record(risk_per_unit=Decimal("0"))


def test_rejects_negative_risk_per_unit() -> None:
    with pytest.raises(ValueError, match="risk_per_unit"):
        _record(risk_per_unit=Decimal("-5"))


def test_accepts_positive_risk_per_unit() -> None:
    record = _record(risk_per_unit=Decimal("10"))
    assert record.risk_per_unit == Decimal("10")


def test_rejects_filled_size_exceeding_requested_size() -> None:
    with pytest.raises(ValueError, match="filled_size"):
        _record(requested_size=Decimal("1"), filled_size=Decimal("2"))


def test_accepts_filled_size_equal_to_requested_size() -> None:
    record = _record(requested_size=Decimal("1"), filled_size=Decimal("1"))
    assert record.filled_size == Decimal("1")


def test_accepts_partial_filled_size() -> None:
    """Partial fills are not modelled by this platform's own execution
    engines (`docs/11` §6), but this module does not crash on a
    hypothetical partial-fill-shaped input."""
    record = _record(requested_size=Decimal("2"), filled_size=Decimal("1"))
    assert record.filled_size == Decimal("1")


def test_rejects_expected_probability_outside_unit_interval() -> None:
    with pytest.raises(ValueError, match="expected_probability"):
        _record(expected_probability=Decimal("1.5"))


def test_accepts_boundary_expected_probability() -> None:
    assert _record(expected_probability=Decimal("0")).expected_probability == Decimal(
        "0"
    )
    assert _record(expected_probability=Decimal("1")).expected_probability == Decimal(
        "1"
    )
