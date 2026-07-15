"""`execution_analysis.reports` tests. Pure functions — no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.execution_analysis.models import TradeExecutionRecord
from aurum_core.execution_analysis.reports import (
    compute_confidence_bucket_execution_report,
    compute_instrument_execution_report,
    compute_regime_execution_report,
    compute_risk_profile_execution_report,
    compute_session_execution_report,
    compute_strategy_execution_report,
    compute_time_window_execution_report,
    compute_weekday_execution_report,
    find_best_edge_retention,
    find_highest_cost_strategies,
    find_highest_execution_quality,
    find_largest_commission_impact,
    find_largest_slippage_events,
    find_largest_spread_impact,
    find_lowest_cost_strategies,
    find_lowest_execution_quality,
    find_worst_edge_retention,
    generate_execution_attribution_report,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _record(index: int, **overrides: object) -> TradeExecutionRecord:
    base: dict[str, object] = {
        "trade_reference": f"t{index}",
        "strategy_id": "strat-a",
        "direction": "long",
        "entry_time": _T0 + timedelta(minutes=index),
        "exit_time": _T0 + timedelta(minutes=index),
        "net_r": Decimal("1"),
        "actual_entry": Decimal("2000"),
    }
    base.update(overrides)
    return TradeExecutionRecord(**base)  # type: ignore[arg-type]


def _uniform_group(
    strategy_id: str, n: int, *, start_index: int, cost: Decimal
) -> list[TradeExecutionRecord]:
    return [
        _record(
            start_index + i,
            strategy_id=strategy_id,
            spread_cost_r=cost,
            commission_cost_r=cost,
        )
        for i in range(n)
    ]


# --- conditional reports (one per dimension) -------------------------------------


def test_strategy_execution_report_groups_by_strategy() -> None:
    records = [_record(0, strategy_id="a"), _record(1, strategy_id="b")]
    report = compute_strategy_execution_report(records)
    assert {g.group_label for g in report} == {"a", "b"}


def test_regime_execution_report_groups_unknown_separately() -> None:
    records = [
        _record(0, market_regime="bull_trend"),
        _record(1, market_regime=None),
    ]
    report = compute_regime_execution_report(records)
    assert {g.group_label for g in report} == {"bull_trend", "unknown"}


def test_session_execution_report() -> None:
    records = [_record(0, session="london"), _record(1, session="new_york")]
    report = compute_session_execution_report(records)
    assert {g.group_label for g in report} == {"london", "new_york"}


def test_weekday_execution_report() -> None:
    later = _T0 + timedelta(days=4)
    records = [
        _record(0, entry_time=_T0),
        _record(1, entry_time=later, exit_time=later),
    ]
    report = compute_weekday_execution_report(records)
    assert len(report) == 2


def test_instrument_execution_report_defaults_to_unknown() -> None:
    report = compute_instrument_execution_report([_record(0)])
    assert {g.group_label for g in report} == {"unknown"}


def test_confidence_bucket_execution_report() -> None:
    records = [_record(0, expected_probability=Decimal("0.65"))]
    report = compute_confidence_bucket_execution_report(records)
    assert {g.group_label for g in report} == {"0.6"}


def test_risk_profile_execution_report_with_resolver() -> None:
    records = [_record(0, strategy_id="a"), _record(1, strategy_id="b")]
    report = compute_risk_profile_execution_report(
        records, risk_profile_of=lambda r: "x" if r.strategy_id == "a" else "y"
    )
    assert {g.group_label for g in report} == {"x", "y"}


def test_time_window_execution_report() -> None:
    records = [_record(0)]
    report = compute_time_window_execution_report(records)
    assert len(report) == 1


# --- ranking: cost / edge retention / execution quality ---------------------------


def test_find_highest_and_lowest_cost_strategies() -> None:
    cheap = _uniform_group("cheap", 30, start_index=0, cost=Decimal("0.01"))
    expensive = _uniform_group("expensive", 30, start_index=30, cost=Decimal("0.5"))
    grouped = compute_strategy_execution_report(cheap + expensive)

    highest = find_highest_cost_strategies(grouped, top_n=1)
    lowest = find_lowest_cost_strategies(grouped, top_n=1)

    assert highest[0].group_label == "expensive"
    assert lowest[0].group_label == "cheap"


def test_find_best_and_worst_edge_retention() -> None:
    good = [
        _record(
            i, strategy_id="good", net_r=Decimal("1"), commission_cost_r=Decimal("0.01")
        )
        for i in range(30)
    ]
    bad = [
        _record(
            30 + i,
            strategy_id="bad",
            net_r=Decimal("0.5"),
            commission_cost_r=Decimal("0.5"),
        )
        for i in range(30)
    ]
    grouped = compute_strategy_execution_report(good + bad)

    best = find_best_edge_retention(grouped, top_n=1)
    worst = find_worst_edge_retention(grouped, top_n=1)

    assert best[0].group_label == "good"
    assert worst[0].group_label == "bad"


def test_find_highest_and_lowest_execution_quality() -> None:
    stable = _uniform_group("stable", 30, start_index=0, cost=Decimal("0.05"))
    volatile = [
        _record(
            30 + i,
            strategy_id="volatile",
            commission_cost_r=Decimal("0.01") if i % 2 == 0 else Decimal("1"),
        )
        for i in range(30)
    ]
    grouped = compute_strategy_execution_report(stable + volatile)

    highest = find_highest_execution_quality(grouped, top_n=1)
    lowest = find_lowest_execution_quality(grouped, top_n=1)

    assert highest[0].group_label == "stable"
    assert lowest[0].group_label == "volatile"


def test_ranking_excludes_none_rank_values() -> None:
    """`average_total_execution_cost_r` is `None` with no known cost
    component at all — that group must never appear in a cost ranking.
    `average_edge_retained_pct` is separately `None` only when `gross_r`
    is exactly zero (here, `net_r=0` with no commission/financing known
    means `gross_r == 0` too) — a different, deliberately distinct
    scenario, proving the two rankings' `None`-exclusion independently."""
    no_known_cost = [_record(0, strategy_id="tiny", net_r=Decimal("1"))]
    grouped = compute_strategy_execution_report(no_known_cost)
    assert find_highest_cost_strategies(grouped) == ()

    zero_net_r = [_record(0, strategy_id="zero", net_r=Decimal("0"))]
    grouped_zero = compute_strategy_execution_report(zero_net_r)
    assert find_best_edge_retention(grouped_zero) == ()


