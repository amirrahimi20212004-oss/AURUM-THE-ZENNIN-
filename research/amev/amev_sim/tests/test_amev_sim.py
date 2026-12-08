"""Offline tests for the AMEV-1 simulation core (no network, no keys, no transactions)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arb as A  # noqa: E402
import costs as C  # noqa: E402
import uniswap_v2 as U  # noqa: E402

E18 = 10 ** 18


@pytest.mark.parametrize("ain,rin,rout,expected", [
    # Uniswap v2-core UniswapV2Pair.spec "swapTestCases" (amounts in 1e18 units)
    (1, 5, 10, 1662497915624478906), (1, 10, 5, 453305446940074565), (2, 5, 10, 2851015155847869602),
    (2, 10, 5, 831248957812239453), (1, 10, 10, 906610893880149131), (1, 100, 100, 987158034397061298),
    (1, 1000, 1000, 996006981039903216)])
def test_get_amount_out_matches_uniswap_vectors(ain, rin, rout, expected):
    assert U.get_amount_out(ain * E18, rin * E18, rout * E18) == expected


def test_get_amount_in_is_inverse_with_rounding_up():
    for out in (1, 10 ** 6, 10 ** 15, 3 * E18):
        need = U.get_amount_in(out, 1000 * E18, 2000 * E18)
        assert U.get_amount_out(need, 1000 * E18, 2000 * E18) >= out
        assert need == 1 or U.get_amount_out(need - 1, 1000 * E18, 2000 * E18) < out


def test_no_arbitrage_when_prices_equal():
    p = dict(x=1000 * E18, y=2_000_000 * E18)
    assert A.profitable_direction(p, dict(p)) is None


def test_no_arbitrage_inside_fee_band():
    p1 = dict(x=1000 * E18, y=2_000_000 * E18)
    p2 = dict(x=1000 * E18, y=2_004_000 * E18)                 # 0.2% apart < round-trip fees (~0.6%)
    assert A.profitable_direction(p1, p2) is None


def test_arbitrage_optimum_matches_brute_force():
    p1 = dict(x=1000 * E18, y=2_000_000 * E18)                 # Y cheap in pool 1? price 2000 Y per X
    p2 = dict(x=1000 * E18, y=1_900_000 * E18)                 # 1900 Y per X -> buy Y in 1, sell in 2
    lab, x, prof = A.profitable_direction(p1, p2)
    assert lab == "1->2" and prof > 0
    grid = max((A.gross_profit(k * E18 // 100, p1["x"], p1["y"], p2["y"], p2["x"]), k) for k in range(1, 3000))
    assert prof >= grid[0]                                     # refined optimum at least as good as a 0.01-X grid
    xf = A.optimal_input_closed_form(p1["x"], p1["y"], p2["y"], p2["x"])
    assert abs(x - xf) / xf < 1e-3


def test_cost_model_and_expected_net():
    c = C.Costs(gas_used_success=150_000, gas_used_revert=60_000, base_fee=20 * 10 ** 9, priority_fee=10 ** 9,
                builder_payment=10 ** 16)
    gross = 2 * 10 ** 16
    assert C.net_success(gross, c) == gross - 150_000 * 21 * 10 ** 9 - 10 ** 16
    en = C.expected_net(gross, c, p_win=0.25, p_landed_revert=0.1)
    assert en == pytest.approx(0.25 * C.net_success(gross, c) - 0.1 * 60_000 * 21 * 10 ** 9)
    with pytest.raises(ValueError):
        C.expected_net(gross, c, 0.9, 0.2)


def test_outbid_bound_and_stress_and_drawdown():
    assert C.outbid_upper_bound(10 ** 17, 9 * 10 ** 16, 150_000, 10 ** 10, 10 ** 12) == 10 ** 17 - 9 * 10 ** 16 - 10 ** 12 - 150_000 * 10 ** 10
    c = C.Costs(150_000, 60_000, 10 ** 10, 10 ** 9, 0)
    s = C.stressed(c, gas_mult=3.0, competition_share=0.9, gross=10 ** 17)
    assert s.base_fee == 3 * 10 ** 10 and s.builder_payment == 9 * 10 ** 16
    assert C.max_drawdown([1, -3, 2, -1, -2, 5]) == 4
