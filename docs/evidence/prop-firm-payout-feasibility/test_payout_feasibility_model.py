"""Deterministic tests for payout_feasibility_model.py (synthetic plans only).

Run:  python3 -m pytest -q docs/evidence/prop-firm-payout-feasibility
"""

from __future__ import annotations

import copy
import json
import random
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import payout_feasibility_model as m  # noqa: E402

BASE = {
    "id": "TEST-50K",
    "firm": "Test",
    "plan": "Test",
    "size": 50000,
    "costs": {
        "eval_fee_full": 100.0,
        "eval_fee_displayed": 80.0,
        "billing": "one_time",
        "reset_fee": 60.0,
        "activation_fee": 50.0,
        "funded_monthly_fee": 0.0,
    },
    "evaluation": {
        "present": True,
        "profit_target": 3000.0,
        "max_drawdown": 2000.0,
        "drawdown_type": "static",
        "drawdown_enforcement": "realtime",
        "drawdown_lock_offset": "none",
        "daily_loss_limit": "none",
        "daily_loss_type": "none",
        "consistency_max_day_share": "none",
        "min_days": 2,
        "max_trading_days": "none",
    },
    "funded": {
        "max_drawdown": 2000.0,
        "drawdown_type": "static",
        "drawdown_enforcement": "realtime",
        "drawdown_lock_offset": "none",
        "daily_loss_limit": "none",
        "daily_loss_type": "none",
        "consistency_max_day_share": "none",
    },
    "payout": {
        "min_cycle_days": 5,
        "min_qualifying_days": 5,
        "qualifying_day_min_profit": 100.0,
        "buffer": 0.0,
        "min_amount": 500.0,
        "max_first_amount": 1000.0,
        "max_pct_of_profit": "none",
        "trader_split_first": 0.9,
        "post_payout_threshold": "unchanged",
        "processing_business_days": 2,
    },
    "unmodelled_rules": [],
}


def plan(**overrides):
    raw = copy.deepcopy(BASE)
    for path, value in overrides.items():
        node = raw
        parts = path.split("__")
        for part in parts[:-1]:
            node = node[part]
        node[parts[-1]] = value
    p = m.Plan(
        id=raw["id"], firm=raw["firm"], plan=raw["plan"], size=raw["size"], raw=raw
    )
    return m.compile_plan(p, "full")


def const_source(pnl, lo=None, hi=None):
    day = (
        pnl,
        min(0.0, pnl) if lo is None else lo,
        max(0.0, pnl) if hi is None else hi,
    )
    return m.PnlSource("const", "const", True, lambda rng: (lambda: day))


def seq_source(days):
    def make(rng):
        it = iter(days)
        return lambda: next(it)

    return m.PnlSource("seq", "seq", True, make)


def campaign(cp, src, attempts=3, horizon=500, **kw):
    return m.run_campaign(cp, src, random.Random(1), False, attempts, horizon, **kw)


# --------------------------------------------------------------- validation


def test_unknown_rule_fails_visibly_with_every_gap():
    with pytest.raises(m.UnknownRule) as e:
        plan(
            evaluation__profit_target=None,
            payout__buffer=None,
            costs__activation_fee=None,
        )
    msg = str(e.value)
    for path in ("evaluation.profit_target", "payout.buffer", "costs.activation_fee"):
        assert path in msg


def test_daily_loss_limit_needs_known_type():
    with pytest.raises(m.UnknownRule, match=r"evaluation\.daily_loss_type"):
        plan(evaluation__daily_loss_limit=1000.0, evaluation__daily_loss_type=None)


def test_unsupported_drawdown_type_refused():
    with pytest.raises(m.UnknownRule, match="unsupported"):
        plan(funded__drawdown_type="mystery")


def test_explicit_none_is_accepted_but_null_is_not():
    cp = plan()
    assert cp.evaluation.dll is None and cp.evaluation.consistency is None
    with pytest.raises(m.UnknownRule):
        plan(evaluation__consistency_max_day_share=None)


