"""`portfolio.concentration` tests -- pure functions, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.portfolio.concentration import compute_concentration


def test_single_strategy_is_fully_concentrated() -> None:
    report = compute_concentration({"only": Decimal(1)}, ceiling=Decimal("0.6"))
    assert report.herfindahl_index == Decimal(1)
    assert report.breached is True


def test_equal_weight_two_strategies_below_ceiling() -> None:
    report = compute_concentration(
        {"a": Decimal("0.5"), "b": Decimal("0.5")}, ceiling=Decimal("0.6")
    )
    assert report.herfindahl_index == Decimal("0.5")
    assert report.breached is False


def test_four_equal_strategies_are_well_diversified() -> None:
    weights = {f"s{i}": Decimal("0.25") for i in range(4)}
    report = compute_concentration(weights, ceiling=Decimal("0.6"))
    assert report.herfindahl_index == Decimal("0.25")
    assert report.breached is False


def test_empty_weights_rejected() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        compute_concentration({}, ceiling=Decimal("0.6"))


def test_report_never_raises_or_blocks_on_breach() -> None:
    """Concentration is reported, never enforced -- computing a report
    over a fully-concentrated single-strategy portfolio must not raise
    (no portfolio veto exists this milestone)."""
    report = compute_concentration({"only": Decimal(1)}, ceiling=Decimal("0.6"))
    assert report is not None
