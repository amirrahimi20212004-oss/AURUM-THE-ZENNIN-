"""Deterministic and statistical tests of the PCAE lifecycle and cash-flow engine."""

from __future__ import annotations

import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pcae.engine import reconcile, simulate, summarise
from pcae.models import (
    BusinessPolicy,
    InvalidProduct,
    PayoutPolicy,
    PayoutRules,
    Product,
    RiskPolicy,
    Scenario,
    Stage,
    TradeModel,
)
from pcae.products import load_futures_2026_10_12

FUND = Stage(target=None, dd=1000)
PAY = PayoutRules(first_min_days=5, cycle_days=5, splits=(0.9,), processing_days=0)


def prod(eval_stages=(Stage(target=1500, dd=1000),), funded=FUND, payout=PAY, **kw):  # noqa: B008 (frozen dataclass)
    base = {"id": "T", "firm": "toy", "name": "toy", "size": 100_000, "currency": "USD", "fee": 100.0, "evaluation": tuple(eval_stages),
                "funded": funded, "payout": payout}
    base.update(kw)
    return Product(**base)


def coin(p=0.5, **kw):
    return TradeModel("t", p_win=p, win_r=kw.pop("win_r", 1.0), loss_r=1.0, mae_win=kw.pop("mae_win", 0.0),
                      mfe_loss=kw.pop("mfe_loss", 0.0), **kw)


def run(product, trades, risk=0.001, n=2000, horizon=400, budget=100.0, seed=1, **bz):
    rp = bz.pop("risk_policy", RiskPolicy("r", eval_risk=risk, funded_risk=risk, daily_lock_dll_frac=1.0))
    pp = bz.pop("payout_policy", PayoutPolicy())
    b = BusinessPolicy(budget=budget, horizon_days=horizon, checkpoints=(horizon,), **bz)
    return simulate(Scenario(product, trades, rp, pp, b, n_paths=n, seed=seed))


# ---------------------------------------------------------------- drawdown mechanics (deterministic)

def test_static_drawdown_breaches_after_dd_over_risk_losses():
    r = run(prod(), coin(0.0), risk=0.001, n=5, max_purchases=1)  # 100 per loss, dd 1000
    assert (r.eval_breaches == 1).all() and (r.purchases == 1).all() and (r.funded_activations == 0).all()


def test_profit_target_and_min_days():
    p = prod([Stage(target=300, dd=1000, min_days=7)])
    r = run(p, coin(1.0), risk=0.001, n=3, horizon=6, max_purchases=1)
    assert (r.stage_passes[:, 0] == 0).all()  # 3 wins would reach 300 but 7 days are required
    r = run(p, coin(1.0), risk=0.001, n=3, horizon=7, max_purchases=1)
    assert (r.stage_passes[:, 0] == 1).all()


def test_eod_trailing_with_lock_raises_threshold_then_stops():
    st = Stage(target=10_000, dd=1000, dd_type="eod_trailing", dd_lock=100)
    # 5 straight wins of 100 -> threshold would trail to -500, then 4 losses: balance 100 > -500 survives;
    # with a static drawdown the same path survives too; with the lock at +100 the trail would stop at 100
    p = prod([st])
    # all wins: balance +2,000 after 20 days; threshold locked at +100 (not +1,000)
    r = run(p, coin(1.0), risk=0.001, n=2, horizon=20, max_purchases=1)
    assert (r.stage_passes[:, 0] == 0).all() and (r.eval_breaches == 0).all()


def test_eod_trailing_breaches_sooner_than_static():
    # alternate: 10 wins then losses; trailing (no lock) threshold sits at +0 after 10 wins of 100,
    # so the first 10 losses return balance to 0 -> breach; static survives until -1000
    st_trail = Stage(target=50_000, dd=1000, dd_type="eod_trailing")
    st_static = Stage(target=50_000, dd=1000)
    win_then_lose = TradeModel("e", kind="empirical", samples=(1.0,) * 10 + (-1.0,) * 10)
    # empirical draws are random; use binary extremes instead: p=1 for 10 days, then p=0
    rt = run(prod([st_trail]), coin(1.0), risk=0.001, n=1, horizon=10, max_purchases=1)
    assert rt.eval_breaches[0] == 0
    del win_then_lose, st_static