def test_no_network_or_credentials_in_model_source():
    import ast

    tree = ast.parse((HERE / "payout_feasibility_model.py").read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    allowed = {
        "__future__",
        "argparse",
        "csv",
        "fnmatch",
        "json",
        "math",
        "random",
        "statistics",
        "sys",
        "dataclasses",
        "pathlib",
        "typing",
    }
    assert imported <= allowed, imported - allowed
    src = (HERE / "payout_feasibility_model.py").read_text()
    assert "environ" not in src and "getpass" not in src


# ---------------------------------------------------------------- mechanics


def test_constant_winner_passes_then_gets_paid():
    cp = plan()
    r = campaign(cp, const_source(1000.0))
    # Eval: 3 days to reach 3000 (min_days 2). Funded: 5 qualifying days.
    assert r.evals_passed == 1 and r.attempts == 1
    assert r.eligible and r.requested and r.paid
    assert r.gross_payout == 1000.0  # capped by max_first_amount
    assert r.trader_cash == pytest.approx(900.0)
    assert r.fees == pytest.approx(150.0)  # eval fee + activation
    assert r.days_to_paid == 3 + 5 + 2


def test_constant_loser_breaches_and_uses_resets():
    cp = plan()
    r = campaign(cp, const_source(-700.0), attempts=3)
    assert r.eval_breaches == 3 and not r.paid and not r.eligible
    assert r.fees == pytest.approx(100.0 + 60.0 + 60.0)


def test_realtime_enforcement_breaches_on_intraday_low():
    cp = plan()
    # Closes +100 but dips to -2000 intraday: realtime static DD breaches.
    r = campaign(cp, const_source(100.0, lo=-2000.0), attempts=1)
    assert r.eval_breaches == 1


def test_end_of_day_enforcement_ignores_intraday_low():
    cp = plan(evaluation__drawdown_enforcement="end_of_day")
    acct = m.Account(cp.evaluation, close_only=False)
    assert acct.trade_day((100.0, -2500.0, 200.0))
    assert acct.balance == 100.0


def test_eod_trailing_locks_at_offset():
    cp = plan(
        evaluation__drawdown_type="eod_trailing", evaluation__drawdown_lock_offset=0.0
    )
    acct = m.Account(cp.evaluation, close_only=False)
    for _ in range(3):
        acct.trade_day((1000.0, 0.0, 1000.0))
    # Peak 3000 -> trail 1000, but locked at 0 (start balance).
    assert acct.threshold == 0.0 and acct.locked
    acct.trade_day((4000.0, 0.0, 4000.0))
    assert acct.threshold == 0.0


def test_eod_trailing_without_lock_keeps_trailing():
    cp = plan(evaluation__drawdown_type="eod_trailing")
    acct = m.Account(cp.evaluation, close_only=False)
    acct.trade_day((2500.0, 0.0, 2500.0))
    assert acct.threshold == 500.0


def test_intraday_trailing_uses_conservative_ordering():
    cp = plan(evaluation__drawdown_type="intraday_trailing")
    acct = m.Account(cp.evaluation, close_only=False)
    # High of +1500 raises threshold to -500; a dip to -600 then breaches,
    # although the low would not breach the original -2000 threshold.
    assert not acct.trade_day((0.0, -600.0, 1500.0))


def test_hard_daily_loss_limit_breaches():
    cp = plan(
        evaluation__daily_loss_limit=500.0, evaluation__daily_loss_type="hard_breach"
    )
    acct = m.Account(cp.evaluation, close_only=False)
    assert not acct.trade_day((-100.0, -600.0, 0.0))


def test_soft_daily_stop_caps_the_day():
    cp = plan(
        evaluation__daily_loss_limit=500.0, evaluation__daily_loss_type="soft_day_stop"
    )
    acct = m.Account(cp.evaluation, close_only=False)
    assert acct.trade_day((-900.0, -900.0, 0.0))
    assert acct.balance == -500.0


def test_consistency_rule_delays_pass():
    cp = plan(evaluation__consistency_max_day_share=0.5)
    days = (
        [(3000.0, 0.0, 3000.0)]
        + [(500.0, 0.0, 500.0)] * 10
        + [(1000.0, 0.0, 1000.0)] * 20
    )
    out, d, _ = m.run_evaluation(cp, seq_source(days).draw(None), False, 100)
    # Needs total >= 6000 so that the 3000 day is <= 50%.
    assert out == "passed" and d == 7


def test_monthly_billing_charges_every_21_trading_days():
    cp = plan(costs__billing="monthly", evaluation__profit_target=10_000_000.0)
    out, d, extra = m.run_evaluation(cp, const_source(1.0).draw(None), False, 50)
    assert out == "horizon" and d == 50
    assert extra == pytest.approx(2 * 100.0)  # charges at day 21 and 42


def test_max_trading_days_expires():
    cp = plan(evaluation__max_trading_days=5, evaluation__profit_target=10_000.0)
    out, d, _ = m.run_evaluation(cp, const_source(100.0).draw(None), False, 100)
    assert out == "expired" and d == 5


def test_requestable_respects_buffer_pct_and_cap():
    cp = plan(
        payout__buffer=1000.0,
        payout__max_pct_of_profit=0.5,
        payout__max_first_amount=5000.0,
    )
    assert m.requestable(cp.payout, 1500.0) == 500.0
    assert m.requestable(cp.payout, 3000.0) == 1500.0
    assert m.requestable(cp.payout, 20000.0) == 5000.0


def test_eligible_but_not_requestable_is_not_a_request():
    cp = plan(payout__buffer=10_000.0)
    r = campaign(cp, const_source(150.0), attempts=1, horizon=40)
    assert r.eligible and not r.requested and not r.paid


def test_breach_during_processing_voids_payout_when_trading_on():
    cp = plan(payout__processing_business_days=3)
    days = (
        [(1000.0, 0.0, 1000.0)] * 3
        + [(400.0, 0.0, 400.0)] * 5
        + [(-5000.0, -5000.0, 0.0)] * 10
    )
    r = m.run_campaign(
        cp,
        seq_source(days),
        random.Random(1),
        False,
        1,
        100,
        trade_during_processing=True,
    )
    assert r.requested and not r.paid and r.funded_breaches == 1


def test_instant_funding_plan_has_no_evaluation():
    cp = plan(evaluation__present=False)
    assert not cp.has_eval and cp.evaluation is None
    r = campaign(cp, const_source(500.0))
    assert r.paid and r.evals_passed == 0 and r.fees == pytest.approx(150.0)


def test_honour_rate_scales_paid_and_cash():
    cp = plan()
    src = const_source(1000.0)
    runs = [campaign(cp, src) for _ in range(10)]
    s = m.summarise(cp, src, runs, 0.5, [])
    assert s.p_paid == pytest.approx(0.5)
    assert s.mean_trader_cash == pytest.approx(450.0)
    assert s.mean_net == pytest.approx(450.0 - 150.0)


# --------------------------------------------------------------- CLI / CSV


def _write_rules(tmp_path, raws):
    p = tmp_path / "rules.json"
    p.write_text(json.dumps({"date_checked": "test", "plans": raws}))
    return p


def test_cli_refuses_unknown_plan_and_intraday_without_data(tmp_path, capsys):
    good = copy.deepcopy(BASE)
    bad = copy.deepcopy(BASE)
    bad["id"] = "BAD-50K"
    bad["payout"]["buffer"] = None
    rules = _write_rules(tmp_path, [good, bad])
    csvp = tmp_path / "pnl.csv"
    csvp.write_text(
        "date,net_pnl\n"
        + "".join(f"2026-01-{i:02d},{(-1) ** i * 300}\n" for i in range(1, 31))
    )
    rc = m.main(["--rules", str(rules), "--pnl-csv", str(csvp), "--sims", "20"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "REFUSED BAD-50K" in out and "payout.buffer" in out
    assert "TEST-50K" in out and "REFUSED: plan has intraday rules" in out


def test_cli_close_only_flag_tags_results_optimistic(tmp_path, capsys):
    rules = _write_rules(tmp_path, [copy.deepcopy(BASE)])
    csvp = tmp_path / "pnl.csv"
    csvp.write_text(
        "net_pnl\n" + "\n".join(str(200 if i % 3 else -150) for i in range(60)) + "\n"
    )
    m.main(
        [
            "--rules",
            str(rules),
            "--pnl-csv",
            str(csvp),
            "--sims",
            "20",
            "--assume-close-only",
        ]
    )
    assert "OPTIMISTIC_NO_INTRADAY" in capsys.readouterr().out


def test_csv_with_intraday_columns_is_validated(tmp_path):
    csvp = tmp_path / "pnl.csv"
    csvp.write_text("net_pnl,intraday_low,intraday_high\n" + "100,50,200\n" * 30)
    with pytest.raises(SystemExit, match="inconsistent"):
        m.csv_source(csvp, "net_pnl", 5, 1.0)


def test_rules_only_mode(tmp_path, capsys):
    rules = _write_rules(tmp_path, [copy.deepcopy(BASE)])
    assert m.main(["--rules", str(rules), "--rules-only"]) == 0
    out = capsys.readouterr().out
    assert "TEST-50K" in out and "150" in out


def test_min_funded_profit_rule_only():
    cp = plan(payout__buffer=500.0, payout__min_amount=500.0)
    # max(buffer+min=1000, 5 qualifying days x 100 = 500)
    assert m.min_funded_profit(cp.payout) == 1000.0


def test_zero_edge_scenario_is_labelled_illustrative():
    srcs = m.default_scenarios(400.0)
    names = [s.name for s in srcs]
    assert any(n.startswith("zero_edge_WARNING") for n in names)
    assert all("ILLUSTRATIVE" in s.tags for s in srcs)


def test_parametric_intraday_bounds_hold():
    src = m.parametric_source("x", 10.0, 300.0, "t")
    nxt = src.draw(random.Random(3))
    for _ in range(2000):
        pnl, lo, hi = nxt()
        assert lo <= min(0.0, pnl) + 1e-9 and hi >= max(0.0, pnl) - 1e-9


def test_strict_mode_refuses_assumption_based_inputs():
    raw = copy.deepcopy(BASE)
    raw["field_confidence"] = {"evaluation.profit_target": "ADJUDICATED+ASSUMPTION"}
    p = m.Plan(id="X", firm="X", plan="X", size=1, raw=raw)
    m.compile_plan(p, "full", strict=False)
    with pytest.raises(m.UnknownRule, match=r"ADJUDICATED\+ASSUMPTION confidence"):
        m.compile_plan(p, "full", strict=True)
    raw["field_confidence"] = {"evaluation.profit_target": "VERIFIED"}
    m.compile_plan(
        m.Plan(id="X", firm="X", plan="X", size=1, raw=raw), "full", strict=True
    )


def test_unknown_reset_fee_reprices_at_full_fee():
    cp = plan(costs__reset_fee=None)
    r = campaign(cp, const_source(-700.0), attempts=2)
    assert r.fees == pytest.approx(200.0)


def test_post_payout_lock_at_numeric_offset():
    cp = plan(payout__post_payout_threshold=100.0)
    assert (
        cp.payout.post_payout == "locks_at_offset"
        and cp.payout.post_payout_offset == 100.0
    )
    days = (
        [(1000.0, 0.0, 1000.0)] * 3
        + [(400.0, 0.0, 400.0)] * 5
        + [(-50.0, -50.0, 0.0)] * 10
    )
    r = m.run_campaign(
        cp,
        seq_source(days),
        random.Random(1),
        False,
        1,
        100,
        trade_during_processing=True,
    )
    # After a $1,000 request at $2,000 profit, balance is $1,000 and the threshold locks at +$100.
    assert r.paid


def test_forced_live_transition_ends_path_without_payout():
    cp = plan(funded__forced_transition_day_profit=900.0)
    r = campaign(cp, const_source(1000.0), attempts=1)
    assert r.forced_transitions == 1 and not r.paid and not r.requested


def test_price_override_unblocks_unknown_price(tmp_path, capsys):
    raw = copy.deepcopy(BASE)
    raw["costs"]["eval_fee_full"] = None
    rules = _write_rules(tmp_path, [raw])
    m.main(["--rules", str(rules), "--rules-only"])
    assert "REFUSED TEST-50K" in capsys.readouterr().out
    m.main(["--rules", str(rules), "--rules-only", "--price", "TEST-*=123"])
    out = capsys.readouterr().out
    assert "REFUSED" not in out and "173" in out  # 123 + 50 activation


def test_cli_warns_results_are_single_account(tmp_path, capsys):
    rules = _write_rules(tmp_path, [copy.deepcopy(BASE)])
    m.main(["--rules", str(rules), "--scenario", "x:10:300", "--sims", "5"])
    assert "SINGLE-ACCOUNT RESULTS ONLY" in capsys.readouterr().out
