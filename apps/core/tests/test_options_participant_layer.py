"""Options participant layer (M92 Part 9).

Runs against a recorded CBOE GLD chain (800 real contracts with non-zero open
interest), so it is deterministic and needs no network.

The exposure maths rests on an assumption that is not observable — that dealers
are long calls and short puts — and these tests pin that the assumption is
always carried alongside the number rather than baked in silently.
"""

from __future__ import annotations

import json
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from aurum_core.options import (
    DEALER_LONG_CALLS_SHORT_PUTS,
    OptionChainRecorder,
    OptionContract,
    build_exposure_profile,
)

FIXTURE = Path(__file__).parent / "fixtures" / "cboe_gld_chain.json"


@pytest.fixture(scope="module")
def chain() -> dict:
    return json.loads(FIXTURE.read_text())


# --- OCC symbol parsing ----------------------------------------------------


def test_parses_a_call_symbol() -> None:
    root, expiry, strike, is_call = OptionContract.parse_ticker("GLD260911C00205000")
    assert root == "GLD"
    assert expiry == date(2026, 9, 11)
    assert strike == Decimal("205")
    assert is_call


def test_parses_a_put_symbol_with_a_fractional_strike() -> None:
    root, expiry, strike, is_call = OptionContract.parse_ticker("QQQ260702P00475500")
    assert root == "QQQ"
    assert expiry == date(2026, 7, 2)
    assert strike == Decimal("475.5")
    assert not is_call


def test_parses_an_index_symbol() -> None:
    root, _, strike, is_call = OptionContract.parse_ticker("SPXW261218C06000000")
    assert root == "SPXW"
    assert strike == Decimal("6000")
    assert is_call


def test_refuses_a_symbol_that_is_not_occ_shaped() -> None:
    with pytest.raises(ValueError, match="not an OCC option symbol"):
        OptionContract.parse_ticker("NOT-AN-OPTION")


def test_every_fixture_contract_parses_and_keeps_its_fields(chain) -> None:
    rows = chain["data"]["options"]
    contracts = [OptionContract.from_cboe(r) for r in rows]
    assert len(contracts) == len(rows)
    assert all(c.underlying == "GLD" for c in contracts)
    assert all(c.open_interest > 0 for c in contracts)
    # The four fields the M92 brief names are present, not derived.
    c = contracts[0]
    assert c.strike is not None
    assert c.expiry is not None
    assert c.bid_size is not None
    assert c.ask_size is not None


# --- exposure --------------------------------------------------------------


def _c(strike: str, is_call: bool, oi: float, gamma: float | None) -> OptionContract:
    return OptionContract(
        ticker=f"X{'C' if is_call else 'P'}{strike}",
        underlying="X",
        expiry=date(2026, 12, 18),
        strike=Decimal(strike),
        is_call=is_call,
        open_interest=oi,
        volume=0.0,
        bid=None,
        ask=None,
        bid_size=None,
        ask_size=None,
        delta=None,
        gamma=gamma,
        iv=None,
    )


def test_exposure_always_states_its_sign_convention() -> None:
    p = build_exposure_profile([_c("100", True, 10, 0.01)], spot=100.0)
    assert p.sign_convention == DEALER_LONG_CALLS_SHORT_PUTS
    assert p.as_dict()["sign_convention"] == DEALER_LONG_CALLS_SHORT_PUTS


def test_calls_add_and_puts_subtract_under_the_convention() -> None:
    calls = build_exposure_profile([_c("100", True, 10, 0.01)], spot=100.0)
    puts = build_exposure_profile([_c("100", False, 10, 0.01)], spot=100.0)
    assert calls.net_gamma_notional > 0
    assert puts.net_gamma_notional < 0
    assert calls.net_gamma_notional == pytest.approx(-puts.net_gamma_notional)
    # The unsigned form carries no assumption, so both are positive and equal.
    assert calls.unsigned_gamma_notional == pytest.approx(puts.unsigned_gamma_notional)
    assert puts.unsigned_gamma_notional > 0


