"""Synthetic and integrity tests for the Conditional Edge Engine.

Run from research/conditional:  OMP_NUM_THREADS=1 python -m pytest -q tests/test_cee.py
Real data is touched only for (a) guard tests, (b) reproducing already-published aggregates, (c) causality of
features. No conditional outcome on real data is computed here.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cee import environment as E  # noqa: E402
from cee import evaluate as EV  # noqa: E402
from cee import guard, investigate as INV, ledger as L, mechanisms as MECH, priority as PR, store as ST  # noqa: E402

DATES = pd.bdate_range("2017-04-03", "2021-12-30").strftime("%Y-%m-%d")


# ---------------------------------------------------------------- synthetic generators
def synth(seed, effect=0.0, freq=1 / 3, persist=0.8, sd=30.0, n_cond=16, plant=0, one_episode=False):
    """One trade per session, net ~ N(0, sd). n_cond persistent binary conditions (Markov, given frequency).
    `effect` is added to trades where condition `plant` holds (or only inside its 2020 shock episode)."""
    rng = np.random.default_rng(seed)
    N = len(DATES)
    p11 = persist
    p01 = freq * (1 - p11) / (1 - freq)
    conds = {}
    for j in range(n_cond):
        c = np.zeros(N, bool)
        c[0] = rng.random() < freq
        for i in range(1, N):
            c[i] = rng.random() < (p11 if c[i - 1] else p01)
        conds[f"c{j}"] = pd.Series(c, index=DATES)
    net = rng.normal(0, sd, N)
    if effect:
        m = conds[f"c{plant}"].values.copy()
        if one_episode:
            d = pd.DatetimeIndex(DATES)
            m &= (d >= "2020-02-01") & (d <= "2020-06-30")
            conds[f"c{plant}"] = pd.Series(conds[f"c{plant}"].values | ((d >= "2020-02-01") & (d <= "2020-06-30")), index=DATES)
            m = conds[f"c{plant}"].values & (d >= "2020-02-01") & (d <= "2020-06-30")
        net[m] += effect
    t = pd.DataFrame(dict(session_date=DATES, net_pts=net, entry_min=360, entry_ts=pd.to_datetime(DATES)))
    return t, conds


# ---------------------------------------------------------------- protection guard
@pytest.mark.parametrize("p", sorted(guard.DENY) + sorted(guard.SLICE_ONLY))
def test_protected_files_refused(p):
    with pytest.raises(guard.ProtectedDataError):
        guard.check_path(p)


def test_protected_orderbook_pieces_refused():
    pieces = sorted((guard.DATA / "databento/mbp-1").glob("*.dbn.zst"))
    late = [x for x in pieces if x.name.split("_")[3][:4] >= "2022"]
    assert late, "expected protected pieces on disk"
    for x in late:
        with pytest.raises(guard.ProtectedDataError):
            guard.check_path(x)
    early = [x for x in pieces if x.name.split("_")[3][:4] <= "2021"][:3]
    for x in early:
        guard.check_path(x)


def test_date_guard_and_csv_reader(tmp_path):
    with pytest.raises(guard.ProtectedDataError):
        guard.assert_dev_dates(["2021-12-31", "2022-01-03"])
    f = tmp_path / "x.csv"
    pd.DataFrame(dict(date=["2021-12-30", "2022-01-04"], v=[1, 2])).to_csv(f, index=False)
    with pytest.raises(guard.ProtectedDataError):
        guard.read_csv(f, date_col="date")


def test_lse_loader_slices_to_dev_and_drops_tail():
    m = guard.lse_market_dev()
    assert m.days.max() < guard.PROTECTED_FROM and m.S == len(m.days)
    for a in ("O", "C", "split", "tradeable"):
        assert len(getattr(m, a)) == m.S
    assert set(np.unique(m.split)) == {"DEV"}
    assert m.sh_t is None and m.d is None
    assert all(len(v) == m.S for v in m.F.values()) and all(len(v) == m.S for v in m.vp.values())


def test_ab_loader_returns_dev_tables_only():
    T = guard.ab_trades_dev()
    assert set(T) == {"A1", "A2", "A3", "A4", "B-A", "B-B", "B-Bt", "B-E", "B-F"}


def test_store_and_environment_refuse_protected_dates():
    t = pd.DataFrame(dict(session_date=["2022-01-03"], entry_min=[0]))
    with pytest.raises(guard.ProtectedDataError):
        ST._finish(t.assign(**{c: 0 for c in ST.COLUMNS if c not in t}))


# ---------------------------------------------------------------- recovery integrity (published aggregates)
@pytest.fixture(scope="module")
def ex1():
    return ST.ex1_trades()


def test_ex1_regeneration_matches_stored_daily_outcomes_exactly(ex1):
    res = ST.ex1_integrity(ex1)
    assert all(v["exact_match"] for v in res.values()), res
    assert {k: v["trades"] for k, v in res.items()} == {"S1": 945, "S2": 967, "S3": 1411, "S4": 599}


def test_ex1_execution_fields_consistent(ex1):
    assert np.allclose(ex1.gross_pts - ex1.cost_pts, ex1.net_pts)
    assert np.allclose(ex1.direction * (ex1.exit_px - ex1.entry_px) - 4.5 / 20, ex1.net_pts)
    assert (ex1.cost_pts >= 4.5 / 20 + 0.25 - 1e-9).all()                   # commission + entry tick at least
    tgt = ex1.exit_reason == "target"                                          # limit exits: no exit slippage
    assert np.allclose(ex1.cost_pts[tgt], 4.5 / 20 + 0.25) and (ex1.cost_pts[~tgt] >= 4.5 / 20 + 0.5 - 1e-9).all()
    assert (ex1.exit_min >= ex1.entry_min).all()


def test_ab_recovery_matches_registry():
    a = ST.ab_trades()
    res = ST.ab_integrity(a)
    assert all(v["n_match"] and v["mean_R_match"] for v in res.values()), res


# ---------------------------------------------------------------- point-in-time features
@pytest.fixture(scope="module")
def env():
    return E.build()


def test_attach_refuses_features_known_after_entry(env, ex1):
    s4 = ex1[ex1.variant == "S4"]                       # enters at 09:31
    with pytest.raises(E.LeakageError):
        E.attach(s4, env, ["or_width"])               # known at 10:00
    E.attach(s4, env, ["gap", "rv20", "release_0830"])
    with pytest.raises(E.LeakageError):
        E.attach(s4, env, ["day_range_rel"])
    with pytest.raises(E.LeakageError):
        E.attach(s4, env, ["no_such_feature"])


def test_daily_conditions_are_prefix_invariant():
    m = guard.cme_market_dev()
    base = E._daily_conditions(m)
    m2 = copy.copy(m)
    k = 800
    m2.C = m.C.copy()
    m2.C[k:] *= np.exp(np.random.default_rng(1).normal(0, 0.02, (m.S - k, 1)))
    m2.rth_high, m2.rth_low = m.rth_high.copy(), m.rth_low.copy()
    m2.rth_high[k:] *= 1.05
    pert = E._daily_conditions(m2)
    pd.testing.assert_frame_equal(base.iloc[:k + 1], pert.iloc[:k + 1])       # session k uses data up to k-1 only


def test_tercile_thresholds_use_training_sessions_only(env):
    train = env.index[env.index < "2020-01-01"]
    lo, hi, _ = INV.tercile_rule(env, "relvol30", train, "high")
    e2 = env.copy()
    e2.loc[e2.index >= "2020-01-01", "relvol30"] *= 10
    lo2, hi2, _ = INV.tercile_rule(e2, "relvol30", train, "high")
    assert (lo, hi) == (lo2, hi2)


def test_ex1_feature_decision_times_respected(env, ex1):
    for v, feats in (("S1", ["relvol30", "gap", "prev_eff", "release_0830"]), ("S2", ["or_drive", "relvol30", "opex_week"]),
                     ("S3", ["on_range", "eff30", "va_width", "any_release"]), ("S4", ["on_range", "gap", "fb5", "vol_exp"])):
        E.attach(ex1[ex1.variant == v], env, feats)


# ---------------------------------------------------------------- evaluator: execution and statistics
def test_stress_cost_applied_per_trade():
    t, c = synth(0)
    r = EV.evaluate(t, c["c0"], B=200)
    assert r["mean_stress_cond"] == pytest.approx(r["mean_net_cond"] - ST.STRESS_EXTRA_PTS)


def test_null_familywise_error_controlled():
    """200 null datasets x 16 persistent conditions; Holm over the pilot's primary p. FWER must stay near 5%."""
    hits, any_promising, raw = 0, 0, 0
    for sd in range(200):
        t, conds = synth(1000 + sd)
        p, res = {}, {}
        for k, c in conds.items():
            res[k] = EV.evaluate(t, c, B=300, seed=sd)
            p[k] = res[k]["p_diff_gt0"]
        h = EV.holm(p)
        hits += min(h.values()) < 0.05
        any_promising += any(EV.robustness_flags(res[k], h[k])["all"] for k in res)
        raw += any(EV.robustness_flags(res[k], p[k])["all"] for k in res)
    assert hits / 200 <= 0.08, hits
    assert any_promising / 200 <= 0.05, any_promising
    assert raw > any_promising          # raw p would leak false 'promising' conditions: the adjusted p is mandatory


