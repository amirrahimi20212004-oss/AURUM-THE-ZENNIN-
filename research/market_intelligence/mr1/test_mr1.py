"""M-R1 point-in-time boundary tests. Run: python -m pytest -q test_mr1.py (from this directory)."""
import copy
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import cycle
import investigate as INV
import outcomes as OUT
import replay
import sources as S
from ledger import ChainLog, verify
from pit_store import NS, PROTECTED_FROM_NS, BarTable, Fact, FutureAccessError, ImmutableStoreError, PITStore, \
    ProtectedDataError

ET = "America/New_York"


def et(s):
    return int(pd.Timestamp(s, tz=ET).tz_convert("UTC").value)


@pytest.fixture(scope="module")
def store():
    return S.build_store()


def decision_time(store, session):
    f = store.view(et("2021-12-30 00:00")).latest("cme.rth_session")[session]
    return int(f.value) + 390 * 60 * NS + 2 * NS


# ------------------------------------------------------------------ revisions & delayed publication
def test_delayed_publication_cpi(store):
    assert "2019-06-01" not in store.view(et("2019-07-11 08:30:30")).latest("alfred.CPIAUCSL")
    f = store.view(et("2019-07-11 08:31:00")).latest("alfred.CPIAUCSL")["2019-06-01"]
    assert f.vintage == "2019-07-11" and f.published_at == et("2019-07-11 08:30") and f.quality == "ASSUMED_TIME"


def test_revisions_visible_only_after_revision_date(store):
    first = store.view(et("2019-07-05 09:00")).latest("alfred.PAYEMS")["2019-06-01"]
    later = store.view(et("2019-08-02 09:00")).latest("alfred.PAYEMS")["2019-06-01"]
    assert first.vintage == "2019-07-05" and later.vintage == "2019-08-02"
    assert later.revision_of == "2019-07-05" and later.value != first.value
    # the revised value is invisible the day before it was published
    assert store.view(et("2019-08-01 16:00")).latest("alfred.PAYEMS")["2019-06-01"].value == first.value


def test_seasonal_factor_revision_vintage(store):
    rev = [f for f in store.facts if f.series == "alfred.CPIAUCSL" and f.vintage == "2019-02-11"]
    assert rev and all(f.revision_of is not None for f in rev)


# ------------------------------------------------------------------ unavailable sources are explicit
def test_unavailable_sources_fail_closed(store):
    T = decision_time(store, "2019-07-30")
    obs = cycle.observe(store.view(T), "2019-07-30")
    assert "bls:release_schedule" in obs.unavailable and "cftc:cot_history" in obs.unavailable
    assert obs.data["macro_calendar_status"] == "unavailable"          # aurum_core semantics: not "clear"
    assert obs.data["macro_release_in_horizon"] == "UNKNOWN"
    assert obs.data["fomc_calendar_status"] == "available"
    rel = {r["block"]: r for r in cycle.relevance(store.view(T), obs)}
    assert rel["B_macro_release"]["status"] == "UNKNOWN_SCHEDULE_UNAVAILABLE"
    assert rel["B_positioning"]["status"] == "UNAVAILABLE"


# ------------------------------------------------------------------ future access attempts
def test_future_bar_access_raises(store):
    T = decision_time(store, "2019-07-30")
    v = store.view(T)
    nxt = json.loads(v.latest("cme.rth_session")["2019-07-30"].payload)["next_t0"]
    with pytest.raises(FutureAccessError):
        v.bar_index(nxt)
    with pytest.raises(FutureAccessError):
        v.bars_between(T - 60 * NS, nxt)
    assert v.bars.ts_start.max() + 61 * NS <= T            # truncated table: nothing unavailable leaks


def test_outcome_gate(store):
    T = decision_time(store, "2019-07-30")
    v = store.view(T)
    obs = cycle.observe(v, "2019-07-30")
    dec = dict(session_t0=int(v.latest("cme.rth_session")["2019-07-30"].value), next_t0=obs.data["next_t0"])
    with pytest.raises(OUT.OutcomeNotYetAvailable):
        OUT.simulate(store.view(OUT.exit_time(obs.data["next_t0"]) - 1), dec)


def test_fomc_statement_content_not_visible_before_release(store):
    v = store.view(et("2019-07-31 13:59:59"))
    assert not [f for f in v.facts("fomc.statement_released") if f.event_time == "2019-07-31"]
    assert [f for f in v.facts("fomc.statement_scheduled") if f.event_time == "2019-07-31"]
    assert [f for f in store.view(et("2019-07-31 14:01")).facts("fomc.statement_released") if f.event_time == "2019-07-31"]