# --- ranking: single-trade "largest event" reports --------------------------------


def test_find_largest_slippage_events() -> None:
    records = [
        _record(0, slippage_cost_r=Decimal("0.01")),
        _record(1, slippage_cost_r=Decimal("0.5")),
        _record(2, slippage_cost_r=Decimal("0.02")),
    ]
    largest = find_largest_slippage_events(records, top_n=1)
    assert largest[0].trade_reference == "t1"
    assert largest[0].rank_value == Decimal("0.5")


def test_find_largest_commission_impact() -> None:
    records = [
        _record(0, commission_cost_r=Decimal("0.01")),
        _record(1, commission_cost_r=Decimal("0.3")),
    ]
    largest = find_largest_commission_impact(records, top_n=1)
    assert largest[0].trade_reference == "t1"


def test_find_largest_spread_impact() -> None:
    records = [
        _record(0, spread_cost_r=Decimal("0.01")),
        _record(1, spread_cost_r=Decimal("0.2")),
    ]
    largest = find_largest_spread_impact(records, top_n=1)
    assert largest[0].trade_reference == "t1"


def test_largest_events_use_absolute_magnitude() -> None:
    """A large *favourable* slippage figure (negative, per `quality.
    compute_slippage_stats`'s own honesty note) is exactly as notable
    an event as a large adverse one."""
    records = [
        _record(0, slippage_cost_r=Decimal("0.01")),
        _record(1, slippage_cost_r=Decimal("-0.4")),
    ]
    largest = find_largest_slippage_events(records, top_n=1)
    assert largest[0].trade_reference == "t1"
    assert largest[0].rank_value == Decimal("0.4")


def test_largest_events_on_empty_list() -> None:
    assert find_largest_slippage_events([]) == ()


# --- full assembly ----------------------------------------------------------------


def test_generate_execution_attribution_report_assembles_every_sub_report() -> None:
    records = [
        _record(i, spread_cost_r=Decimal("0.02"), commission_cost_r=Decimal("0.01"))
        for i in range(40)
    ]
    report = generate_execution_attribution_report(records)
    assert report.overall.sample_count == 40
    assert isinstance(report.strategy_dependency, tuple)
    assert isinstance(report.regime_dependency, tuple)
    assert isinstance(report.session_dependency, tuple)
    assert isinstance(report.weekday_dependency, tuple)
    assert isinstance(report.instrument_dependency, tuple)
    assert isinstance(report.confidence_bucket_dependency, tuple)
    assert isinstance(report.risk_profile_dependency, tuple)
    assert isinstance(report.time_window_dependency, tuple)
    assert isinstance(report.highest_execution_quality, tuple)
    assert isinstance(report.lowest_execution_quality, tuple)
    assert isinstance(report.highest_cost_strategies, tuple)
    assert isinstance(report.lowest_cost_strategies, tuple)
    assert isinstance(report.best_edge_retention, tuple)
    assert isinstance(report.worst_edge_retention, tuple)
    assert isinstance(report.largest_slippage_events, tuple)
    assert isinstance(report.largest_commission_impact, tuple)
    assert isinstance(report.largest_spread_impact, tuple)


def test_generate_execution_attribution_report_on_empty_input_never_raises() -> None:
    report = generate_execution_attribution_report([])
    assert report.overall.sample_count == 0
    assert report.strategy_dependency == ()
    assert report.highest_cost_strategies == ()
    assert report.largest_slippage_events == ()
