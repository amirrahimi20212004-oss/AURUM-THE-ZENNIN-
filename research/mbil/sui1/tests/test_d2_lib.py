"""D2 evaluation library on SYNTHETIC sessions (smoke seed 99). No market data."""
import numpy as np

from sui1 import d2 as D
from sui1 import engine as EN
from sui1 import synth as SY


def _sess(n=40, scen=None, rep=11):
    v = np.ones((n, 13)) if scen is None else scen
    return SY.scenario(SY.rng_for(99, rep), v)


def test_evaluation_set_and_exclusions():
    ss = _sess(10)
    ss[3] = dict(ss[3], n_bars=370)
    ev, c = D.evaluation_set(ss)
    assert c["total"] == 35 and c["included"] == 34 and c["short_session"] == 1 and c["no_baseline"] == 20
    assert len(ev) == 14 and str(ss[3]["date"].date()) not in ev


def test_cell_metrics_and_bootstrap_shapes():
    v = np.vstack([np.r_[[0.5] * 6, [3] * 7] for _ in range(30)])
    ss = _sess(scen=v, rep=12)
    recs = EN.run(ss, instrument="NQ", segment="T")
    ev, _ = D.evaluation_set(ss)
    cands = D.candidates(recs, ev)
    chg = D.per_session_changes(recs, ev)
    cnt = D.resample_counts(len(ev), np.random.default_rng(1), B=500)
    m = D.cell_metrics(cands, chg, ev, {}, "C->E", cnt)
    assert m["status_counts"]["CONFIRMED"] > 0 and 0 <= m["M2_confirmation_rate"] <= 1
    assert m["M2_ci"][0] <= m["M2_confirmation_rate"] <= m["M2_ci"][1]
    assert m["F2_sufficient"] == (m["status_counts"]["CONFIRMED"] >= 100)
    assert set(D.t1_by_bar(cands)) <= {"C->E", "B->D"}


def test_truncation_and_mutation_checks_on_synthetic():
    ss = _sess(3, rep=13)
    recs = EN.run(ss, instrument="NQ", segment="T")
    f1 = D.truncation_check(ss, recs, "T", [26, 27])
    assert f1 == dict(truncations=26, mismatches=0, examples=[])
    mut = D.mutation_check(ss, "T", recs, np.random.default_rng(2))
    assert mut["hash_identical"] and mut["side_rows_visible_as_of_last"] == 0


def test_projection_mapping():
    base = dict(stability_vol_change="stable", stability_directionality="stable")
    p = lambda v, d, **k: D.project(dict(base, vol_change_confirmed=v, directionality_confirmed=d, **k))  # noqa: E731
    assert p("expanding", "directional_up") == "bull_expansion"
    assert p("neutral", "directional_down") == "bear_trend"
    assert p("contracting", "balanced") == "compression" and p("expanding", "balanced") == "balanced_range"
    assert p("neutral", "intermediate") == "uncertain" and p("insufficient_data", "balanced") == "uncertain"
    assert p("neutral", "balanced", stability_vol_change="transitioning") == "transition"


def test_m8_and_vol_strata_run():
    ss = _sess(70, rep=14)
    recs = EN.run(ss, instrument="NQ", segment="T")
    ev, _ = D.evaluation_set(ss)
    out = D.m8(recs, ev, np.random.default_rng(3), n=20)
    assert out["sampled"] == 20 and sum(out["governed_reasons"].values()) == 20
    strata = D.vol_strata(ss)
    assert set(strata.values()) <= {"low", "normal", "high", "insufficient"}