# ------------------------------------------------------------------ protected data and immutability
def test_protected_period_refused():
    s = PITStore()
    with pytest.raises(ProtectedDataError):
        s.add(Fact(source="x", series="x", event_time="2022-01-03", available_at=PROTECTED_FROM_NS + 1))
    with pytest.raises(ProtectedDataError):
        s.add(Fact(source="x", series="x", event_time="2021-12-01", available_at=PROTECTED_FROM_NS))
    with pytest.raises(ProtectedDataError):
        s.set_bars(BarTable(*(np.array([PROTECTED_FROM_NS], dtype=np.int64),) * 7))
    s.seal()
    with pytest.raises(ProtectedDataError):
        s.view(PROTECTED_FROM_NS)


def test_store_immutable_after_seal_and_no_duplicates():
    s = PITStore()
    f = Fact(source="x", series="x", event_time="2019-01-01", available_at=1)
    s.add(f); s.add(f)
    with pytest.raises(ImmutableStoreError):
        s.seal()
    s2 = PITStore(); s2.add(f); s2.seal()
    with pytest.raises(ImmutableStoreError):
        s2.add(replace(f, event_time="2019-02-01"))


def test_real_store_has_no_protected_data(store):
    assert store.bars.ts_start.max() < PROTECTED_FROM_NS
    assert max(f.available_at for f in store.facts) < PROTECTED_FROM_NS


# ------------------------------------------------------------------ market-session changes
def test_dst_and_holiday_sessions(store):
    sess = store.view(et("2021-12-30 00:00")).latest("cme.rth_session")
    assert pd.Timestamp(int(sess["2019-01-15"].value), tz="UTC").hour == 14   # EST
    assert pd.Timestamp(int(sess["2019-07-15"].value), tz="UTC").hour == 13   # EDT
    assert "2019-07-04" not in sess and "2019-07-03" not in sess              # holiday / early close excluded
    assert json.loads(sess["2019-07-02"].payload)["overnight_valid"] is False  # next real session is an early close
    assert json.loads(sess["2019-07-05"].payload)["overnight_valid"] is True
    dec = cycle.decide(cycle.observe(store.view(decision_time(store, "2019-07-02")), "2019-07-02"),
                       {"status": "OK"})
    assert dec["action"] == "WAIT" and "DATA_GATE" in dec["reason"]


# ------------------------------------------------------------------ prefix invariance and future perturbation
def _truncated_store(store, T):
    s = PITStore()
    b = store.bars
    keep = b.available_at <= T
    s.set_bars(BarTable(*(a[keep] for a in (b.ts_start, b.open, b.high, b.low, b.close, b.volume, b.instrument_id))))
    for f in store.facts:
        if f.available_at <= T:
            s.add(f)
    return s.seal()


def _cycle(store, session):
    T = decision_time(store, session)
    v = store.view(T)
    obs = cycle.observe(v, session)
    rel = cycle.relevance(v, obs)
    fc = cycle.forecast(obs, rel)
    return json.dumps(dict(o=obs.data, r=rel, f=fc, d=cycle.decide(obs, fc)), sort_keys=True, default=str)


@pytest.mark.parametrize("session", ["2019-07-30", "2019-08-01"])
def test_prefix_invariance(store, session):
    T = decision_time(store, session)
    assert _cycle(store, session) == _cycle(_truncated_store(store, T), session)


def test_future_perturbation_does_not_change_decision(store):
    session = "2019-07-30"
    T = decision_time(store, session)
    s2 = copy.deepcopy(store)
    fut = s2.bars.available_at > T
    s2.bars.close[fut] *= 1.5; s2.bars.open[fut] *= 0.5
    assert _cycle(store, session) == _cycle(s2, session)


# ------------------------------------------------------------------ immutable logs and determinism
def test_chain_log_tamper_and_time_order(tmp_path):
    lg = ChainLog(tmp_path / "x.jsonl")
    lg.append(dict(t=1, a=1)); lg.append(dict(t=2, a=2))
    assert verify(tmp_path / "x.jsonl")[0]
    with pytest.raises(ValueError):
        lg.append(dict(t=1, a=3))
    txt = (tmp_path / "x.jsonl").read_text().replace('"a":1', '"a":9')
    (tmp_path / "x.jsonl").write_text(txt)
    assert not verify(tmp_path / "x.jsonl")[0]


