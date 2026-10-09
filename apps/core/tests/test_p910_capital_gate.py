"""P910 — tests for the capital-acquisition audit.

Covers what P905-P909 never had tests for: the barrier engine against
closed forms and FTMO's verified 1-Step rules, the cost-conversion
conventions, the ledger's refusal to invent observations, and the gate.
Research scripts are loaded by path (they are not an installed package).
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import random
import sys
from dataclasses import replace
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "apps" / "core" / "scripts" / "research"
EV = ROOT / "docs" / "evidence" / "p910"


def _load(name: str, path: Path) -> ModuleType:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


E = _load("p906_engine", SCRIPTS / "p906" / "engine.py")
REG = _load("p906_registry", SCRIPTS / "p906" / "registry.py")
COSTS = _load("p910_costs", SCRIPTS / "p910" / "costs.py")
GATE = _load("p910_gate", SCRIPTS / "p910" / "gate.py")
AUDIT = _load("p910_audit", SCRIPTS / "p910" / "audit.py")
FTMO = REG.BY_KEY2["ftmo_1step_100k"]


def _acct(k: float, **geo: object) -> Any:
    g = replace(FTMO, **geo) if geo else FTMO
    return E.Acct(g, E.Policy(k_eval=k, k_funded=k))


# ------------------------------------------------------------ reproduction
def test_p909_evidence_hashes_unchanged() -> None:
    for name, digest in AUDIT.P909_SHA.items():
        data = (ROOT / "docs" / "evidence" / "p909" / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest


def test_p909_decisive_row_reruns_exactly() -> None:
    row = AUDIT.rerun_row()
    study = json.loads((ROOT / "docs/evidence/p909/study.json").read_text())
    ref = next(
        r
        for r in study["rows"]
        if r["key"] == FTMO.key and r["edge"] == -0.06 and r["n"] == 1
    )
    assert row["ecav"] == pytest.approx(ref["ecav"], abs=1e-9)
    assert row["p_pay"] == ref["p_pay"] == 0.149


# ------------------------------------------------------------ engine
def test_static_zero_edge_matches_gamblers_ruin() -> None:
    g = replace(
        FTMO,
        eval_kind="static",
        eval_daily=None,
        eval_consistency=None,
        cons_positive=False,
    )
    gen = E.Gen([E.Stream(w=0.5, b=1.0, mae=0.0)])
    rng = random.Random(7)
    wins = 0
    trials = 4000
    for _ in range(trials):
        a = E.Acct(g, E.Policy(k_eval=10.0))
        while True:
            ev, _ = a.step(gen.day(rng, 1)[0])
            if ev in ("pass", "funded"):
                wins += 1
                break
            if ev == "breach":
                break
    # +10 R before -10 R on a fair +-1 walk: exactly 1/2
    assert abs(wins / trials - 0.5) < 4 * (0.25 / trials) ** 0.5


def test_ftmo_max_loss_trails_end_of_day_and_never_below_initial() -> None:
    a = _acct(10.0)  # 1% risk
    assert a.floor == pytest.approx(-0.10)
    a.step([(2.0, 0.0)])  # +2% close
    assert a.floor == pytest.approx(0.02 - 0.10)
    a.step([(-1.0, 1.0)])  # -1% close: the limit never decreases
    assert a.floor == pytest.approx(0.02 - 0.10)


def test_ftmo_daily_loss_is_hard_at_three_percent() -> None:
    a = _acct(10 / 3.5)  # 3.5% risk: one full loss exceeds 3%
    ev, _ = a.step([(-1.0, 1.0)])
    assert ev == "breach"
    b = _acct(10 / 1.4)  # 1.4%: two losses in a day stay inside 3%
    ev, _ = b.step([(-1.0, 1.0), (-1.0, 1.0)])
    assert ev is None


def test_ftmo_best_day_rule_delays_but_does_not_breach() -> None:
    a = _acct(10.0)
    ev, _ = a.step([(10.0, 0.0)])  # one +10% day: best day = 100% of profit
    assert ev is None and not a.funded
    days = 0
    while ev is None and days < 20:
        ev, _ = a.step([(1.0, 0.0)])
        days += 1
    # passes only once best day 10% <= 50% of positive-days profit (20%)
    assert ev == "funded" and days == 10


def test_ftmo_max_loss_resets_after_reward() -> None:
    a = _acct(10.0)
    a._enter(a.nph)  # funded stage
    paid = 0.0
    while paid == 0.0:
        _, paid = a.step([(1.0, 0.0)])
    assert paid == pytest.approx(10 * 0.01 * FTMO.size)
    assert a.p == pytest.approx(0.0, abs=1e-9)  # full profit withdrawn
    assert a.floor == pytest.approx(-0.10)  # "fully resets" to 90%


# ------------------------------------------------------------ costs
def test_points_swap_conversion() -> None:
    usd = COSTS.swap_usd_per_night(-8.55, "points", 5, 100_000, 1.0, 1.12)
    assert usd == pytest.approx(-8.55)
    pct = COSTS.swap_usd_per_night(-30.0, "percentage", 2, 1, 1.0, 80_000)
    assert pct * 365 / 80_000 == pytest.approx(-0.30)


@pytest.mark.parametrize("diff", [-0.04, -0.01, 0.0, 0.02, 0.05])
def test_markup_is_benchmark_free(diff: float) -> None:
    m = 0.013
    assert COSTS.markup(diff - m, -diff - m) == pytest.approx(m)


def test_breakeven_spread_and_p908_rule() -> None:
    assert COSTS.breakeven_spread(0.03, 0.01, 50.0) == pytest.approx(1.0)
    assert COSTS.breakeven_spread(0.03, 0.05, 10.0) < 0
    assert COSTS.p908_decision(0.005) == "fund trend replication"
    assert COSTS.p908_decision(0.0051).startswith("fund only")
    assert COSTS.p908_decision(0.0101).startswith("terminate")


def test_ledger_never_invents_observations() -> None:
    with (EV / "02-instrument-cost-ledger.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 25
    assert len({r["record_id"] for r in rows}) == 25
    for r in rows:
        obs = [k for k in r if k.startswith("obs_")]
        assert obs and all(r[k] == "UNOBSERVED" for k in obs)
        assert r["status_observed"] == "UNOBSERVED"
        for k in ("commission_rt_usd_per_lot", "markup_pct_yr", "atr20"):
            assert r[k] not in ("", "nan", "None")


def test_commission_field_is_round_turn() -> None:
    rows = json.loads((EV / "cost_analysis.json").read_text())["rows"]
    btc = next(r for r in rows if r["symbol"] == "BTCUSD")
    implied = btc["commission_rt_usd_per_lot"] / (btc["ref_price"] * 1)
    assert implied == pytest.approx(2 * btc["commission_field"] / 100, rel=0.02)


def test_raw_snapshot_hash_pinned() -> None:
    man = json.loads((EV / "raw" / "manifest.json").read_text())
    data = (EV / "raw" / man["ftmo"]["file"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == man["ftmo"]["sha256"]
    for v in man["yahoo"].values():
        data = (EV / "raw" / v["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == v["sha256"]


# ------------------------------------------------------------ gate
def test_gate_requires_all_seven() -> None:
    met = {str(i): (GATE.MET, "", None) for i in range(7)}
    assert GATE.decide(met)["decision"] == "PURCHASE GATE PASSED"
    one_unknown = {**met, "3": (GATE.UNK, "", "edge")}
    assert GATE.decide(one_unknown)["decision"].startswith("NO PURCHASE")


def test_committed_gate_is_no_purchase() -> None:
    g = json.loads((EV / "gate.json").read_text())
    assert len(g["conditions"]) == 7
    assert g["decision"] == "NO PURCHASE / INSUFFICIENT EVIDENCE"
