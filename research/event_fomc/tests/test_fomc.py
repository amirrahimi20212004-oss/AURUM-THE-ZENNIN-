"""Synthetic tests for H-FOMC-IND (no market data)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import fomc_events as FE  # noqa: E402
import fomc_test as T  # noqa: E402

YEARS = np.repeat([2010, 2011, 2012, 2013, 2014, 2015, 2016], [5, 8, 8, 8, 8, 8, 8])


def test_schedule_parse_and_release_policy():
    ms = [m for y in range(2010, 2017) for m in FE.meetings(y)]
    assert len(ms) == 56 and sum(m["statement_date"] >= FE.START for m in ms) == 53
    pc = {str(m["statement_date"].date()) for m in ms if m["press_conference"] and m["statement_date"].year in (2011, 2012)}
    assert pc == {"2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25", "2012-04-25", "2012-06-20", "2012-09-13", "2012-12-12"}
    assert FE.policy_time(pd.Timestamp("2011-04-27"), True) == "12:30"
    assert FE.policy_time(pd.Timestamp("2010-08-10"), False) == "14:15"
    assert FE.policy_time(pd.Timestamp("2015-09-17"), True) == "14:00"


def test_verdict_branches():
    rng = np.random.default_rng(0)
    big = 60 + rng.normal(0, 20, 53)
    assert T.classify(big, big - 2, YEARS)["verdict"] == "SUPPORTED_INDEPENDENT"
    neg = -5 + rng.normal(0, 20, 53)
    assert T.classify(neg, neg, YEARS)["verdict"] == "NEGATIVE"
    small = 5 + rng.normal(0, 5, 53)                                     # tight around 5 bp: below 15 bp excluded
    assert T.classify(small - small.mean() + 5, small, YEARS)["verdict"] == "NOT_ECONOMIC"
    mid = 10 + rng.normal(0, 80, 53)
    mid = mid - mid.mean() + 10
    assert T.classify(mid, mid, YEARS)["verdict"] == "PUBLISHED_SIZE_EXCLUDED"
    wide = 20 + rng.normal(0, 200, 53)
    wide = wide - wide.mean() + 20
    assert T.classify(wide, wide, YEARS)["verdict"] == "INCONCLUSIVE"
    assert T.classify(big[:40], big[:40], YEARS[:40])["verdict"] == "INVALID"


def test_two_largest_rule_blocks_outlier_driven_support():
    y = np.full(53, -3.0)
    y[[5, 30]] = [900.0, 900.0]                                          # mean ~31 bp, all from two meetings
    v = T.classify(y, y, YEARS)
    assert v["mean_bp"] > 25 and v["leave_two_largest_out_mean"] < 0 and v["verdict"] != "SUPPORTED_INDEPENDENT"


def test_year_rule_blocks_single_year_support():
    y = np.full(53, -1.0)
    y[YEARS == 2011] = 200.0
    assert T.classify(y, y, YEARS)["years_positive"] == 1
    assert T.classify(y, y, YEARS)["verdict"] != "SUPPORTED_INDEPENDENT"


def test_batch_classifier_equals_scalar():
    rng = np.random.default_rng(3)
    Y = rng.normal(20, 100, (3000, 53)) * rng.choice([0.3, 1, 3], (3000, 1))
    c = np.full(53, 2.4)
    vb = T.classify_batch(Y, Y - 2, YEARS, c)
    vs = np.array([T.classify(Y[i], Y[i] - 2, YEARS, c)["verdict"] for i in range(len(Y))])
    assert (vb == vs).all()


def test_size_under_null_and_hac():
    rng = np.random.default_rng(4)
    Y = rng.standard_t(4, (20000, 53)) / math.sqrt(2) * 100
    v = T.classify_batch(Y, Y, YEARS)
    assert np.mean(v == "SUPPORTED_INDEPENDENT") < 0.05
    y = rng.normal(0, 1, 200)
    assert abs(T.nw_se(y, 0) - y.std(ddof=0) / math.sqrt(200)) < 1e-12


def test_event_returns_on_synthetic_minutes():
    idx = pd.date_range("2014-06-17 13:00", "2014-06-18 14:30", freq="1min", tz=FE.ET)
    px = pd.Series(4000 + np.arange(len(idx)) * 0.25, index=idx)
    closes = pd.concat({"NQU4": px})
    ev = pd.DataFrame([dict(statement_date="2014-06-18", contract="NQU4", entry_ts="2014-06-17 13:45:00-04:00",
                            exit_ts="2014-06-18 13:45:00-04:00", intraday_open_ts="2014-06-18 09:31:00-04:00")])
    R = T.event_returns(closes, ev)
    pe, px_ = 4000 + 44 * 0.25, 4000 + (44 + 1440) * 0.25                # closes of the 13:44 bars
    assert R.usable.iloc[0] and abs(R.p_entry.iloc[0] - pe) < 1e-9 and abs(R.p_exit.iloc[0] - px_) < 1e-9
    assert abs(R.gross_bp.iloc[0] - 1e4 * math.log(px_ / pe)) < 1e-9
    assert R.net_stress_bp.iloc[0] < R.net_base_bp.iloc[0] < R.gross_bp.iloc[0]


def test_stale_and_missing_price_rules():
    idx = pd.date_range("2014-06-18 13:00", "2014-06-18 13:35", freq="1min", tz=FE.ET)
    s = pd.Series(1.0, index=idx)
    assert T.price_at(s, pd.Timestamp("2014-06-18 13:40", tz=FE.ET)) == 1.0         # 13:35 bar within 5 min
    assert T.price_at(s, pd.Timestamp("2014-06-18 13:45", tz=FE.ET)) is None        # older than 5 min


def test_run_refuses_without_approval(tmp_path, monkeypatch):
    import run_fomc as RF
    monkeypatch.setattr(RF, "HERE", tmp_path)
    with pytest.raises(SystemExit):
        RF.gates()


def test_event_file_accounts_for_every_meeting():
    E = pd.DataFrame(json.loads((HERE / "fomc_events.json").read_text()))
    assert len(E) == 56 and (E.status == "INCLUDED").sum() == 53
    assert set(E.status) <= {"INCLUDED", "OUT_OF_DATA_WINDOW", "EXCLUDED"}
    I = E[E.status == "INCLUDED"]
    rel = pd.to_datetime(I.statement_date + " " + I.time_used).dt.tz_localize(FE.ET)
    assert (pd.to_datetime(I.exit_ts, utc=True) < rel.dt.tz_convert("UTC")).all()
    assert (pd.to_datetime(I.contract_expiry) > pd.to_datetime(I.statement_date)).all()


def test_runner_integrity_handles_mixed_offsets():
    import run_fomc as RF
    E = pd.DataFrame(json.loads((HERE / "fomc_events.json").read_text()))
    E = E[E.status == "INCLUDED"].reset_index(drop=True)
    df = pd.DataFrame(dict(close=[4000.0, 4000.25]))
    R = pd.DataFrame(dict(usable=[True] * len(E)))
    chk = RF.integrity(df, E, R)
    assert chk["no_window_overlap"] and chk["exit_before_release"] and chk["contract_expires_after_statement"] and chk["ok"]


def test_published_size_excluded_is_calibrated_on_gross():
    rng = np.random.default_rng(8)
    c = np.full(53, 2.4)
    G = 49 + rng.normal(0, 106, (100000, 53))                           # true GROSS mean = published 49 bp, iid normal
    v = T.classify_batch(G - c, G - 2 * c, YEARS, c)
    rej = np.mean(np.isin(v, ["PUBLISHED_SIZE_EXCLUDED", "NEGATIVE", "NOT_ECONOMIC"]))
    assert 0.035 < rej < 0.055                                            # <= nominal 5% (max(iid, HAC) SE is conservative)


def test_v11_windows_official_uniform_and_24h():
    E = pd.DataFrame(json.loads((HERE / "fomc_events.json").read_text()))
    I = E[E.status == "INCLUDED"]
    assert set(I.time_evidence) <= {"OFFICIAL_PAGE", "OFFICIAL_RULE_2011", "OFFICIAL_SCHEDULE_PRE_2013_CHANGE", "OFFICIAL_RULE_2013"}
    rel = pd.to_datetime(I.statement_date + " " + I.time_used).dt.tz_localize(FE.ET).dt.tz_convert("UTC")
    ex, en = pd.to_datetime(I.exit_ts, utc=True), pd.to_datetime(I.entry_ts, utc=True)
    assert ((rel - ex) == pd.Timedelta(minutes=15)).all()                 # uniform 15-min pre-release gap
    assert ((ex - en) == pd.Timedelta(hours=24)).all()                    # no mixed holding durations
    pc = json.loads((HERE / "official_pc_times.json").read_text())
    for d, v in pc.items():
        if d in set(I.statement_date):
            assert I.set_index("statement_date").loc[d, "time_used"] == v["time"]


def test_describe_and_sensitivity_subset():
    y = np.r_[np.full(44, 10.0), np.full(9, -50.0)] + np.random.default_rng(1).normal(0, 1, 53)
    d = T.describe(y[:44])
    assert d["n"] == 44 and abs(d["mean_bp"] - 10) < 1
