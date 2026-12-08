"""Preflight tests for the joint MMF + M-R2 validation (synthetic data only; no market data is read).

Synthetic market: two NQ outrights around the March 2013 roll (NQH3 expires 2013-03-15; NQM3), DST start 2013-03-10,
CME schedule (18:00 -> 17:00 ET, halt 16:15-16:30), trades simulated tick by tick; minute bars and a reference hourly
series are both built from the same trades, so the aggregation check is not circular.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

R = Path(__file__).resolve().parents[3]
for p in ("research/joint", "research/forecasting", "research/market_intelligence/mr2", "research/two_model/src",
          "research/two_model/regime"):
    sys.path.insert(0, str(R / p))
import jdata as J  # noqa: E402
import isolation as ISO  # noqa: E402
import ledger_joint as LJ  # noqa: E402
import mmf_spec as MS  # noqa: E402
import mr2  # noqa: E402

ET = "America/New_York"


def synth_trades(seed=0, start="2013-01-02", end="2013-04-05"):
    rng = np.random.default_rng(seed)
    hol = set(mr2.us_market_holidays(2013))
    days = [d for d in pd.bdate_range(start, end) if d not in hol]
    rows, p = [], 2700.0
    for d in days:
        t0 = pd.Timestamp(f"{(d - pd.Timedelta(days=1)).date()} 18:00").tz_localize(ET)
        if d.weekday() == 0:                                       # Monday session opens Sunday 18:00
            t0 = pd.Timestamp(f"{(d - pd.Timedelta(days=1)).date()} 18:00").tz_localize(ET)
        mins = pd.date_range(t0, t0 + pd.Timedelta(hours=23), freq="1min", inclusive="left")
        et = mins.tz_convert(ET)
        live = ~((et.hour == 16) & (et.minute >= 15) & (et.minute < 30))
        for m, ok in zip(mins, live):
            if not ok:
                continue
            p *= np.exp(rng.normal(0, 0.0004))
            for sym, exp in (("NQH3", pd.Timestamp("2013-03-15")), ("NQM3", pd.Timestamp("2013-06-21"))):
                if sym == "NQH3" and (d > exp or (d == exp and m.tz_convert(ET).hour >= 9 and m.tz_convert(ET).minute >= 30)):
                    continue
                share = 0.97 if d < pd.Timestamp("2013-03-14") else 0.05
                share = share if sym == "NQH3" else 1 - share
                n = rng.poisson(6 * share)
                for k in range(n):
                    px = round((p + (2.0 if sym == "NQM3" else 0.0) + rng.normal(0, 0.5)) * 4) / 4
                    rows.append((m + pd.Timedelta(seconds=float(rng.uniform(0, 59.9))), sym, px, int(rng.integers(1, 5))))
    T = pd.DataFrame(rows, columns=["t", "symbol", "price", "size"]).sort_values(["t", "symbol"]).reset_index(drop=True)
    T["t"] = T.t.dt.tz_convert("UTC")
    return T


def bars(T, freq):
    T = T.copy()
    T["ts"] = T.t.dt.floor(freq)
    g = T.groupby(["symbol", "ts"], sort=True)
    b = pd.DataFrame(dict(open=g.price.first(), high=g.price.max(), low=g.price.min(), close=g.price.last(),
                          volume=g["size"].sum())).reset_index()
    return b[["ts", "symbol", "open", "high", "low", "close", "volume"]].sort_values(["ts", "symbol"]).reset_index(drop=True)


@pytest.fixture(scope="module")
def data():
    T = synth_trades()
    return T, bars(T, "1min"), bars(T, "1h")


# ---------------------------------------------------------------- reproducible hourly aggregation
def test_hourly_aggregation_equals_trade_built_hourly(data):
    _, m1, h_ref = data
    h = J.aggregate_hourly(m1)
    pd.testing.assert_frame_equal(h, h_ref, check_dtype=False)


def test_hourly_aggregation_is_deterministic(data):
    _, m1, _ = data
    hsh = lambda df: hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()
    assert hsh(J.aggregate_hourly(m1)) == hsh(J.aggregate_hourly(m1.sample(frac=1, random_state=3)))


def test_mr2_pipeline_identical_on_aggregated_and_reference_hourly(data):
    _, m1, h_ref = data
    a = mr2.daily_table(mr2.prepare_bars(J.aggregate_hourly(m1)))
    b = mr2.daily_table(mr2.prepare_bars(h_ref))
    pd.testing.assert_frame_equal(a, b)
    assert len(a) > 40 and a.R.notna().sum() > 35


# ---------------------------------------------------------------- roll / session alignment
def test_contract_expiry_identical_to_mr2():
    for y in range(8):
        for c in "HMUZ":
            assert J.contract_expiry(f"NQ{c}{y}") == mr2.contract_expiry(f"NQ{c}{y}")


def test_trading_day_rule_matches_engine_and_mr2():
    import data as ENG                                                  # research/two_model/src/data.py
    ts = pd.Series(pd.date_range("2013-03-08 20:00", "2013-03-12 02:00", freq="7min", tz="UTC"))
    a = J.trading_day(ts)
    d = pd.DataFrame(dict(time_et=ts.dt.tz_convert(ET)))
    b = ENG.add_sessions(d).gday
    assert (a.values == b.values).all()
    c = mr2.prepare_bars(pd.DataFrame(dict(ts=ts, symbol="NQH3", open=1.0, high=1.0, low=1.0, close=1.0, volume=1)))
    assert (c.day.values == a.values).all()


def test_et_hour_boundaries_survive_dst(data):
    _, m1, _ = data
    h = mr2.prepare_bars(J.aggregate_hourly(m1))
    win = h[(h.day == pd.Timestamp("2013-03-08")) & (h.hour_et == 14)].ts.iloc[0]
    summ = h[(h.day == pd.Timestamp("2013-03-11")) & (h.hour_et == 14)].ts.iloc[0]
    assert win.hour == 19 and summ.hour == 18                            # 14:00 EST = 19 UTC, 14:00 EDT = 18 UTC


def test_calendar_front_rolls_after_expiry_and_flags_change(data):
    _, m1, _ = data
    f = J.calendar_front(m1).set_index("day")
    assert f.loc["2013-03-15", "front"] == "NQH3" and f.loc["2013-03-18", "front"] == "NQM3"
    assert f.contract_change.sum() == 1 and f.contract_change.loc["2013-03-18"]
    fm = J.front_minutes(m1, f.reset_index())
    day = J.trading_day(fm.time)
    assert set(fm.symbol if "symbol" in fm else []) <= set()            # layout: no symbol column for engine.Market
    assert (fm.time.diff().dropna() > pd.Timedelta(0)).all() and len(fm) == len(day)


def test_mr2_volume_front_switches_before_expiry_buffer(data):
    _, m1, _ = data
    D = mr2.daily_table(mr2.prepare_bars(J.aggregate_hourly(m1)))
    assert (D.loc[:"2013-03-04", "front"] == "NQH3").all()
    assert (D.loc["2013-03-06":, "front"] == "NQM3").all()               # 10-day buffer forces the switch by 03-06
    assert D.R.notna().all() or D.R.isna().sum() <= 1                    # every return is within one contract


# ---------------------------------------------------------------- point-in-time availability
def test_mmf_every_feature_known_before_its_origin():
    days = pd.bdate_range("2010-06-08", "2016-12-30")
    for d, prev in zip(days[1:], days[:-1]):
        for t, feats in MS.MODEL_FEATURES.items():
            o = MS.origin_time(t, d, prev)
            a, _ = MS.interval(t, d, prev)
            assert o <= a, (t, d)
            for f in feats:
                assert MS.feature_time(f, d, prev) <= o, (t, f, d)


def test_mr2_features_unchanged_by_bars_after_decision(data):
    _, m1, _ = data
    base = mr2.features(mr2.daily_table(mr2.prepare_bars(J.aggregate_hourly(m1))))
    k = pd.Timestamp("2013-02-20")
    p = m1.copy()
    et = p.ts.dt.tz_convert(ET)
    # trading day k runs 18:00 ET on k-1 -> 17:00 ET on k; "after the decision" = ET 15:00-18:00 on k, plus later days
    late = (J.trading_day(p.ts) > k) | ((J.trading_day(p.ts) == k) & (et.dt.hour >= 15) & (et.dt.hour < 18))
    p.loc[late, ["open", "high", "low", "close"]] *= 1.02
    pert = mr2.features(mr2.daily_table(mr2.prepare_bars(J.aggregate_hourly(p))))
    pd.testing.assert_frame_equal(base.loc[:k], pert.loc[:k])


def test_ex1_opening_features_unchanged_by_bars_after_1000(data):
    import engine as EN
    import features as FT
    T, m1, _ = data
    def build(min_df):
        f = J.calendar_front(min_df)
        d = J.front_minutes(min_df, f)
        d["time_et"] = d.time.dt.tz_convert(ET)
        import data as ENG
        mk = EN.Market(ENG.add_sessions(d))
        return FT.compute(mk)[0], mk
    f0, mk = build(m1)
    k = pd.Timestamp("2013-02-26")
    p = m1.copy()
    et = p.ts.dt.tz_convert(ET)
    td = J.trading_day(p.ts)
    late = (td > k) | ((td == k) & (et.dt.hour >= 10) & (et.dt.hour < 18))      # 10:00 onward on session k
    p.loc[late, ["open", "high", "low", "close"]] *= 1.03
    f1, _ = build(p)
    s = list(mk.days).index(k)
    cols = ["rv20", "vol_exp", "gap", "on_range", "or_width", "or_drive", "relvol30", "eff30"]
    pd.testing.assert_frame_equal(f0.iloc[: s + 1][cols], f1.iloc[: s + 1][cols])


# ---------------------------------------------------------------- non-overlapping targets and walk-forward
def test_mmf_targets_never_overlap_and_refits_never_see_them():
    days = pd.bdate_range("2012-01-03", "2016-12-30")
    for t in MS.TARGETS:
        iv = [MS.interval(t, d, p) for d, p in zip(days[1:], days[:-1])]
        for (a1, b1), (a2, b2) in zip(iv[:-1], iv[1:]):
            assert b1 <= a2, (t, a1, a2)                                 # half-open, adjacent at most
        ends = pd.Series([b for _, b in iv], index=days[1:])
        for i in (300, 700, 1100):
            d, prev = days[1:][i], days[:-1][i]
            mask = MS.training_mask(MS.origin_time(t, d, prev), ends)
            assert not mask.loc[d:].any() and mask.iloc[: i - 1].all()


# ---------------------------------------------------------------- cross-study isolation
def test_studies_do_not_import_or_read_each_other():
    assert ISO.scan("MMF") == [] and ISO.scan("MR2") == []


def test_isolation_scan_detects_violations(tmp_path):
    f = tmp_path / "bad.py"
    f.write_text("import run_mr2\nX = 'research/market_intelligence/mr2/out_2010_2016/x.json'\n")
    assert len(ISO.scan("MMF", [f])) == 2


def test_outputs_are_write_once_and_namespaced(tmp_path, monkeypatch):
    monkeypatch.setitem(ISO.STUDIES["MMF"], "out", tmp_path / "mmf_out")
    ISO.write_once("MMF", tmp_path / "mmf_out/a.json", b"{}")
    with pytest.raises(ISO.IsolationError):
        ISO.write_once("MMF", tmp_path / "mmf_out/a.json", b"{}")
    with pytest.raises(ISO.IsolationError):
        ISO.write_once("MMF", tmp_path / "elsewhere.json", b"{}")


# ---------------------------------------------------------------- multiple-testing controls
def test_ledger_families_and_adjustment_rules():
    fam = LJ.families()
    assert {k: len(v) for k, v in fam.items()} == {"MMF-primary": 8, "MMF-secondary-H23-replication": 6, "MR2-primary": 3}
    ids = [t["test_id"] for t in LJ.TESTS]
    assert len(ids) == len(set(ids))
    with pytest.raises(ValueError):
        LJ.adjust({"MMF-P-T1-M4vsM3": 0.01})                              # incomplete family
    with pytest.raises(ValueError):
        LJ.adjust({"NEW-TEST": 0.01})                                     # unregistered test


def test_familywise_error_controlled_under_correlated_nulls():
    rng = np.random.default_rng(5)
    from scipy.stats import norm
    fam = LJ.families()
    hits = {f: 0 for f in fam}
    for _ in range(4000):
        p = {}
        for f, ts in fam.items():
            z = 0.6 * rng.normal() + 0.8 * rng.normal(size=len(ts))      # within-family correlation 0.36
            p.update({t: float(1 - norm.cdf(zz)) for t, zz in zip(ts, z)})
        adj = LJ.adjust(p)
        for f, ts in fam.items():
            hits[f] += min(adj[t] for t in ts) < 0.05
    assert all(h / 4000 <= 0.055 for h in hits.values()), hits


def test_window_audit_reproduces():
    import json
    import windows as W
    W.main()
    w = json.load(open(R / "research/joint/windows.json"))
    assert w["MMF"]["first_oos_session"] == "2012-09-27" and w["MMF"]["oos_sessions"] == 932


def test_volume_roll_continuous_series_breaks_mr2_features(data):
    """Why NQ.v.0 (one contract per day) cannot serve M-R2 v1.1: on the switch day the incoming contract has no prior
    14:00 close in the series, so the same-contract return is undefined and M-R2's rolling features (r5, r20, r252)
    are blanked for the following 5/20/252 days. With every contract (NQ.FUT) the return is defined."""
    _, m1, _ = data
    h = J.aggregate_hourly(m1)
    full = mr2.daily_table(mr2.prepare_bars(h))
    b = mr2.prepare_bars(h)
    vol = b.groupby(["day", "symbol"]).volume.sum().unstack()
    vfront = vol.shift(1).dropna(how="all").idxmax(axis=1)              # previous day's most-traded contract (v.0 rule)
    keep = b.symbol.values == vfront.reindex(b.day).values
    v0 = mr2.daily_table(b[keep].reset_index(drop=True))
    sw = v0.index[v0.front.ne(v0.front.shift()) & v0.front.shift().notna()]
    assert len(sw) >= 1 and v0.loc[sw, "R"].isna().all()                # undefined on the switch day
    assert full.loc[sw, "R"].notna().all()                               # defined with all contracts
    f = mr2.features(v0)
    after = f.loc[sw[0]:].iloc[:20]
    assert after.r20.isna().all()                                        # 20 sessions of blank r20 per roll
