"""Synthetic tests for E-ECON-0 (no market outcome). Run: python -m pytest -q test_econ0.py"""
import os

import numpy as np
import pandas as pd
import pytest

import econ0 as E
import f1f2 as F
import f1f2_final as FF
from test_f1f2 import gen

DATES = [f"2019-{m:02d}-{d:02d}" for m, d in [(1, 15), (2, 12), (3, 12), (4, 16), (5, 14), (6, 11), (7, 16), (8, 13),
                                               (9, 10), (10, 15), (11, 12), (12, 10)]] + \
        [f"2020-{m:02d}-14" for m in range(1, 9)]


def synth_sessions(n=20, n_changes=4000):
    out = []
    for i, d in enumerate(DATES[:n]):
        S = F.Session.from_records(gen(100 + i, date=d, n_changes=n_changes), d, "synthetic")
        out.append((d, int(d[:4]), S, E.build(S)))
    return out


def test_full_pipeline_runs_on_synthetic_and_reports_all_endpoints():
    res, trades = E.analyse(synth_sessions(), "synthetic", boot=200)
    for k in ("rho", "rho_boot_5_95", "rho_cr1_one_sided_95", "rho_by_year", "trading_forward_only",
              "trading_crossfit_sensitivity_base"):
        assert k in res
    assert set(res["trading_forward_only"]) == {"base_kappa0.0", "base_kappa2.0", "stress_kappa0.0", "stress_kappa2.0"}
    # forward-only: only sessions after the first MIN_TRAIN (by date) can trade
    T = trades["base_kappa0.0"]
    traded = T[T.get("marker").isna()].session.unique() if "marker" in T else []
    assert all(s in DATES[16:20] for s in traded)
    # synthetic martingale: no predictive strength -> STOP
    dec, why = E.decide(res)
    assert dec == "STOP", (res["rho_boot_5_95"], res["rho_cr1_one_sided_95"])


def test_decision_rule_branches():
    base = dict(rho=0.0, rho_boot_5_95=[-0.01, 0.02], rho_cr1_one_sided_95=[-0.01, 0.02],
                trading_forward_only={"base_kappa0.0": {"net_per_trade": -0.1}})
    assert E.decide(base)[0] == "STOP"
    inc = dict(base, rho=0.09, rho_boot_5_95=[0.05, 0.13], rho_cr1_one_sided_95=[0.05, 0.12])
    assert E.decide(inc)[0] == "INCONCLUSIVE"
    cont = dict(base, rho=0.12, rho_boot_5_95=[0.07, 0.16], rho_cr1_one_sided_95=[0.08, 0.16],
                trading_forward_only={"base_kappa0.0": {"net_per_trade": 0.2}})
    assert E.decide(cont)[0] == "CONTINUE"
    assert E.decide(dict(cont, trading_forward_only={"base_kappa0.0": {"net_per_trade": -0.2}}))[0] == "INCONCLUSIVE"
    # the more conservative (larger) upper bound governs STOP
    assert E.decide(dict(base, rho_cr1_one_sided_95=[-0.01, 0.11]))[0] == "INCONCLUSIVE"


def test_protected_data_guards():
    with pytest.raises(PermissionError):
        E.session_path("2022-01-03")
    with pytest.raises(PermissionError):
        E.session_path("2024-05-01")
    with pytest.raises(PermissionError):
        E.session_path("../../mbp-1/x")
    p = E.session_path("2019-07-15")
    assert p.parent == E.DATA.resolve()
    man = E.guard_manifest()
    assert len(man) == 20 and (pd.to_datetime(man.session) <= "2021-12-31").all()


def test_lock_requires_flag_and_scoped_unlock(monkeypatch):
    monkeypatch.delenv("AURUM_ANALYSIS", raising=False)
    with pytest.raises(PermissionError):
        FF._check("market")                                 # no flag: full-study lock applies
    monkeypatch.setenv("AURUM_ANALYSIS", "e_econ_0")
    if not (FF.HERE / "ECON0_UNLOCK.json").exists():
        with pytest.raises(PermissionError):
            FF._check("market")
    with pytest.raises(SystemExit):
        monkeypatch.setenv("AURUM_ANALYSIS", "other")
        E.main()


def test_econ0_does_not_reference_protected_paths_or_other_horizons():
    src = (E.HERE / "econ0.py").read_text()
    for bad in ("2022", "2023", "2024", "holdout", "VAL", "h_s=30", "h_s=300", "ofi10", "qi\"", "tsv60"):
        assert bad not in src.replace('"2021-12-31"', ""), bad