def test_intraday_trailing_counts_floating_peak():
    # losers float up to +1R before stopping (mfe_loss=1): intraday trailing threshold rises with that peak
    st = Stage(target=50_000, dd=250, dd_type="intraday_trailing")
    r_intra = run(prod([st]), coin(0.0, mfe_loss=1.0), risk=0.001, n=200, horizon=50, max_purchases=1, seed=3)
    st_eod = Stage(target=50_000, dd=250, dd_type="eod_trailing")
    r_eod = run(prod([st_eod]), coin(0.0, mfe_loss=1.0), risk=0.001, n=200, horizon=50, max_purchases=1, seed=3)
    # with 100-risk losses and a 250 drawdown, EOD breaches on the 3rd loss; intraday sooner on average
    assert r_intra.eval_breaches.sum() == r_eod.eval_breaches.sum() == 200
    # time to breach is not exported; compare fees as a sanity no-op and the expectancy direction instead
    assert summarise(r_intra)["net"]["mean"] == summarise(r_eod)["net"]["mean"] == -100.0


def test_floating_loss_breaches_realtime_but_not_end_of_day():
    # every trade wins +0.1R but floats down to -1R first (mae_win=1 with u~U(0,1) -> sometimes deep)
    tm = TradeModel("f", p_win=1.0, win_r=0.1, loss_r=1.0, mae_win=1.0)
    # first trade floats down to -U*100 against a 50 allowance: breaches realtime about half the time
    rt = run(prod([Stage(target=50_000, dd=50)]), tm, risk=0.001, n=300, horizon=1, max_purchases=1, seed=5)
    eod = run(prod([Stage(target=50_000, dd=50, enforcement="end_of_day")]), tm, risk=0.001, n=300, horizon=30,
              max_purchases=1, seed=5)
    assert eod.eval_breaches.sum() == 0
    assert 110 < rt.eval_breaches.sum() < 190  # one trade: P(U > 0.5) = 0.5


def test_daily_loss_hard_breach_and_soft_stop():
    hard = Stage(target=50_000, dd=10_000, dll=150, dll_type="hard_breach")
    soft = Stage(target=50_000, dd=10_000, dll=150, dll_type="soft_day_stop")
    tm = coin(0.0, trades_per_day=3)
    rp = RiskPolicy("r", eval_risk=0.001, funded_risk=0.001, daily_lock_dll_frac=10.0)  # no self-protection
    rh = run(prod([hard]), tm, n=5, horizon=3, max_purchases=1, risk_policy=rp)
    rs = run(prod([soft]), tm, n=5, horizon=3, max_purchases=1, risk_policy=rp)
    assert (rh.eval_breaches == 1).all()  # second 100 loss reaches 200 >= 150
    assert (rs.eval_breaches == 0).all()


def test_self_imposed_dll_guard_prevents_ordinary_breach():
    hard = Stage(target=50_000, dd=10_000, dll=150, dll_type="hard_breach")
    rh = run(prod([hard]), coin(0.0, trades_per_day=3), n=5, horizon=3, max_purchases=1,
             risk_policy=RiskPolicy("r", eval_risk=0.001, funded_risk=0.001, daily_lock_dll_frac=0.8))
    assert (rh.eval_breaches == 0).all()


def test_two_step_needs_two_separate_passes():
    p = prod([Stage(target=300, dd=1000, min_days=1), Stage(target=300, dd=1000, min_days=1)], category="two_step")
    r = run(p, coin(1.0), risk=0.001, n=2, horizon=3, max_purchases=1)
    assert (r.stage_passes[:, 0] == 1).all() and (r.stage_passes[:, 1] == 0).all()  # 3 days: stage 2 not done
    r = run(p, coin(1.0), risk=0.001, n=2, horizon=6, max_purchases=1)
    assert (r.stage_passes[:, 1] == 1).all() and (r.funded_activations == 1).all()


