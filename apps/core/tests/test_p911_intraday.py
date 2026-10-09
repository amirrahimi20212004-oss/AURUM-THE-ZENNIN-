"""P911 — tests for the intraday edge discovery milestone.

Data-free: synthetic sessions exercise the rules, the execution model and
the statistics; committed JSON exercises the evidence chain. The central
leakage test overwrites every bar at or after a trade's entry with
garbage and requires the rule to produce the identical trade.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
P911 = ROOT / "apps" / "core" / "scripts" / "research" / "p911"
EV = ROOT / "docs" / "evidence" / "p911"


def _p911(name: str) -> ModuleType:
    mod = sys.modules.get(name)
    if mod is not None and Path(getattr(mod, "__file__", "")).parent == P911:
        return mod
    sys.modules.pop(name, None)
    if str(P911) not in sys.path:
        sys.path.insert(0, str(P911))
    return importlib.import_module(name)


T = _p911("tape")
S = _p911("sim")
RL = _p911("rules")
ST = _p911("stats")
RUN = _p911("run")


def _session(rng: random.Random, day: date, prev: Any, n: int = 390) -> Any:
    px = 5000.0
    o, h, lo, c = [], [], [], []
    for _ in range(n):
        op = px
        steps = [px + rng.gauss(0, 1.5) for _ in range(3)]
        px = steps[-1]
        o.append(op)
        h.append(max(op, *steps))
        lo.append(min(op, *steps))
        c.append(px)
    return T.Bars("US500", day, o, h, lo, c, 0, prev)


def _chain(k: int = 140, seed: int = 1) -> list[Any]:
    rng = random.Random(seed)
    out: list[Any] = []
    prev = None
    d = date(2018, 1, 1)
    for _ in range(k):
        s = _session(rng, d, prev)
        out.append(s)
        prev = s
        d += timedelta(days=1)
    return out


def _poisoned(s: Any, k: int) -> Any:
    """The same session with every bar >= k replaced by nonsense."""
    bad = [1e9 if i % 2 else -1e9 for i in range(len(s) - k)]
    return T.Bars(
        s.inst,
        s.day,
        s.o[:k] + bad,
        s.h[:k] + bad,
        s.l[:k] + bad,
        s.c[:k] + bad,
        0,
        s.prev,
    )


# ------------------------------------------------------------ leakage
def test_view_refuses_future_bars() -> None:
    s = _chain(1)[0]
    v = RL.View(s, 5)
    assert v.mc(4) == s.c[4]
    with pytest.raises(IndexError):
        v.mo(5)


@pytest.mark.parametrize("rule", sorted(RL.RULES))
def test_rules_ignore_the_future(rule: str) -> None:
    fn = RL.RULES[rule]
    produced = 0
    for params in [{}, *RL.PERTURB[rule]]:
        for s in _chain()[25:]:
            t = fn(s, **params)
            if t is None:
                continue
            produced += 1
            t2 = fn(_poisoned(s, t.entry_bar), **params)
            assert t2 is not None
            assert (t2.direction, t2.entry_bar, t2.stop, t2.target, t2.stop_dist) == (
                t.direction,
                t.entry_bar,
                t.stop,
                t.target,
                t.stop_dist,
            )
    assert produced > 0


def test_scales_use_only_prior_sessions() -> None:
    ch = _chain(30)
    s = ch[-1]
    before = RL.d20(s)
    s.h[:] = [x + 1e6 for x in s.h]  # today's own range must not matter
    s.__dict__.pop("_rng", None)
    assert RL.d20(s) == before


# ------------------------------------------------------------ execution
def _flat(n: int = 20, px: float = 100.0) -> Any:
    return T.Bars("US500", date(2020, 1, 2), [px] * n, [px] * n, [px] * n, [px] * n)


def test_one_spread_per_round_trip() -> None:
    s = _flat()
    t = S.Trade(1, 2, None, None, 10, stop_dist=1.0)
    r = S.resolve(s, t, half=0.05)
    assert r is not None
    assert r["pnl_px"] == pytest.approx(-0.10)  # half in + half out, once
    assert r["risk"] == pytest.approx(1.0)


def test_stop_wins_an_ambiguous_bar() -> None:
    s = _flat()
    s.h[5], s.l[5] = 103.0, 97.0  # touches stop and target in one bar
    t = S.Trade(1, 2, None, 102.0, 10, stop_dist=2.0)
    r = S.resolve(s, t)
    assert r is not None and r["reason"] == "stop" and r["r"] == pytest.approx(-1.0)


def test_gap_through_stop_fills_at_the_open() -> None:
    s = _flat()
    s.o[6] = s.h[6] = s.l[6] = s.c[6] = 95.0
    t = S.Trade(1, 2, None, None, 10, stop_dist=2.0)
    r = S.resolve(s, t, stop_slip=0.0)
    assert (
        r is not None
        and r["exit"] == pytest.approx(95.0)
        and r["r"] == pytest.approx(-2.5)
    )


def test_matches_p818_engine_at_zero_cost() -> None:
    spec = importlib.util.spec_from_file_location(
        "p818_engine_for_p911", ROOT / "apps/core/scripts/research/p818/engine.py"
    )
    assert spec is not None and spec.loader is not None
    e818 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e818)
    for s in _chain(40, seed=3):
        entry, d, risk = s.o[30], (1 if s.c[29] > s.o[0] else -1), 6.0
        n = len(s) - 1  # P911 exits at the open of bar n

        class Cut:
            h, l = s.h[30:n], s.l[30:n]  # noqa: E741

        rmax, rmin = e818.runners(type("X", (), {"h": Cut.h, "l": Cut.l})(), 0)
        r818, _, _ = e818.resolve(entry, d, risk, 2.0, rmax, rmin, s.o[n])
        t = S.Trade(d, 30, None, entry + d * 2.0 * risk, n, stop_dist=risk)
        mine = S.resolve(s, t)
        assert mine is not None
        if mine["reason"] == "target":  # P818 fills a target at the level
            assert r818 == pytest.approx(2.0)
        elif mine["reason"] == "stop" and min(s.o[30:n]) > entry - risk:
            assert r818 == pytest.approx(-1.0)
        elif mine["reason"] == "time":
            assert r818 == pytest.approx(mine["r"])


def test_cost_scenarios_are_ordered() -> None:
    a = S.cost_px(S.SCENARIOS["optimistic"], 5000, "US500")[0]
    b = S.cost_px(S.SCENARIOS["base"], 5000, "US500")[0]
    c = S.cost_px(S.SCENARIOS["conservative"], 5000, "US500")[0]
    assert 0 < a < b < c


# ------------------------------------------------------------ statistics
def test_holm() -> None:
    adj = ST.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj == {"a": 0.03, "c": 0.06, "b": 0.06}


def test_clustering_widens_correlated_trades() -> None:
    rng = random.Random(5)
    tr: list[dict[str, Any]] = []
    for d in range(300):
        x = rng.gauss(0, 1)
        for _inst in ("A", "B"):
            tr.append({"date": f"2019-01-{d:03d}", "r": x + rng.gauss(0, 0.1)})
    naive = math.sqrt(sum((t["r"]) ** 2 for t in tr) / len(tr)) / math.sqrt(len(tr))
    assert ST.clustered(tr)["se"] > 1.3 * naive


def _crit(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "leak_ok": True,
        "dv": {"mean": 0.05, "se": 0.01, "p": 0.0},
        "disc_holm": 0.001,
        "val_holm": 0.001,
        "hold": {"mean": 0.04, "p": 0.01},
        "cons_dv_mean": 0.03,
        "cons_hold_mean": 0.02,
        "rand_p": 0.001,
        "shift_t": 0.2,
        "shift_mean": 0.0,
        "robust_share": 1.0,
        "inst_positive": True,
        "ex_top_mean": 0.03,
    }
    base.update(kw)
    return base


def test_status_rules() -> None:
    assert ST.status(_crit())[0] == "VALIDATED RESEARCH CANDIDATE"
    assert ST.status(_crit(leak_ok=False))[0] == "INVALID IMPLEMENTATION"
    assert ST.status(_crit(dv={"mean": -0.01, "se": 0.01, "p": 0.8}))[0] == "REJECTED"
    weak = _crit(dv={"mean": 0.01, "se": 0.01, "p": 0.16}, disc_holm=0.3)
    assert ST.status(weak)[0] == "INCONCLUSIVE"
    assert ST.status(_crit(hold={"mean": -0.01, "p": 0.7}))[0] == "REJECTED"
    assert ST.status(_crit(hold=None))[0] == "EXPLORATORY PROMISE"


# ------------------------------------------------------------ holdout guard
def test_prehold_loader_rejects_holdout_dates(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = [T.Bars("US500", date(2023, 1, 3), [1.0], [1.0], [1.0], [1.0])]
    monkeypatch.setattr(T, "hd_sessions", lambda *a, **k: fake)
    with pytest.raises(AssertionError):
        RUN.load("SPXUSD", "validation")


def test_periods_are_chronological_and_disjoint() -> None:
    p = RUN.PERIODS
    assert p["discovery"][1] < p["validation"][0]
    assert p["validation"][1] < p["holdout"][0] == RUN.HOLDOUT_START


def test_preregistration_frozen() -> None:
    text = (EV / "03-preregistration.md").read_bytes()
    assert hashlib.sha256(text).hexdigest() == RUN.PREREG_SHA
    doc = text.decode()
    for k, (a, b) in RUN.PERIODS.items():
        assert f"{a}" in doc and f"{b}" in doc, k
    for rule, cells in RL.PERTURB.items():
        assert rule in doc
        assert len(cells) == 9


# ------------------------------------------------------------ evidence chain
def test_inventory_paths_exist() -> None:
    inv = json.loads((EV / "00-inherited-evidence-audit.json").read_text())
    assert inv["category_counts"]["F"] == 0
    for row in inv["rows"]:
        for p in row["artifacts"] + row["code"]:
            assert (ROOT / p).exists(), p


def test_register_selects_three_distinct_mechanisms() -> None:
    reg = json.loads((EV / "02-hypothesis-register.json").read_text())
    assert reg["selected"] == sorted(RL.RULES, key=reg["selected"].index)
    fams = {c["family"] for c in reg["candidates"] if c["id"] in reg["selected"]}
    assert len(fams) == 3


def test_committed_results_recompute() -> None:
    f = EV / "results_prehold.json"
    if not f.exists():
        pytest.skip("experiment results not generated yet")
    res = json.loads(f.read_text())
    for h, r in res["hypotheses"].items():
        dv = r["trades_dv"]
        again = ST.clustered(dv, "r_base")
        assert again["mean"] == pytest.approx(r["disc_val"]["base"]["mean"]), h
        assert again["se"] == pytest.approx(r["disc_val"]["base"]["se"]), h
