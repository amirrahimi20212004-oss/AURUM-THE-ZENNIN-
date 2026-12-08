"""Tests for the M-R1 market-conditions block. Run: python -m pytest -q test_conditions.py (from this directory)."""
import copy
import inspect
import json
import math
import typing

import numpy as np
import pytest

import audit_leakage as AUD
import conditions as CND
import cycle
import sources as S
from pit_store import NS


@pytest.fixture(scope="module")
def store():
    return S.build_store()


def decision_time(store, session):
    f = store.view(1_640_000_000 * NS).latest("cme.rth_session")[session]
    return int(f.value) + 390 * 60 * NS + 2 * NS


def at(store, session):
    return CND.describe(store.view(decision_time(store, session)), session)


def test_conditions_use_only_information_available_at_the_decision(store):
    for s in ("2019-07-30", "2020-03-19", "2021-06-21"):
        T = decision_time(store, s)
        base = json.dumps(CND.describe(store.view(T), s), sort_keys=True)
        assert base == json.dumps(CND.describe(AUD.truncated(store, T).view(T), s), sort_keys=True)     # nothing later is needed
        assert base == json.dumps(CND.describe(AUD.perturbed(store, T).view(T), s), sort_keys=True)     # nothing later is read


def test_incomplete_current_session_is_not_described(store):
    s = "2019-07-30"
    mid = int(store.view(1_640_000_000 * NS).latest("cme.rth_session")[s].value) + 120 * 60 * NS       # 11:30 ET
    c = CND.describe(store.view(mid), s)
    assert c["status"] == "UNAVAILABLE" and c["governed_regime"]["regime"] == "uncertain"


def test_insufficient_history_is_never_given_a_label(store):
    c = at(store, "2017-06-01")                               # about 40 sessions of history
    assert c["sessions_used"] < 252 and c["ret_252"] is None and c["rv20_percentile_252"] is None
    assert c["long_trend"] == "insufficient_history" and c["vol_state"] == "insufficient_history"
    g = c["governed_regime"]
    assert g["regime"] == "uncertain" and any(r.startswith("INSUFFICIENT_DATA") for r in g["reason_codes"])
    assert CND.labels(c) == dict(long_trend="insufficient_history", vol_state="insufficient_history", governed_regime="uncertain")


def test_values_match_an_independent_recomputation(store):
    s = "2019-07-30"
    v = store.view(decision_time(store, s))
    sess = v.latest("cme.rth_session")
    dates = [d for d in sorted(sess) if d <= s][-21:]
    b = v.bars
    closes = []
    for d in dates:
        i = int(np.searchsorted(b.ts_start, int(sess[d].value) + 389 * 60 * NS))
        assert b.ts_start[i] == int(sess[d].value) + 389 * 60 * NS
        closes.append(float(b.close[i]))
    ins = {int(b.instrument_id[int(np.searchsorted(b.ts_start, int(sess[d].value)))]) for d in dates}
    assert len(ins) == 1                                      # no contract change inside this window
    c = CND.describe(v, s)
    assert abs(c["ret_20"] - math.log(closes[-1] / closes[0])) < 1e-12
    assert abs(c["rv20_daily"] - np.diff(np.log(closes)).std(ddof=1)) < 1e-12


def test_contract_changes_are_removed_from_the_history(store):
    s = "2019-07-30"
    ser = CND.session_series(store.view(decision_time(store, s)), s)
    inst = np.array(ser["instrument"])
    k = np.flatnonzero(inst[1:] != inst[:-1]) + 1
    assert len(k) == ser["contract_changes"] >= 4
    for i in k:
        assert abs(ser["close"][i - 1] - ser["open"][i]) < 1e-6        # adjusted series is continuous at the change
        assert ser["raw_close"][i - 1] != ser["raw_open"][i]           # the raw series was not
    assert abs(ser["close"][-1] - ser["raw_close"][-1]) < 1e-9         # the most recent prices are unadjusted


def test_governed_taxonomy_and_condition_table_are_reused(store):
    from aurum_contracts import RegimeId
    from aurum_core.intelligence import regime as governed
    assert CND.GR is governed and CND.GF.average_true_range is not None
    seen = set()
    cal = sorted(store.view(1_640_000_000 * NS).latest("cme.rth_session"))
    picks = [next(d for d in cal if d >= x) for x in ("2018-02-08", "2019-07-30", "2019-08-05", "2020-03-23", "2020-06-08", "2021-06-21")]
    for s in picks:
        g = at(store, s)["governed_regime"]
        assert g["regime"] in typing.get_args(RegimeId) and g["regime"] not in ("accumulation", "distribution", "transition")
        seen.add(g["regime"])
        if g["regime"] == "bull_trend":
            assert g["trend_strength"] >= float(governed.TREND_STRENGTH_THRESHOLD) and g["expansion_ratio"] < float(governed.EXPANSION_RATIO_THRESHOLD)
        if g["regime"] in ("bull_expansion", "bear_expansion"):
            assert g["expansion_ratio"] >= float(governed.EXPANSION_RATIO_THRESHOLD)
    assert len(seen) >= 2 and "v1-research-defaults" in CND.GOVERNED_CONFIG and "unvalidated" in CND.GOVERNED_CONFIG


def test_conditions_are_descriptive_only(store):
    """The frozen forecast and decision rule never read the block: replacing it changes nothing."""
    assert "conditions" not in inspect.getsource(cycle.forecast) and "conditions" not in inspect.getsource(cycle.decide)
    s = "2019-07-30"
    v = store.view(decision_time(store, s))
    obs = cycle.observe(v, s)
    rel = cycle.relevance(v, obs)
    fc, dec = cycle.forecast(obs, rel), None
    dec = cycle.decide(obs, fc)
    obs2 = copy.deepcopy(obs)
    obs2.data["conditions"] = dict(long_trend="down", vol_state="high", governed_regime=dict(regime="bear_expansion"))
    assert cycle.forecast(obs2, cycle.relevance(v, obs2)) == fc and cycle.decide(obs2, fc) == dec
    assert obs.data["conditions"]["status"] == "OK" and obs.data["conditions"]["long_trend"] == "up"