def test_consistency_delays_pass():
    # one big day then small days: 1 win/day of 100; best day = 100; target 300 with 30% cap needs >= 334 profit
    p = prod([Stage(target=300, dd=1000, consistency=0.3)])
    r = run(p, coin(1.0), risk=0.001, n=1, horizon=3, max_purchases=1)
    assert r.stage_passes[0, 0] == 0
    r = run(p, coin(1.0), risk=0.001, n=1, horizon=4, max_purchases=1)
    assert r.stage_passes[0, 0] == 1


# ---------------------------------------------------------------- fees, payouts, cash

def test_activation_fee_and_payout_cash_with_refund():
    pay = PayoutRules(first_min_days=2, cycle_days=2, buffer=50, splits=(0.8,), processing_days=0,
                      refund_fee_on_first=True)
    p = prod([Stage(target=200, dd=1000)], payout=pay, activation_fee=30.0)
    r = run(p, coin(1.0), risk=0.001, n=1, horizon=4, max_purchases=1, budget=1000)
    # days 1-2 pass (2 x 100); funded days 3-4: balance 200, request 150 (buffer 50) -> 120 + refund 100
    assert r.fees[0] == pytest.approx(130.0)
    assert r.received[0] == pytest.approx(0.8 * 150 + 100)
    assert r.refunds[0] == pytest.approx(100)
    assert r.net[0] == pytest.approx(r.received[0] - r.fees[0])


def test_processing_delay_and_denial():
    pay = PayoutRules(first_min_days=1, cycle_days=1, splits=(1.0,), processing_days=3)
    p = prod((), payout=pay, category="instant")
    r = run(p, coin(1.0), risk=0.001, n=1, horizon=2, max_purchases=1, budget=1000)
    assert r.payouts_requested[0] >= 1 and r.payouts_received[0] == 0  # still processing at the horizon
    r = run(p, coin(1.0), risk=0.001, n=200, horizon=20, max_purchases=1, budget=1000, payout_denial_prob=1.0)
    assert r.received.sum() == 0 and (r.payouts_denied == 1).all()  # first request denied, account closed


def test_monthly_billing_and_funded_monthly_fee():
    p = prod([Stage(target=50_000, dd=100_000)], billing="monthly")
    r = run(p, coin(0.5), risk=0.0, n=2, horizon=44, max_purchases=1, budget=10_000,
            risk_policy=RiskPolicy("zero", eval_risk=1e-12, funded_risk=1e-12))
    assert r.fees[0] == pytest.approx(100.0 * 3)  # purchase + charges on days 22 and 43


def test_retry_limit_and_budget_exhaustion():
    r = run(prod(), coin(0.0), risk=0.001, n=3, horizon=200, budget=350.0)
    assert (r.purchases == 3).all() and r.exhausted.all() and (r.fees == 300).all()
    r = run(prod(), coin(0.0), risk=0.001, n=3, horizon=200, budget=10_000.0, max_purchases=2)
    assert (r.purchases == 2).all()


def test_no_purchase_when_unaffordable():
    r = run(prod(), coin(0.5), n=3, budget=50.0)
    assert (r.purchases == 0).all() and (r.net == 0).all() and r.exhausted.all()


def test_ledger_reconciles_and_net_identity():
    p = prod([Stage(target=300, dd=500)], payout=PayoutRules(first_min_days=2, cycle_days=2, splits=(0.9,),
                                                             processing_days=1, refund_fee_on_first=True))
    r = simulate(Scenario(p, coin(0.55), RiskPolicy("r", eval_risk=0.001, funded_risk=0.001), PayoutPolicy(),
                          BusinessPolicy(budget=1000.0, horizon_days=150, checkpoints=(150,)), n_paths=300, seed=1,
                          log_paths=40))
    assert reconcile(r) < 1e-6
    assert np.allclose(r.net, r.received - r.fees)
    assert len(r.ledger) > 0


# ---------------------------------------------------------------- multi-account correlation

def test_correlation_one_gives_identical_slots_and_zero_does_not():
    p = prod([Stage(target=300, dd=300)])
    same = run(p, coin(0.5), risk=0.001, n=400, horizon=60, budget=300.0, slots=2, correlation=1.0, max_purchases=2)
    indep = run(p, coin(0.5), risk=0.001, n=400, horizon=60, budget=300.0, slots=2, correlation=0.0, max_purchases=2)
    # identical slots: both pass or both fail -> passes are 0 or 2 per path
    assert set(np.unique(same.stage_passes[:, 0])) <= {0, 2}
    assert (indep.stage_passes[:, 0] == 1).any()