def test_replay_deterministic(store, tmp_path):
    ss = ["2019-07-29", "2019-07-30", "2019-07-31"]
    a = replay.run(store, ss, tmp_path / "a", code_version="test")
    b = replay.run(store, ss, tmp_path / "b", code_version="test")
    assert a["log_heads"] == b["log_heads"] and a["decisions"] == 3
    for k in ("decisions", "evaluations"):
        assert verify(tmp_path / "a" / f"{k}.jsonl")[0]


# ------------------------------------------------------------------ investigator
def _dec_ev(inside, gross, net, direction=1):
    dec = dict(t=et("2019-08-12 16:00:02"), exit_available_at=et("2019-08-13 09:31:01"), session="2019-08-12",
               record_hash="h", observation=dict(close=7600.0), relevance=[],
               forecast=dict(sd_logret=0.006, downside_q05_pts=-70.0), decision=dict(direction=direction),
               policy=cycle.POLICY)
    ev = dict(scores=dict(inside_90=inside, z=3.0 if not inside else 0.2),
              pnl=dict(gross_pts=gross, net_pts_base=net, counterfactual_long_net_pts=net,
                       counterfactual_short_net_pts=-net))
    return dec, ev


def test_investigator_categories_and_unaccepted_proposal(store):
    v = store.view(et("2019-08-13 09:31:01"))
    dec, ev = _dec_ev(False, -120.0, -121.0)
    attr = INV.attribute(v, dec, ev)
    assert "FORECAST_ERROR" in attr["categories"] and "UNAVAILABLE_AT_DECISION" in attr["categories"]
    assert "RISK" in attr["categories"]                     # loss beyond the modelled 5% downside
    prop = INV.propose(dec, ev, attr)
    assert prop["status"] == "PROPOSED_UNVALIDATED" and prop["auto_accept"] is False
    assert prop["quarantine_sessions"] == ["2019-08-12"]
    dec2, ev2 = _dec_ev(True, 0.5, -0.4)
    attr2 = INV.attribute(store.view(et("2019-07-24 09:31:01")), dict(dec2, t=et("2019-07-23 16:00:02"),
                                                                     exit_available_at=et("2019-07-24 09:31:01")), ev2)
    assert set(attr2["categories"]) >= {"UNAVOIDABLE_UNCERTAINTY", "EXECUTION"}


def test_investigator_cannot_see_beyond_clock(store):
    dec, ev = _dec_ev(False, -120.0, -121.0)
    v_early = store.view(et("2019-08-13 08:30:00"))           # before the CPI release
    attr = INV.attribute(v_early, dec, ev)
    assert "UNAVAILABLE_AT_DECISION" not in attr["categories"]


# ------------------------------------------------------------------ v0.2 additions
def test_horizon_length_block_on_weekend(store):
    T = decision_time(store, "2019-08-02")                    # Friday close -> Monday open
    obs = cycle.observe(store.view(T), "2019-08-02")
    assert obs.data["horizon_hours"] > 60
    rel = {r["block"]: r for r in cycle.relevance(store.view(T), obs)}
    assert rel["B_horizon_length"]["status"] == "APPLICABLE"


def test_investigator_flags_applicable_unused_blocks(store):
    dec, ev = _dec_ev(False, -120.0, -121.0)
    dec["relevance"] = [dict(block="B_macro_recent", status="APPLICABLE", releases=["CPIAUCSL"])]
    dec["forecast"]["sigma_scale"] = 1.0
    attr = INV.attribute(store.view(et("2019-08-13 09:31:01")), dec, ev)
    assert "MISSING_BUT_AVAILABLE" in attr["categories"]
    prop = INV.propose(dec, ev, dict(attr, categories=[c for c in attr["categories"] if c != "UNAVAILABLE_AT_DECISION"]))
    assert prop["id"] == "MR1-P5" and prop["auto_accept"] is False and "hindsight_note" in prop


def test_mechanics_probe_trades_and_is_labelled(store, tmp_path):
    summ = replay.run(store, ["2019-07-30", "2019-07-31"], tmp_path / "p", policy=cycle.PROBE_POLICY)
    recs = [json.loads(l) for l in open(tmp_path / "p" / "decisions.jsonl")]
    assert all(r["decision"]["action"] in ("BUY", "SELL") for r in recs)
    assert all(r["policy"]["mode"] == "mechanics_probe" and "NOT a strategy" in r["policy"]["note"] for r in recs)
