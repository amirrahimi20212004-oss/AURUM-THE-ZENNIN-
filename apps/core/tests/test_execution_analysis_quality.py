"""`execution_analysis.quality` tests. Pure functions — no database
required.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.execution_analysis.models import TradeExecutionRecord
from aurum_core.execution_analysis.quality import (
    compute_average_commission_r,
    compute_average_edge_retained_pct,
    compute_average_total_execution_cost_r,
    compute_cost_distribution,
    compute_execution_quality_stats,
    compute_execution_stability,
    compute_fill_consistency,
    compute_slippage_stats,
    compute_spread_stats,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _record(index: int, **overrides: object) -> TradeExecutionRecord:
    base: dict[str, object] = {
        "trade_reference": f"t{index}",
        "strategy_id": "strat-a",
        "direction": "long",
        "entry_time": _T0,
        "exit_time": _T0,
        "net_r": Decimal("1"),
        "actual_entry": Decimal("2000"),
    }
    base.update(overrides)
    return TradeExecutionRecord(**base)  # type: ignore[arg-type]


# --- slippage / spread stats ------------------------------------------------------


def test_slippage_stats_average_median_worst_best() -> None:
    records = [
        _record(0, slippage_cost_r=Decimal("0.01")),
        _record(1, slippage_cost_r=Decimal("0.03")),
        _record(2, slippage_cost_r=Decimal("0.02")),
    ]
    average, median, worst, best = compute_slippage_stats(records)
    assert average == Decimal("0.02")
    assert median == Decimal("0.02")
    assert worst == Decimal("0.03")
    assert best == Decimal("0.01")


def test_slippage_stats_none_with_no_known_values() -> None:
    assert compute_slippage_stats([_record(0)]) == (None, None, None, None)


def test_slippage_stats_on_empty_list() -> None:
    assert compute_slippage_stats([]) == (None, None, None, None)


def test_spread_stats() -> None:
    records = [
        _record(0, spread_cost_r=Decimal("0.02")),
        _record(1, spread_cost_r=Decimal("0.04")),
    ]
    average, median = compute_spread_stats(records)
    assert average == Decimal("0.03")
    assert median == Decimal("0.03")


# --- cost distribution -------------------------------------------------------------


def test_cost_distribution_buckets_by_range() -> None:
    records = [
        _record(i, commission_cost_r=Decimal(str(i * Decimal("0.1"))))
        for i in range(10)
    ]
    distribution = compute_cost_distribution(records)
    assert sum(distribution.values()) == 10
    assert "unknown" not in distribution


def test_cost_distribution_marks_unknown_costs() -> None:
    records = [_record(0, commission_cost_r=Decimal("0.05")), _record(1)]
    distribution = compute_cost_distribution(records)
    assert distribution.get("unknown") == 1


def test_cost_distribution_on_empty_list() -> None:
    assert compute_cost_distribution([]) == {}


def test_cost_distribution_all_unknown() -> None:
    assert compute_cost_distribution([_record(0), _record(1)]) == {"unknown": 2}


def test_cost_distribution_identical_costs_single_bucket() -> None:
    records = [_record(i, commission_cost_r=Decimal("0.05")) for i in range(5)]
    distribution = compute_cost_distribution(records)
    assert distribution == {"0.05": 5}


def test_cost_distribution_rejects_non_positive_bucket_count() -> None:
    with pytest.raises(ValueError, match="bucket_count"):
        compute_cost_distribution([], bucket_count=0)


# --- fill consistency ---------------------------------------------------------------


def test_fill_consistency_fully_filled() -> None:
    records = [
        _record(0, requested_size=Decimal("1"), filled_size=Decimal("1")),
        _record(1, requested_size=Decimal("2"), filled_size=Decimal("2")),
    ]
    assert compute_fill_consistency(records) == Decimal("1")


def test_fill_consistency_partial_fill() -> None:
    records = [
        _record(0, requested_size=Decimal("1"), filled_size=Decimal("1")),
        _record(1, requested_size=Decimal("2"), filled_size=Decimal("1")),
    ]
    assert compute_fill_consistency(records) == Decimal("0.5")


def test_fill_consistency_none_without_size_data() -> None:
    assert compute_fill_consistency([_record(0)]) is None


# --- execution stability ------------------------------------------------------------


def test_execution_stability_perfectly_uniform_cost_is_one() -> None:
    records = [_record(i, commission_cost_r=Decimal("0.05")) for i in range(10)]
    assert compute_execution_stability(records) == Decimal("1")


def test_execution_stability_none_below_two_known_records() -> None:
    assert (
        compute_execution_stability([_record(0, commission_cost_r=Decimal("0.05"))])
        is None
    )


def test_execution_stability_none_on_empty_list() -> None:
    assert compute_execution_stability([]) is None


def test_execution_stability_lower_with_high_variance() -> None:
    stable = [_record(i, commission_cost_r=Decimal("0.05")) for i in range(10)]
    volatile = [
        _record(i, commission_cost_r=Decimal("0.01") if i % 2 == 0 else Decimal("0.5"))
        for i in range(10)
    ]
    stable_score = compute_execution_stability(stable)
    volatile_score = compute_execution_stability(volatile)
    assert stable_score is not None and volatile_score is not None
    assert stable_score > volatile_score


# --- averages powering reports.py rankings ------------------------------------------


def test_average_commission_r() -> None:
    records = [
        _record(0, commission_cost_r=Decimal("0.02")),
        _record(1, commission_cost_r=Decimal("0.04")),
    ]
    assert compute_average_commission_r(records) == Decimal("0.03")


def test_average_total_execution_cost_r() -> None:
    records = [
        _record(0, spread_cost_r=Decimal("0.02"), commission_cost_r=Decimal("0.02")),
        _record(1, spread_cost_r=Decimal("0.04"), commission_cost_r=Decimal("0.04")),
    ]
    assert compute_average_total_execution_cost_r(records) == Decimal("0.06")


def test_average_edge_retained_pct() -> None:
    records = [
        _record(0, net_r=Decimal("1"), commission_cost_r=Decimal("0")),
        _record(1, net_r=Decimal("0.5"), commission_cost_r=Decimal("0.5")),
    ]
    result = compute_average_edge_retained_pct(records)
    assert result is not None


# --- full assembly / evidence grading ------------------------------------------------


def test_compute_execution_quality_stats_insufficient_sample() -> None:
    records = [_record(i, slippage_cost_r=Decimal("0.01")) for i in range(5)]
    stats = compute_execution_quality_stats(records)
    assert stats.evidence_grade == "INSUFFICIENT_SAMPLE"
    assert stats.sample_count == 5
    assert stats.resolved_count == 5


def test_compute_execution_quality_stats_supported() -> None:
    records = [_record(i, slippage_cost_r=Decimal("0.01")) for i in range(30)]
    stats = compute_execution_quality_stats(records)
    assert stats.evidence_grade == "SUPPORTED"


def test_compute_execution_quality_stats_on_empty_dataset() -> None:
    stats = compute_execution_quality_stats([])
    assert stats.sample_count == 0
    assert stats.resolved_count == 0
    assert stats.average_slippage_r is None
    assert stats.cost_distribution == {}
    assert stats.evidence_grade == "INSUFFICIENT_SAMPLE"