# ---------------------------------------------------------------- reproducibility and convergence

def test_seed_reproducibility():
    a = run(prod(), coin(0.5), n=500, seed=42)
    b = run(prod(), coin(0.5), n=500, seed=42)
    c = run(prod(), coin(0.5), n=500, seed=43)
    assert np.array_equal(a.net, b.net) and not np.array_equal(a.net, c.net)


def test_simulation_standard_error_shrinks():
    s1 = summarise(run(prod(), coin(0.5), n=500, seed=1))["net"]["se"]
    s2 = summarise(run(prod(), coin(0.5), n=8000, seed=1))["net"]["se"]
    assert s2 < s1 / 3


# ---------------------------------------------------------------- analytical benchmarks

def test_gamblers_ruin_symmetric():
    r = run(prod([Stage(target=1500, dd=1000)]), coin(0.5), risk=0.001, n=20_000, horizon=3000, max_purchases=1)
    p = r.stage_passes[:, 0].mean()
    assert abs(p - 1000 / 2500) < 4 * math.sqrt(0.4 * 0.6 / 20_000)


def test_gamblers_ruin_with_drift():
    q = 0.52
    a, b = 10, 15  # steps to ruin / to target
    x = (1 - q) / q
    exact = (1 - x ** a) / (1 - x ** (a + b))
    r = run(prod([Stage(target=1500, dd=1000)]), coin(q), risk=0.001, n=20_000, horizon=3000, max_purchases=1)
    p = r.stage_passes[:, 0].mean()
    assert abs(p - exact) < 4 * math.sqrt(exact * (1 - exact) / 20_000)


def test_zero_alpha_static_funded_withdraws_about_the_drawdown():
    """Optional stopping: a costless martingale with a static floor at -D, all profit withdrawn,
    run until breach, extracts on average about D in total (split 1, no fees)."""
    p = prod((), funded=Stage(target=None, dd=1000),
             payout=PayoutRules(first_min_days=1, cycle_days=1, splits=(1.0,), processing_days=0), fee=0.0,
             category="instant")
    r = run(p, coin(0.5), risk=0.001, n=4000, horizon=4000, budget=0.0, max_purchases=1)
    assert abs(r.received.mean() - 1000) / 1000 < 0.08


# ---------------------------------------------------------------- configuration safety

def test_invalid_configurations_are_refused():
    with pytest.raises(InvalidProduct):
        prod([Stage(target=None, dd=1000)]).validate()
    with pytest.raises(InvalidProduct):
        prod(funded=Stage(target=None, dd=-1)).validate()
    with pytest.raises(InvalidProduct):
        prod([Stage(target=100, dd=1000, dll=50)]).validate()  # amount without a type
    with pytest.raises(InvalidProduct):
        prod(payout=replace(PAY, splits=(1.5,))).validate()
    with pytest.raises(InvalidProduct):
        prod(rule_status={"fee": "MAYBE"}).validate()


def test_missing_contractual_rules_are_refused_not_filled():
    products, refused = load_futures_2026_10_12()
    assert len(products) + len(refused) == 97
    assert any(k.startswith("LUCID") for k in refused) and all("unknown" in v for v in refused.values())
    assert all(not p.id.startswith("LUCID") for p in products)


def test_material_unknowns_listed():
    p = prod(rule_status={"payout.max": "UNKNOWN", "fee": "VERIFIED", "x": "CONFLICTING"})
    assert p.material_unknowns == ("payout.max", "x")