def test_planted_condition_detected_at_mde():
    """Effect sized at the design MDE (difference of means, Holm over 16) is detected in >= 75% of runs."""
    n1 = len(DATES) / 3
    eff = PR.mde(30.0 * np.sqrt(1 / n1 + 1 / (2 * n1)) * np.sqrt(n1), n1, 0.05 / 16)
    found = 0
    for sd in range(100):
        t, conds = synth(2000 + sd, effect=eff, plant=3)
        p = {k: EV.evaluate(t, c, B=400, seed=sd)["p_diff_gt0"] for k, c in conds.items()}
        found += EV.holm(p)["c3"] < 0.05
    assert found / 100 >= 0.75, found


def test_single_episode_effect_rejected_by_robustness_rules():
    rejected = 0
    for sd in range(50):
        t, conds = synth(3000 + sd, effect=60.0, plant=0, one_episode=True)
        r = EV.evaluate(t, conds["c0"], B=300, seed=sd)
        f = EV.robustness_flags(r, r["p_diff_gt0"])          # one prespecified condition: no adjustment needed
        rejected += not f["all"]
    assert rejected / 50 >= 0.9, rejected


def test_matched_control_preserves_frequency_and_is_uniform_under_null():
    ps = []
    for sd in range(150):
        t, conds = synth(4000 + sd, n_cond=1)
        ps.append(EV.evaluate(t, conds["c0"], B=100, seed=sd)["p_shift"])
    assert 0.03 <= np.mean(np.array(ps) < 0.1) <= 0.18


