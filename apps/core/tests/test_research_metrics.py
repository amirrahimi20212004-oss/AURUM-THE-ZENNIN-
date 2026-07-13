"""`research.metrics.compute_metrics` — deterministic metric correctness
(task scope item 6). Pure, no database required.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.research.execution import TradeResult
from aurum_core.research.metrics import (
    compute_metrics,
    compute_r_multiple_distribution,
    compute_regime_breakdown,
    compute_sharpe_ratio,
    compute_strategy_breakdown,
    max_drawdown,
)

_T = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _trade(
    *,
    outcome: str,
    r_multiple: Decimal | None,
    mae: Decimal | None = None,
    mfe: Decimal | None = None,
    bars: int = 3,
    strategy_id: str = "s",
    regime_record_ref: str | None = None,
) -> TradeResult:
    return TradeResult(
        correlation_id="c",
        candidate_params_hash="h",
        strategy_id=strategy_id,
        strategy_version="v1",
        regime_record_ref=regime_record_ref,
        direction="long",
        outcome=outcome,  # type: ignore[arg-type]
        entry_fill_price=Decimal("1900") if outcome != "EXPIRED_UNFILLED" else None,
        exit_price=(
            Decimal("1900") + (r_multiple * 5) if r_multiple is not None else None
        ),
        entry_time=_T,
        exit_time=_T,
        r_multiple=r_multiple,
        mae=mae,
        mfe=mfe,
        is_frictionless=False,
        source_candle_ids=tuple(f"c{i}" for i in range(bars)),
    )


def test_win_rate_and_average_r() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("2")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("2")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
    ]
    metrics = compute_metrics(trades)
    assert metrics.closed_trade_count == 4
    assert metrics.win_rate == Decimal("0.5")
    assert metrics.average_r == Decimal("0.5")  # (2 - 1 + 2 - 1) / 4
    assert metrics.expectancy == metrics.average_r


def test_profit_factor() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("3")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
    ]
    metrics = compute_metrics(trades)
    assert metrics.profit_factor == Decimal("3")  # 3 / 1


def test_profit_factor_is_none_when_no_losses() -> None:
    trades = [_trade(outcome="CLOSED_TARGET", r_multiple=Decimal("2"))]
    metrics = compute_metrics(trades)
    assert metrics.profit_factor is None


def test_max_drawdown_tracks_peak_to_trough() -> None:
    r_multiples = (Decimal("2"), Decimal("-3"), Decimal("1"), Decimal("-1"))
    # cumulative: 2, -1, 0, -1 ; peak: 2,2,2,2 ; dd: 0,3,2,3
    assert max_drawdown(r_multiples) == Decimal("3")


def test_max_consecutive_wins_and_losses() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1")),
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1")),
    ]
    metrics = compute_metrics(trades)
    assert metrics.max_consecutive_wins == 2
    assert metrics.max_consecutive_losses == 3


def test_expired_and_unresolved_counts_tracked_separately_from_closed() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1")),
        _trade(outcome="EXPIRED_UNFILLED", r_multiple=None),
        _trade(outcome="UNRESOLVED_DATA_ENDED", r_multiple=None),
    ]
    metrics = compute_metrics(trades)
    assert metrics.trade_count == 3
    assert metrics.closed_trade_count == 1
    assert metrics.expired_unfilled_count == 1
    assert metrics.unresolved_data_ended_count == 1


def test_no_trade_and_veto_counts_pass_through() -> None:
    metrics = compute_metrics([], no_trade_count=7, risk_veto_count=2)
    assert metrics.no_trade_count == 7
    assert metrics.risk_veto_count == 2
    assert metrics.trade_count == 0
    assert metrics.win_rate is None


def test_exposure_computed_against_total_bars_in_range() -> None:
    trades = [_trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1"), bars=5)]
    metrics = compute_metrics(trades, total_bars_in_range=20)
    assert metrics.exposure == Decimal("5") / Decimal("20")


def test_exposure_is_none_without_total_bars() -> None:
    trades = [_trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1"))]
    metrics = compute_metrics(trades)
    assert metrics.exposure is None


def test_average_mae_mfe() -> None:
    trades = [
        _trade(
            outcome="CLOSED_TARGET",
            r_multiple=Decimal("1"),
            mae=Decimal("2"),
            mfe=Decimal("4"),
        ),
        _trade(
            outcome="CLOSED_STOP",
            r_multiple=Decimal("-1"),
            mae=Decimal("4"),
            mfe=Decimal("1"),
        ),
    ]
    metrics = compute_metrics(trades)
    assert metrics.average_mae == Decimal("3")
    assert metrics.average_mfe == Decimal("2.5")


def test_r_multiples_tuple_is_exposed_for_downstream_resampling() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
    ]
    metrics = compute_metrics(trades)
    assert metrics.r_multiples == (Decimal("1"), Decimal("-1"))


# --- Milestone 11 Part C: Sharpe, recovery factor, breakdowns, distribution --


def test_sharpe_ratio_none_below_two_observations() -> None:
    assert compute_sharpe_ratio((Decimal("1"),)) is None
    assert compute_sharpe_ratio(()) is None


def test_sharpe_ratio_none_when_zero_variance() -> None:
    assert compute_sharpe_ratio((Decimal("1"), Decimal("1"), Decimal("1"))) is None


def test_sharpe_ratio_matches_hand_computed_value() -> None:
    # r = [1, 3]; mean = 2; sample variance (ddof=1) = ((1-2)^2+(3-2)^2)/1 = 2
    # stdev = sqrt(2); sharpe = 2 / sqrt(2) = sqrt(2)
    result = compute_sharpe_ratio((Decimal("1"), Decimal("3")))
    assert result is not None
    assert result == Decimal(2) / Decimal(2).sqrt()


def test_sharpe_ratio_present_on_compute_metrics_output() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("1")),
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("3")),
    ]
    metrics = compute_metrics(trades)
    assert metrics.sharpe_ratio == compute_sharpe_ratio(metrics.r_multiples)


def test_recovery_factor_is_net_r_over_max_drawdown() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("2")),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1")),
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("3")),
    ]
    metrics = compute_metrics(trades)
    net_r = Decimal("2") - Decimal("1") + Decimal("3")
    assert metrics.max_drawdown_r is not None
    assert metrics.recovery_factor == net_r / metrics.max_drawdown_r


def test_recovery_factor_none_when_no_drawdown() -> None:
    # A single winning trade never draws down from its own peak.
    trades = [_trade(outcome="CLOSED_TARGET", r_multiple=Decimal("2"))]
    metrics = compute_metrics(trades)
    assert metrics.max_drawdown_r == Decimal("0")
    assert metrics.recovery_factor is None


def test_strategy_breakdown_groups_independently() -> None:
    trades = [
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("2"), strategy_id="a"),
        _trade(outcome="CLOSED_STOP", r_multiple=Decimal("-1"), strategy_id="a"),
        _trade(outcome="CLOSED_TARGET", r_multiple=Decimal("5"), strategy_id="b"),
    ]
    breakdown = compute_strategy_breakdown(trades)
    assert set(breakdown.keys()) == {"a", "b"}
    assert breakdown["a"].closed_trade_count == 2
    assert breakdown["b"].closed_trade_count == 1
    assert breakdown["b"].average_r == Decimal("5")


def test_regime_breakdown_groups_by_resolved_label() -> None:
    trades = [
        _trade(
            outcome="CLOSED_TARGET", r_multiple=Decimal("1"), regime_record_ref="ref-1"
        ),
        _trade(
            outcome="CLOSED_STOP", r_multiple=Decimal("-1"), regime_record_ref="ref-2"
        ),
        _trade(
            outcome="CLOSED_TARGET", r_multiple=Decimal("2"), regime_record_ref=None
        ),
    ]
    breakdown = compute_regime_breakdown(
        trades, regime_by_ref={"ref-1": "bull_trend", "ref-2": "bull_trend"}
    )
    assert set(breakdown.keys()) == {"bull_trend", "unknown"}
    assert breakdown["bull_trend"].closed_trade_count == 2
    assert breakdown["unknown"].closed_trade_count == 1


def test_regime_breakdown_falls_back_to_unknown_for_unresolved_ref() -> None:
    trades = [
        _trade(
            outcome="CLOSED_TARGET",
            r_multiple=Decimal("1"),
            regime_record_ref="ref-missing",
        ),
    ]
    breakdown = compute_regime_breakdown(trades, regime_by_ref={})
    assert set(breakdown.keys()) == {"unknown"}


def test_r_multiple_distribution_buckets_deterministically() -> None:
    r_multiples = (Decimal("-0.6"), Decimal("-0.1"), Decimal("0.1"), Decimal("0.6"))
    distribution = compute_r_multiple_distribution(
        r_multiples, bucket_width=Decimal("0.5")
    )
    assert distribution == {"-1.0": 1, "-0.5": 1, "0.0": 1, "0.5": 1}


def test_r_multiple_distribution_rejects_nonpositive_bucket_width() -> None:
    import pytest

    with pytest.raises(ValueError, match="bucket_width"):
        compute_r_multiple_distribution((Decimal("1"),), bucket_width=Decimal("0"))


def test_r_multiple_distribution_is_deterministic_across_calls() -> None:
    r_multiples = tuple(Decimal(i) / Decimal(3) for i in range(-10, 11))
    first = compute_r_multiple_distribution(r_multiples)
    second = compute_r_multiple_distribution(r_multiples)
    assert first == second