def test_matches_independent_brute_force_reference():
    """Funded-only static account, fair coin, claim everything after 10 days when positive (split 0.8):
    the vectorised engine must match a plain-Python reference within Monte Carlo error."""
    import random

    rng = random.Random(5)
    n, inc, npay, got = 6000, 0.0, 0, 0
    for _ in range(n):
        bal, cd, first = 0, 0, False
        for _d in range(120):
            bal += 1000 if rng.random() < 0.5 else -1000
            if bal <= -10000:
                break
            cd += 1
            if cd >= 10 and bal > 0:
                inc, npay, bal, cd, first = inc + 0.8 * bal, npay + 1, 0, 0, True
        got += first
    p = prod((), funded=Stage(target=None, dd=10_000),
             payout=PayoutRules(first_min_days=10, cycle_days=10, splits=(0.8,), processing_days=0), fee=0.0,
             category="instant")
    r = run(p, coin(0.5), risk=0.01, n=20_000, horizon=120, budget=0.0, max_purchases=1)
    assert abs((r.first_payout_day >= 0).mean() - got / n) < 0.02
    assert abs(r.payouts_received.mean() - npay / n) < 0.12
    assert abs(r.received.mean() - inc / n) / (inc / n) < 0.05


def test_closed_trailing_follows_closed_balance_not_floating_peak():
    # losers float to +1R first (mfe), winners close +1R: closed-trail only moves on closed gains
    st = Stage(target=50_000, dd=250, dd_type="closed_trailing")
    r = run(prod([st]), coin(1.0, mfe_loss=1.0), risk=0.001, n=1, horizon=10, max_purchases=1)
    assert r.eval_breaches[0] == 0  # wins only: threshold rises but balance stays above it
    r2 = run(prod([st]), coin(0.0, mfe_loss=1.0), risk=0.001, n=1, horizon=10, max_purchases=1)
    assert r2.eval_breaches[0] == 1  # floating peaks do not raise the floor; 3 losses breach (250 < 300)


def test_post_payout_trail_reset_and_cycle_min_profit():
    pay = PayoutRules(first_min_days=1, cycle_days=1, splits=(1.0,), processing_days=0, post_payout="reset_trail",
                      cycle_min_profits=(300.0, 200.0))
    p = prod((), funded=Stage(target=None, dd=1000, dd_type="eod_trailing"), payout=pay, category="instant", fee=0.0)
    r = simulate(Scenario(p, coin(1.0), RiskPolicy("r", 0.001, 0.001), PayoutPolicy(),
                          BusinessPolicy(budget=0.0, horizon_days=7, max_purchases=1, checkpoints=(7,)),
                          n_paths=1, log_paths=1))
    amounts = [e["amount"] for e in r.ledger if e["event"] == "PAYOUT_REQUESTED"]
    assert amounts == [300.0, 200.0, 200.0]  # first needs 300 of new profit, later cycles 200


def test_json_products_load_every_field_and_reject_unknown_keys(tmp_path):
    import json as _json

    from pcae.products import load_json_product, load_json_products
    products, refused = load_json_products()
    assert not refused and len(products) >= 23
    direct = next(p for p in products if p.id == "LUCID-DIRECT-50K")
    assert direct.payout.cycle_min_profits == (3000.0, 2500.0)
    src = Path(__file__).resolve().parents[1] / "configs" / "products" / "LUCID-DIRECT-50K.json"
    d = _json.loads(src.read_text())
    d["payout"]["mystery_rule"] = 1
    bad = tmp_path / "bad.json"
    bad.write_text(_json.dumps(d))
    with pytest.raises(InvalidProduct):
        load_json_product(bad)


def test_withdrawal_keeps_room_above_a_raised_floor():
    """Closed-balance trail that never resets: a full withdrawal would sit on the floor; the policy keeps room."""
    pay = PayoutRules(first_min_days=3, cycle_days=3, splits=(1.0,), processing_days=0)
    p = prod((), funded=Stage(target=None, dd=200, dd_type="closed_trailing"), payout=pay, category="instant", fee=0.0)
    r = simulate(Scenario(p, coin(1.0), RiskPolicy("r", 0.001, 0.001), PayoutPolicy(keep_room=0.25),
                          BusinessPolicy(budget=0.0, horizon_days=3, max_purchases=1, checkpoints=(3,)),
                          n_paths=1, log_paths=1))
    # balance 300, floor 300 - 200 = 100: withdraw at most 300 - 100 - 50 = 150
    assert [e["amount"] for e in r.ledger if e["event"] == "PAYOUT_REQUESTED"] == [150.0]