# ---------------------------------------------------------------- investigator
def test_winner_contrast_controls_error_under_null():
    """Winners' features on null data: after Holm, <= ~5% of datasets show any 'distinctive' feature."""
    false = 0
    for sd in range(60):
        t, conds = synth(5000 + sd, n_cond=8)
        env = pd.DataFrame({k: v.astype(float) + np.random.default_rng(sd).normal(0, 1, len(v)) for k, v in conds.items()})
        for k in env:
            E.CATALOGUE[k] = E.Feature(k, 0, "synthetic", "")
        res = INV.contrast(t, env, list(env), env.index, B=300, seed=sd)
        false += (res.p_holm < 0.05).any()
    assert false / 60 <= 0.10, false


def test_period_scan_false_alarm_rate():
    flagged = 0
    for sd in range(60):
        t, _ = synth(6000 + sd, n_cond=1)
        r = INV.periods(t, pd.Index(DATES), window=60, B=300, seed=sd)
        flagged += bool(r["profitable_periods"])
    assert flagged / 60 <= 0.08, flagged


def test_concentration_and_drift_attribution():
    t = pd.DataFrame(dict(net_pts=[100.0] + [-1.0] * 99))
    c = INV.concentration(t)
    assert c["total_without_top1pct"] == pytest.approx(-99.0)
    tr = pd.DataFrame(dict(direction=[1, 1, 1, 1], entry_px=[100.0] * 4, exit_px=[101.0, 103.0, 99.0, 101.0]))
    d = INV.drift_attribution(tr)
    assert d["drift_component"] == pytest.approx(1.0) and d["timing_component"] == pytest.approx(0.0)


