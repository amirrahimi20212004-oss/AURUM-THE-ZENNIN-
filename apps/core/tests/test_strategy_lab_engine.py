"""Strategy Lab execution engine: hand-computed cases for every fill and
exit rule (DOC-11 inheritance plus the lab's fill-bar and ambiguity
bounds). Each expected number is derived by hand in the test."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

from aurum_core.strategy_lab.data.bars import NS_PER_SECOND, BarSeries
from aurum_core.strategy_lab.engine.orders import CostModel, ExitPolicy, Signal
from aurum_core.strategy_lab.engine.simulator import Simulator

ZERO = CostModel(
    name="zero", spread=0.0, slippage_per_side=0.0, commission_per_side=0.0
)


def make_bars(
    rows: list[tuple[float, float, float, float]],
    *,
    start: str = "2024-01-08T14:00:00+00:00",
    tf: int = 300,
    spread: list[float] | None = None,
    times: list[str] | None = None,
) -> BarSeries:
    o, h, lo, c = (np.asarray(x, dtype=np.float64) for x in zip(*rows, strict=True))
    if times is None:
        t0 = int(datetime.fromisoformat(start).timestamp()) * NS_PER_SECOND
        open_ns = t0 + np.arange(len(rows), dtype=np.int64) * tf * NS_PER_SECOND
    else:
        open_ns = np.asarray(
            [
                int(datetime.fromisoformat(t).astimezone(UTC).timestamp())
                * NS_PER_SECOND
                for t in times
            ],
            dtype=np.int64,
        )
    return BarSeries(
        instrument="T",
        contract_type="spot",
        timeframe_seconds=tf,
        open_ns=open_ns,
        open=o,
        high=h,
        low=lo,
        close=c,
        volume=np.full(len(rows), 100.0),
        volume_type="real_volume",
        spread=None if spread is None else np.asarray(spread, dtype=np.float64),
        price_decimals=2,
    )


FLAT = (100.0, 100.2, 99.8, 100.0)


def test_market_entry_fills_at_next_open_never_on_decision_bar() -> None:
    b = make_bars(
        [
            FLAT,
            (100.5, 100.7, 100.3, 100.6),
            (100.6, 100.8, 100.4, 100.7),
            (101.0, 101.1, 100.9, 101.0),
        ]
    )
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=95.0)], ExitPolicy(max_hold_bars=2), ZERO
    )
    (t,) = res.trades
    assert t.fill_index == 1 and t.entry_price == 100.5
    assert t.exit_index == 3 and t.exit_reason == "time" and t.exit_price == 101.0
    assert t.r_net == pytest.approx((101.0 - 100.5) / (100.5 - 95.0))


def test_stop_entry_that_gaps_through_fills_at_the_worse_open() -> None:
    b = make_bars([FLAT, (102.0, 102.5, 101.8, 102.2), FLAT, FLAT])
    res = Simulator(b).run(
        [Signal(0, 1, "stop", stop_price=99.0, entry_price=101.0)],
        ExitPolicy(max_hold_bars=1),
        ZERO,
    )
    assert res.trades[0].entry_price == 102.0


def test_limit_entry_needs_price_to_trade_through_the_level() -> None:
    touch = make_bars([FLAT, (99.5, 99.8, 99.0, 99.4), FLAT])
    res = Simulator(touch).run(
        [Signal(0, 1, "limit", stop_price=98.0, entry_price=99.0)],
        ExitPolicy(max_hold_bars=1),
        ZERO,
    )
    assert res.trades == [] and res.n_expired_unfilled == 1
    through = make_bars([FLAT, (99.5, 99.8, 98.9, 99.4), FLAT])
    res = Simulator(through).run(
        [Signal(0, 1, "limit", stop_price=98.0, entry_price=99.0)],
        ExitPolicy(max_hold_bars=1),
        ZERO,
    )
    assert res.trades[0].entry_price == 99.0


def test_stop_and_target_in_one_bar_is_bounded_not_guessed() -> None:
    # Fill at 100 (bar 1 open), stop 98 -> risk 2, target 1R = 102.
    b = make_bars(
        [FLAT, (100.0, 100.5, 99.8, 100.2), (100.2, 102.5, 97.5, 100.0), FLAT]
    )
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=98.0)], ExitPolicy(target_r=1.0), ZERO
    )
    (t,) = res.trades
    assert t.ambiguous
    assert t.exit_reason == "stop" and t.r_net == pytest.approx(-1.0)
    assert t.r_optimistic == pytest.approx(1.0)


def test_fill_bar_stop_is_conservatively_taken_for_stop_entries() -> None:
    # Stop entry at 101 fills inside bar 1, whose low (99.5) is below the stop (100):
    # the low may have come after the fill, so the conservative bound stops out on bar 1.
    b = make_bars(
        [FLAT, (100.5, 101.5, 99.5, 101.0), (101.0, 103.5, 100.5, 103.0), FLAT]
    )
    res = Simulator(b).run(
        [Signal(0, 1, "stop", stop_price=100.0, entry_price=101.0)],
        ExitPolicy(target_r=2.0),
        ZERO,
    )
    (t,) = res.trades
    assert (
        t.exit_index == 1 and t.exit_reason == "stop" and t.r_net == pytest.approx(-1.0)
    )
    assert t.r_optimistic == pytest.approx(2.0) and t.ambiguous


def test_target_never_fills_better_than_its_own_price() -> None:
    b = make_bars(
        [FLAT, (100.0, 100.4, 99.6, 100.0), (102.0, 102.4, 101.5, 102.0), FLAT]
    )
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=99.0)], ExitPolicy(target_r=1.0), ZERO
    )
    assert res.trades[0].exit_price == 101.0 and res.trades[0].r_net == pytest.approx(
        1.0
    )


def test_stop_gapped_through_exits_at_the_open() -> None:
    b = make_bars([FLAT, (100.0, 100.4, 99.6, 100.0), (98.0, 98.4, 97.5, 98.0), FLAT])
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=99.0)], ExitPolicy(target_r=5.0), ZERO
    )
    assert res.trades[0].exit_price == 98.0 and res.trades[0].r_net == pytest.approx(
        -2.0
    )


def test_session_close_exit_is_dst_correct() -> None:
    # 2024-01-08 is winter: NY cash closes 16:00 EST = 21:00 UTC.
    rows = [FLAT] * 12
    b = make_bars(rows, start="2024-01-08T20:30:00+00:00")
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=90.0)],
        ExitPolicy(session_close="ny_cash"),
        ZERO,
    )
    t = res.trades[0]
    exit_time = datetime.fromtimestamp(t.exit_ns / 1e9, tz=UTC)
    assert (
        t.exit_reason == "session_close"
        and exit_time.hour == 21
        and exit_time.minute == 0
    )
    # Summer: 2024-07-08, EDT, close at 20:00 UTC.
    b2 = make_bars(rows, start="2024-07-08T19:30:00+00:00")
    t2 = (
        Simulator(b2)
        .run(
            [Signal(0, 1, "market", stop_price=90.0)],
            ExitPolicy(session_close="ny_cash"),
            ZERO,
        )
        .trades[0]
    )
    assert datetime.fromtimestamp(t2.exit_ns / 1e9, tz=UTC).hour == 20


def test_trailing_stop_uses_only_completed_bars() -> None:
    warm = [(100.0, 100.5, 99.5, 100.0)] * 20  # ATR(14) = 1.0
    rows = [
        *warm,
        (100.0, 100.5, 99.5, 100.0),
        (
            100.0,
            110.0,
            99.9,
            110.0,
        ),  # A: closes at 110; its own low must not trip a stop it raised
        (110.0, 110.5, 105.0, 106.0),  # B: trail from A's close (110 - 2 x ATR) is hit
        FLAT,
    ]
    b = make_bars(rows)
    sig = Signal(19, 1, "market", stop_price=97.0)
    t = (
        Simulator(b)
        .run([sig], ExitPolicy(trailing="atr", trailing_atr_multiple=2.0), ZERO)
        .trades[0]
    )
    assert t.exit_index == 22 and t.exit_reason == "trailing_stop"


def test_short_mirrors_long_exactly() -> None:
    long_rows = [FLAT, (100.0, 100.5, 99.8, 100.2), (100.2, 102.5, 97.5, 100.0), FLAT]
    short_rows = [(-o, -lo, -h, -c) for o, h, lo, c in long_rows]
    shifted = [(o + 300, h + 300, lo + 300, c + 300) for o, h, lo, c in short_rows]
    lt = (
        Simulator(make_bars(long_rows))
        .run([Signal(0, 1, "market", stop_price=98.0)], ExitPolicy(target_r=1.0), ZERO)
        .trades[0]
    )
    st = (
        Simulator(make_bars(shifted))
        .run(
            [Signal(0, -1, "market", stop_price=202.0)], ExitPolicy(target_r=1.0), ZERO
        )
        .trades[0]
    )
    assert (lt.r_net, lt.r_optimistic, lt.ambiguous, lt.exit_index) == pytest.approx(
        (st.r_net, st.r_optimistic, st.ambiguous, st.exit_index)
    )


def test_unresolved_trade_is_excluded_and_counted() -> None:
    b = make_bars([FLAT, FLAT, FLAT])
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=90.0)], ExitPolicy(), ZERO
    )
    assert res.trades == [] and res.n_data_ended == 1


def test_overlapping_signal_is_skipped_while_a_position_is_open() -> None:
    b = make_bars([FLAT] * 8)
    sigs = [
        Signal(0, 1, "market", stop_price=90.0),
        Signal(2, 1, "market", stop_price=90.0),
    ]
    res = Simulator(b).run(sigs, ExitPolicy(max_hold_bars=4), ZERO)
    assert len(res.trades) == 1 and res.n_skipped_overlap == 1


def test_oco_bracket_triggered_both_ways_in_one_bar_takes_the_worse_leg() -> None:
    b = make_bars(
        [FLAT, (100.0, 101.5, 98.5, 100.0), (100.0, 100.2, 99.8, 100.0), FLAT]
    )
    sigs = [
        Signal(0, 1, "stop", stop_price=99.0, entry_price=101.0, oco_group="g"),
        Signal(0, -1, "stop", stop_price=101.0, entry_price=99.0, oco_group="g"),
    ]
    res = Simulator(b).run(sigs, ExitPolicy(max_hold_bars=1), ZERO)
    (t,) = res.trades
    assert t.ambiguous and res.n_signals == 1


def test_wrong_side_stop_is_rejected_not_traded() -> None:
    b = make_bars([FLAT, (100.0, 100.2, 99.8, 100.0), FLAT])
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=100.5)], ExitPolicy(max_hold_bars=1), ZERO
    )
    assert res.trades == [] and res.n_rejected_geometry == 1


def test_costs_are_charged_on_the_side_traded() -> None:
    b = make_bars(
        [FLAT, (100.0, 100.4, 99.6, 100.0), FLAT, (101.0, 101.2, 100.8, 101.0)]
    )
    cost = CostModel(
        name="c", spread=0.2, slippage_per_side=0.05, commission_per_side=0.1
    )
    t = (
        Simulator(b)
        .run(
            [Signal(0, 1, "market", stop_price=98.0)], ExitPolicy(max_hold_bars=2), cost
        )
        .trades[0]
    )
    entry, exit_ = 100.0 + 0.1 + 0.05, 101.0 - 0.1 - 0.05
    risk = entry - 98.0
    assert t.entry_price == pytest.approx(entry) and t.exit_price == pytest.approx(
        exit_
    )
    assert t.r_net == pytest.approx((exit_ - entry) / risk - 0.2 / risk)
    assert t.r_gross == pytest.approx((101.0 - 100.0) / (100.0 - 98.0))


def test_market_order_expires_across_a_weekend_gap() -> None:
    times = [
        "2024-01-05T21:50:00+00:00",
        "2024-01-05T21:55:00+00:00",
        "2024-01-07T23:00:00+00:00",
        "2024-01-07T23:05:00+00:00",
    ]
    b = make_bars([FLAT] * 4, times=times)
    res = Simulator(b).run(
        [Signal(1, 1, "market", stop_price=90.0)], ExitPolicy(max_hold_bars=1), ZERO
    )
    assert res.trades == [] and res.n_entry_gap_expired == 1


def test_l2_dataset_uses_its_own_measured_spread() -> None:
    b = make_bars(
        [FLAT, (100.0, 100.4, 99.6, 100.0), FLAT, FLAT], spread=[0.5, 0.5, 0.5, 0.5]
    )
    cost = CostModel(
        name="ignored-spread",
        spread=9.0,
        slippage_per_side=0.0,
        commission_per_side=0.0,
    )
    t = (
        Simulator(b)
        .run(
            [Signal(0, 1, "market", stop_price=98.0)], ExitPolicy(max_hold_bars=1), cost
        )
        .trades[0]
    )
    assert t.entry_price == pytest.approx(100.25)


def test_partial_exit_is_a_weighted_second_leg() -> None:
    # Fill 100, stop 99: half exits at 1R (101) on bar 2, the rest is stopped on bar 3.
    b = make_bars(
        [
            FLAT,
            (100.0, 100.4, 99.6, 100.0),
            (100.5, 101.5, 100.2, 101.0),
            (100.0, 100.2, 98.5, 98.8),
            FLAT,
        ]
    )
    pol = ExitPolicy(target_r=3.0, partial_r=1.0, partial_fraction=0.5)
    t = Simulator(b).run([Signal(0, 1, "market", stop_price=99.0)], pol, ZERO).trades[0]
    assert t.r_net == pytest.approx(0.0)


def test_signal_exit_leaves_at_the_next_open() -> None:
    b = make_bars(
        [
            FLAT,
            (100.0, 100.4, 99.6, 100.0),
            (100.5, 100.8, 100.2, 100.6),
            (101.0, 101.2, 100.8, 101.0),
            FLAT,
        ]
    )
    mask = np.zeros(5, dtype=bool)
    mask[2] = True
    t = (
        Simulator(b)
        .run(
            [Signal(0, 1, "market", stop_price=98.0)],
            ExitPolicy(signal_exit=True),
            ZERO,
            exit_long=mask,
            exit_short=mask,
        )
        .trades[0]
    )
    assert (
        t.exit_index == 3 and t.exit_reason == "signal_exit" and t.exit_price == 101.0
    )


def test_frictionless_runs_are_flagged() -> None:
    b = make_bars([FLAT, FLAT, FLAT])
    res = Simulator(b).run(
        [Signal(0, 1, "market", stop_price=90.0)],
        ExitPolicy(max_hold_bars=1),
        ZERO.scaled(0.0),
    )
    assert res.frictionless


# --- P836 engineering findings E1-E3 (docs/85 §7) ----------------------------


def test_a_resting_order_blocks_later_signals_whether_or_not_it_fills() -> None:
    """E3: a limit that never fills must still occupy the slot while it
    rests. In engine v1 it did not, so a later signal was taken only when
    the earlier order *later* failed to fill — a choice made with future
    prices."""
    up = [FLAT] * 3 + [(100.0, 101.0, 99.9, 100.8)] + [(100.8, 101.2, 100.6, 101.0)] * 8
    bars = make_bars(up)
    resting = Signal(1, 1, "limit", stop_price=98.0, entry_price=99.0, valid_bars=6)
    later = Signal(3, 1, "market", stop_price=99.0)
    res = Simulator(bars).run([resting, later], ExitPolicy(max_hold_bars=2), ZERO)
    assert res.n_expired_unfilled == 1
    assert res.n_skipped_overlap == 1 and res.trades == []
    # Once the resting order has expired, a new decision is free again.
    after = Signal(8, 1, "market", stop_price=99.0)
    res = Simulator(bars).run([resting, after], ExitPolicy(max_hold_bars=2), ZERO)
    assert [t.decision_index for t in res.trades] == [8]


def test_simulator_never_uses_prices_after_a_decision_to_choose_trades() -> None:
    """E3 as a property: rewrite every bar after `cut` and every trade that
    closed before `cut` must be unchanged. Many cuts, long-resting orders:
    the v1 rule fails this (checked when the test was written)."""
    from aurum_core.strategy_lab.strategies import GENERATORS, StrategyContext
    from aurum_core.strategy_lab.synthetic import SyntheticSpec, synthetic_bars

    bars = synthetic_bars(SyntheticSpec(days=30, seed=8))
    other = synthetic_bars(SyntheticSpec(days=30, seed=9, start_price=1500.0))
    gen = GENERATORS["fvg_ce_entry"]
    signals = gen.fn(StrategyContext(bars), gen.resolve({"valid_bars": 48})).signals
    policy = ExitPolicy(target_r=2.0, max_hold_bars=48)

    def closed_before(b: BarSeries, cut: int) -> list[tuple[int, int, int, float]]:
        trades = Simulator(b).run(signals, policy, ZERO).trades
        return [
            (t.decision_index, t.fill_index, t.exit_index, round(t.r_net, 9))
            for t in trades
            if t.exit_index < cut
        ]

    for cut in range(600, len(bars) - 100, 40):
        mutated = BarSeries(
            instrument=bars.instrument,
            contract_type=bars.contract_type,
            timeframe_seconds=bars.timeframe_seconds,
            open_ns=bars.open_ns,
            open=np.r_[bars.open[:cut], other.open[cut:]],
            high=np.r_[bars.high[:cut], other.high[cut:]],
            low=np.r_[bars.low[:cut], other.low[cut:]],
            close=np.r_[bars.close[:cut], other.close[cut:]],
            volume=bars.volume,
            volume_type=bars.volume_type,
            price_decimals=bars.price_decimals,
        )
        assert closed_before(bars, cut) == closed_before(mutated, cut), cut


def test_synthetic_bars_are_a_fair_game_for_every_entry_type() -> None:
    """E1/E2: on a random walk, no entry type may show a frictionless edge.
    Independent wicks (E1) gave resting limits free fills; a coarse
    discrete bridge (E2) jumped through stops that then exited at their
    level. Bars now carry exact continuous-bridge extremes."""
    from aurum_core.strategy_lab.strategies import GENERATORS, StrategyContext
    from aurum_core.strategy_lab.synthetic import SyntheticSpec, synthetic_bars

    bars = synthetic_bars(SyntheticSpec(days=420, seed=42, start_price=15000.0))
    assert (bars.high >= np.maximum(bars.open, bars.close)).all()
    assert (bars.low <= np.minimum(bars.open, bars.close)).all()
    gen = GENERATORS["fvg_ce_entry"]
    signals = gen.fn(StrategyContext(bars), gen.resolve({})).signals
    trades = (
        Simulator(bars)
        .run(signals, ExitPolicy(target_r=3.0, max_hold_bars=288), ZERO)
        .trades
    )
    r = np.asarray([t.r_gross for t in trades])
    se = r.std() / np.sqrt(len(r))
    assert len(r) > 2000
    assert abs(r.mean()) < 3 * se, (r.mean(), se)
