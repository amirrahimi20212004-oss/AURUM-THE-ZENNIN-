"""PERMANENT GUARD: Coinbase reports the MAKER's side, not the aggressor's.

M92 Part 7 requires this test to exist and to fail loudly if venue behaviour
changes. Every signed order-flow quantity — signed volume, delta, CVD — depends
on the mapping asserted here, and an inverted CVD looks entirely plausible. The
failure mode this guards against is silent.

The empirical check runs against a RECORDED SAMPLE of 3,000 real BTC-USD trades
(tests/fixtures/coinbase_btcusd_trades.json), so it is deterministic and needs
no network. A live variant against the venue is opt-in via
AURUM_COINBASE_LIVE_SEMANTICS_TEST=1.
"""

from __future__ import annotations

import json
import os
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest

from aurum_core.orderflow.recorder import (
    MIN_SEPARATION,
    JsonlSink,
    SemanticsViolationError,
    TradeRecorder,
)
from aurum_core.orderflow.semantics import (
    MAKER_SIDE_TO_AGGRESSOR,
    Aggressor,
    aggressor_from_maker_side,
    verify_maker_side_semantics,
)
from aurum_core.orderflow.trades import Trade, aggregate, cumulative_delta

FIXTURE = Path(__file__).parent / "fixtures" / "coinbase_btcusd_trades.json"


@pytest.fixture(scope="module")
def trades() -> list[dict]:
    rows = json.loads(FIXTURE.read_text())
    return sorted(rows, key=lambda t: int(t["trade_id"]))


# --- the mapping itself ----------------------------------------------------


def test_maker_side_maps_to_the_opposite_aggressor() -> None:
    """side="sell" is a resting SELL that a BUYER lifted. Inverted on purpose."""
    assert MAKER_SIDE_TO_AGGRESSOR == {"sell": Aggressor.BUY, "buy": Aggressor.SELL}
    assert aggressor_from_maker_side("sell") is Aggressor.BUY
    assert aggressor_from_maker_side("buy") is Aggressor.SELL
    assert aggressor_from_maker_side("SELL") is Aggressor.BUY


def test_unknown_maker_side_is_refused_rather_than_guessed() -> None:
    with pytest.raises(ValueError, match="do not guess"):
        aggressor_from_maker_side("BID")


# --- the empirical check, on recorded real trades --------------------------


def test_recorded_venue_sample_confirms_maker_side_semantics(trades) -> None:
    """The guard the brief asks for: re-derive the convention from real data.

    If Coinbase ever flips its `side` field, this fails and every downstream
    order-flow number is known to be inverted rather than quietly wrong.
    """
    check = verify_maker_side_semantics(trades)
    assert check.ticks > 200, "fixture must contain enough ticks to judge"
    assert check.sell_uptick_rate > 0.70, (
        f'side="sell" precedes an uptick only {check.sell_uptick_rate:.1%} of the '
        f"time. Coinbase may have changed its maker-side convention."
    )
    assert check.buy_uptick_rate < 0.45, (
        f'side="buy" precedes an uptick {check.buy_uptick_rate:.1%} of the time. '
        f"Coinbase may have changed its maker-side convention."
    )
    assert check.separation > MIN_SEPARATION
    assert check.consistent_with_maker_side


def test_measuring_on_a_reversed_series_is_refused(trades) -> None:
    """Newest-first order yields a plausible, inverted answer — so it is barred.

    Coinbase returns trades newest-first. Reversing the series flips both the
    side pairing and the sign of the move, which roughly cancels and produces a
    number that looks right. The check refuses the input instead.
    """
    with pytest.raises(ValueError, match="sorted oldest-first"):
        verify_maker_side_semantics(list(reversed(trades)))


def test_inverting_the_tape_is_detected(trades) -> None:
    """Simulate the venue flipping its convention; the check must catch it."""
    flipped = [{**t, "side": "buy" if t["side"] == "sell" else "sell"} for t in trades]
    check = verify_maker_side_semantics(flipped)
    assert not check.consistent_with_maker_side
    assert check.separation < -MIN_SEPARATION


def test_recorder_halts_when_the_convention_inverts(trades) -> None:
    flipped = [{**t, "side": "buy" if t["side"] == "sell" else "sell"} for t in trades]
    rec = TradeRecorder(
        product="BTC-USD",
        sink=JsonlSink(root=Path(tempfile.mkdtemp()), name="trades"),
        fetch=lambda _u, _t: flipped,
    )
    with pytest.raises(SemanticsViolationError, match="Recording halted"):
        rec.poll()


# --- derived quantities inherit the mapping --------------------------------


def test_signed_size_follows_the_aggressor_not_the_maker_side() -> None:
    buyer_lifted = Trade.from_coinbase(
        {
            "trade_id": 1,
            "time": "2026-09-12T00:00:00Z",
            "price": "100",
            "size": "2",
            "side": "sell",
        }
    )
    seller_hit = Trade.from_coinbase(
        {
            "trade_id": 2,
            "time": "2026-09-12T00:00:01Z",
            "price": "100",
            "size": "3",
            "side": "buy",
        }
    )
    assert buyer_lifted.aggressor is Aggressor.BUY
    assert buyer_lifted.signed_size == Decimal("2")
    assert seller_hit.aggressor is Aggressor.SELL
    assert seller_hit.signed_size == Decimal("-3")
    assert cumulative_delta([buyer_lifted, seller_hit]) == [
        Decimal("2"),
        Decimal("-1"),
    ]


def test_delta_and_imbalance_on_the_recorded_sample(trades) -> None:
    ts = [Trade.from_coinbase(r) for r in trades]
    w = aggregate(ts)
    assert w.trades == len(trades)
    assert w.volume > 0
    assert w.delta == w.buy_size - w.sell_size
    assert -1 <= w.imbalance <= 1
    assert w.trade_rate > 0


def test_aggregate_refuses_an_unsorted_run(trades) -> None:
    ts = [Trade.from_coinbase(r) for r in trades[:50]]
    with pytest.raises(ValueError, match="sorted oldest-first"):
        aggregate(list(reversed(ts)))


def test_cvd_uses_decimal_so_a_long_series_does_not_drift(trades) -> None:
    ts = [Trade.from_coinbase(r) for r in trades]
    cvd = cumulative_delta(ts)
    assert isinstance(cvd[-1], Decimal)
    # The running total must equal the sum of the parts exactly.
    assert cvd[-1] == sum((t.signed_size for t in ts), Decimal(0))


def test_recorder_deduplicates_by_trade_id(trades) -> None:
    rec = TradeRecorder(
        product="BTC-USD",
        sink=JsonlSink(root=Path(tempfile.mkdtemp()), name="trades"),
        fetch=lambda _u, _t: trades,
    )
    assert rec.poll() == len(trades)
    assert rec.poll() == 0


# --- opt-in live check -----------------------------------------------------


@pytest.mark.skipif(
    os.environ.get("AURUM_COINBASE_LIVE_SEMANTICS_TEST") != "1",
    reason="opt-in: set AURUM_COINBASE_LIVE_SEMANTICS_TEST=1 to hit the venue",
)
def test_live_venue_still_uses_maker_side_semantics() -> None:
    import urllib.request

    req = urllib.request.Request(
        "https://api.exchange.coinbase.com/products/BTC-USD/trades?limit=1000",
        headers={"User-Agent": "aurum-core-orderflow-test/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.load(r)
    check = verify_maker_side_semantics(sorted(rows, key=lambda t: int(t["trade_id"])))
    assert check.separation > MIN_SEPARATION, check.as_dict()