# ---------------------------------------------------------------- ledger
def test_ledger_rules(tmp_path):
    lg = L.Ledger(tmp_path / "l.csv")
    cid = lg.register("EX1", "S2", "rv20", "rv20 >= train 2/3-q", "EXPLORATORY", ("2017-04-03", "2019-12-31"), "spec")
    assert lg.rows[-1]["seen_before"] == "yes"                       # allowed for development (owner correction)
    with pytest.raises(L.LedgerError):
        lg.register("EX1", "S2", "rv20", "rv20 >= train 2/3-q", "EXPLORATORY", ("2017-04-03", "2019-12-31"), "spec")
    with pytest.raises(L.LedgerError):
        lg.register("EX1", "S2", "relvol30", "high", "INDEPENDENT_CONFIRMATION", ("2020-01-01", "2021-12-31"), "spec")
    lg.register("EX1", "S2", "relvol30", "high", "DEV_CHRONO_CHECK", ("2020-01-01", "2021-12-31"), "spec")
    with pytest.raises(L.LedgerError):                              # discovered on these observations already
        lg2 = L.Ledger(tmp_path / "l2.csv")
        lg2.used = {}
        lg2.register("X", "v", "f", "r", "EXPLORATORY", ("2010-01-01", "2016-12-31"), "s")
        lg2.register("X", "v", "f", "r", "INDEPENDENT_CONFIRMATION", ("2010-01-01", "2016-12-31"), "s")
    lg3 = L.Ledger(tmp_path / "l3.csv")
    lg3.register("EX1", "S2", "relvol30", "high", "INDEPENDENT_CONFIRMATION", ("2010-06-06", "2016-12-31"), "spec")
    assert cid == "C0001" and lg.family_count("EX1") == 2


# ---------------------------------------------------------------- mechanism registry and grading
def _entry(**kw):
    e = dict(entry_id="CM-T", parent="EX1/S2", condition={"relvol30": [1.2, 99.0]},
             feature_definition=dict(definition="relvol30 >= train 2/3-q", avail_min=30), economic_rationale="x",
             competing_explanations=[dict(kind="liquidity_volume", falsification_test="y"),
                                     dict(kind="statistical_coincidence", falsification_test="episode rule")],
             supporting_evidence=[], contradictory_evidence=[], historical_performance={}, validation_status="OBSERVED_CORRELATION",
             failure_conditions=[], markets=["NQ"], horizons=["intraday"], estimated_economic_value=None,
             data_requirements=[], limitations=[], ledger_rows=["C0001"], learned_at="2026-11-12")
    e.update(kw)
    return e


def test_registry_validation_and_advisory_only():
    MECH.validate(_entry())
    with pytest.raises(MECH.RegistryError):
        MECH.validate(_entry(competing_explanations=[dict(kind="liquidity_volume", falsification_test="y")]))
    with pytest.raises(MECH.RegistryError):
        MECH.validate(_entry(action="BUY"))
    with pytest.raises(MECH.RegistryError):
        MECH.validate(_entry(validation_status="INDEPENDENTLY_VALIDATED"))
    m = MECH.environment_match([_entry()], {"relvol30": 2.0}, "2027-01-01")[0]
    assert m["condition_holds"] and not m["favourable_environment_match"] and not m["may_inform_decisions"]
    assert MECH.environment_match([_entry()], {"relvol30": 2.0}, "2026-01-01") == []      # not yet learned


def test_grading_caps_exploration():
    r = dict(mean_net_cond=5.0, p_cond_gt0=0.001, p_diff_gt0=0.001)
    assert PR.grade("EXPLORATORY", r, {"all": True}, True, True, 0.001) == "PLAUSIBLE_MECHANISM"
    assert PR.grade("PRESPECIFIED", r, {"all": True}, True, True, 0.001) == "SUPPORTED_MECHANISM_DEV"
    assert PR.grade("PRESPECIFIED", r, {"all": True}, False, True, 0.001) == "OBSERVED_CORRELATION"
    assert PR.grade("INDEPENDENT_CONFIRMATION", r, {"all": True}, True, True, 0.001) == "INDEPENDENTLY_VALIDATED"
    assert PR.futile(sd=33, n_eff=137, m_family=52, plausible_effect=2.0)


def test_c2_cme_signals_regenerate_e1_set_exactly():
    """Implementation check for C2 (structural, no outcomes): frozen BV2-VA signal code on the CME grid with E1's
    session rules reproduces the stored E1 signal set exactly on sessions tradeable on both tapes."""
    sys.path.insert(0, str(guard.ROOT / "research/two_model/src"))
    from signals import model_b2_candidates
    C, Lm = ST.cme_market_e1_rules(), guard.lse_market_dev()
    cc = model_b2_candidates(C, "VA")
    dl = {str(d.date()) for d, t in zip(Lm.days, Lm.tradeable) if t}
    dc = {str(d.date()) for d, t in zip(C.days, C.tradeable) if t}
    kc = {(str(C.days[s].date()), k, x) for s, k, x in zip(cc.s, cc.k, cc.dir) if str(C.days[s].date()) in dl & dc}
    ref = pd.read_csv(guard.ROOT / "research/two_model/e1/cme_dev_bv2va_signals.csv")
    assert kc == set(zip(ref.date.astype(str), ref.k, ref.dir))