def test_gamma_notional_follows_the_stated_formula() -> None:
    p = build_exposure_profile([_c("100", True, 10, 0.01)], spot=100.0)
    # gamma * OI * 100 * spot^2 * 0.01
    assert p.net_gamma_notional == pytest.approx(0.01 * 10 * 100 * 100 * 100 * 0.01)


def test_contracts_without_gamma_are_skipped_and_counted_not_zeroed() -> None:
    p = build_exposure_profile(
        [_c("100", True, 10, 0.01), _c("110", True, 999, None)], spot=100.0
    )
    assert p.contracts_used == 1
    assert p.contracts_skipped_no_gamma == 1
    assert [s.strike for s in p.by_strike] == [Decimal("100")]


def test_gamma_walls_and_oi_clusters_rank_independently() -> None:
    contracts = [
        _c("100", True, 1_000, 0.001),  # big OI, small gamma
        _c("110", True, 10, 0.5),  # small OI, big gamma
    ]
    p = build_exposure_profile(contracts, spot=105.0)
    assert p.gamma_walls(1)[0].strike == Decimal("110")
    assert p.oi_clusters(1)[0].strike == Decimal("100")


def test_zero_gamma_picks_the_crossing_nearest_spot_and_shows_the_rest() -> None:
    # Tail noise low down, plus a real crossing near spot.
    contracts = [
        _c("10", False, 100, 0.001),
        _c("11", True, 100, 0.002),
        _c("100", False, 5_000, 0.05),
        _c("101", True, 5_000, 0.05),
    ]
    p = build_exposure_profile(contracts, spot=100.0)
    crossings = p.zero_gamma_crossings()
    assert len(crossings) > 1, "fixture should produce tail noise plus a real one"
    flip = p.zero_gamma_strike()
    assert flip is not None
    assert abs(float(flip) - 100.0) <= min(abs(float(k) - 100.0) for k in crossings)
    assert p.as_dict()["zero_gamma_crossings"] == [str(k) for k in crossings]


def test_zero_gamma_is_none_when_cumulative_gamma_never_crosses() -> None:
    p = build_exposure_profile(
        [_c("100", True, 10, 0.01), _c("110", True, 10, 0.01)], spot=105.0
    )
    assert p.zero_gamma_crossings() == ()
    assert p.zero_gamma_strike() is None


# --- recorder --------------------------------------------------------------


def test_recorder_writes_the_chain_and_a_summary(chain) -> None:
    root = Path(tempfile.mkdtemp())
    rec = OptionChainRecorder(out_root=root)
    summary = rec.ingest("GLD", chain)

    assert summary["underlying"] == "GLD"
    assert summary["contracts"] == len(chain["data"]["options"])
    assert summary["total_open_interest"] > 0
    assert summary["spot"] == chain["data"]["current_price"]

    day = chain["timestamp"][:10]
    chain_file = root / "chains" / "GLD" / f"{day}.jsonl"
    assert chain_file.exists()
    lines = chain_file.read_text().strip().split("\n")
    assert len(lines) == summary["contracts"]
    first = json.loads(lines[0])
    assert {
        "strike",
        "expiry",
        "open_interest",
        "gamma",
        "delta",
        "bid_size",
        "ask_size",
    } <= set(first)

    assert (root / "summaries" / "GLD" / f"{day}.json").exists()


def test_recorder_survives_one_unparseable_symbol(chain) -> None:
    broken = json.loads(json.dumps(chain))
    broken["data"]["options"].insert(0, {"option": "GARBAGE", "open_interest": 1})
    rec = OptionChainRecorder(out_root=Path(tempfile.mkdtemp()))
    summary = rec.ingest("GLD", broken)
    assert summary["skipped_unparseable"] == 1
    assert summary["contracts"] == len(chain["data"]["options"])


def test_recorder_refuses_an_unknown_underlying() -> None:
    rec = OptionChainRecorder(out_root=Path(tempfile.mkdtemp()))
    with pytest.raises(ValueError, match="unknown underlying"):
        rec.poll("NOT_A_SYMBOL")
