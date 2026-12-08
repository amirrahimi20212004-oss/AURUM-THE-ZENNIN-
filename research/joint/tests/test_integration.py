"""End-to-end synthetic integration of BOTH studies on synthetic NQ.FUT-like minute bars (no real data).

The synthetic market has every quarterly outright, CME session hours, a 16:15-16:30 halt, volume migrating to the
next contract eight days before expiry, the expiring contract stopping at 09:30 on its expiry Friday, and no edge.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

R = Path(__file__).resolve().parents[3]
for p in ("research/joint", "research/forecasting", "research/market_intelligence/mr2", "research/two_model/src",
          "research/two_model/regime", "research/market_intelligence/mr1"):
    sys.path.insert(0, str(R / p))
import jdata as J  # noqa: E402
import ledger_joint as LJ  # noqa: E402
import windows as W  # noqa: E402

ET = "America/New_York"


def contracts_between(a, b):
    out = []
    for y in range(0, 8):
        for c in "HMUZ":
            s = f"NQ{c}{y}"
            e = J.contract_expiry(s)
            if a - pd.Timedelta(days=10) <= e <= b + pd.Timedelta(days=120):
                out.append((s, e))
    return out


def synth_minutes(start="2010-06-07", end="2013-06-28", seed=11):
    rng = np.random.default_rng(seed)
    days = W.sessions()
    days = days[(days >= start) & (days <= end)]
    cons = contracts_between(pd.Timestamp(start), pd.Timestamp(end))
    frames, logp = [], np.log(1900.0)
    for d in days:
        prev_cal = d - pd.Timedelta(days=3 if d.weekday() == 0 else 1)
        t0 = pd.Timestamp(f"{prev_cal.date()} 18:00").tz_localize(ET)
        mins = pd.date_range(t0, pd.Timestamp(f"{d.date()} 17:00").tz_localize(ET), freq="1min", inclusive="left")
        if d.weekday() == 0:
            mins = mins[mins >= pd.Timestamp(f"{(d - pd.Timedelta(days=1)).date()} 18:00").tz_localize(ET)]
        mins = mins[~((mins.hour == 16) & (mins.minute >= 15) & (mins.minute < 30))]
        n = len(mins)
        dv = 0.012 * np.exp(rng.normal(0, 0.3))
        path = logp + np.cumsum(rng.normal(0, dv / np.sqrt(n), n))
        logp = path[-1]
        live = [(s, e) for s, e in cons if e >= d][:2]
        for j, (s, e) in enumerate(live):
            share = (0.97 if (e - d).days > 8 else 0.08) if j == 0 else (0.03 if (e - d).days > 8 else 0.92)
            if j == 1 and live[0][1] < d:
                share = 0.97
            m = np.ones(n, bool)
            if (e - d).days == 0:
                m &= (mins < pd.Timestamp(f"{d.date()} 09:30").tz_localize(ET)) | (mins.date != d.date())
            vol = rng.poisson(40 * share, n)
            m &= vol > 0
            px = np.exp(path + 0.0005 * j)
            c = np.round(px * 4) / 4
            o = np.r_[c[0], c[:-1]]
            hi = np.maximum(o, c) + 0.25 * rng.integers(0, 2, n)
            lo = np.minimum(o, c) - 0.25 * rng.integers(0, 2, n)
            frames.append(pd.DataFrame(dict(ts=mins[m].tz_convert("UTC"), symbol=s, open=o[m], high=hi[m], low=lo[m],
                                            close=c[m], volume=vol[m])))
    return pd.concat(frames, ignore_index=True).sort_values(["ts", "symbol"]).reset_index(drop=True)


@pytest.fixture(scope="module")
def minutes():
    return synth_minutes()


def test_mr2_adapter_end_to_end(minutes, tmp_path, monkeypatch):
    import run_mr2_2010_2016 as A
    import run_mr2 as RR
    fake = tmp_path / "m1.dbn.zst"
    fake.write_bytes(b"x")
    monkeypatch.setattr(A, "DATA_1M", fake)
    monkeypatch.setattr(A, "minutes_from_dbn", lambda path=None: minutes)
    monkeypatch.setattr(A, "OUT", tmp_path / "mr2_out")
    A.main()
    res = json.load(open(tmp_path / "mr2_out/mr2_results.json"))
    assert res["classification"]["verdict"] in ("STOP", "INCONCLUSIVE_NO_CONFIRMATION_SPEND", "GO_TO_CONFIRMATION")
    assert set(res["primary"]) == {"H1_M1_vs_M0", "H2_M2_vs_M1", "H3_M3_vs_M2"}
    D = RR.M.daily_table(RR.M.prepare_bars(J.aggregate_hourly(minutes)))
    assert D.R.notna().mean() > 0.97                                    # same-contract returns across every roll
    exp_left = (D.front.map(J.contract_expiry) - D.index).dt.days
    assert (exp_left > 10).all()                                        # 10-day buffer respected
    with pytest.raises(SystemExit):
        A.main()                                                         # write-once


def test_mmf_end_to_end(minutes):
    import mmf_data as MD
    import mmf_eval as EV
    import mmf_models as MM
    P = MD.panel(minutes)
    assert P.eligible.sum() > 550 and not P.loc[P.roll_window, "eligible"].any()
    fc = MM.run(P)
    res = EV.evaluate(fc)
    assert set(res["primary"]) == set(LJ.families()["MMF-primary"])
    assert set(res["secondary"]) == set(LJ.families()["MMF-secondary-H23-replication"])
    assert res["decision"]["verdict"] in ("STOP", "GO_TO_UTILITY_EXPERIMENT")
    assert all(v["n"] > 100 for v in res["primary"].values())
