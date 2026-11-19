"""Guard, isolation, allow-list, frozen-parity and availability tests. Synthetic / fixture inputs only."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sui1 import guards as G
from sui1 import sessions as SS
from sui1 import synth as SY
from sui1.availability import RecordStore, SideStore

HERE = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- guard
@pytest.mark.parametrize("name", sorted(G.BC.PROTECTED) + ["market.pkl", "bias.npy", "NQ_1m_2022_2026.parquet.json",
                                                           "x_2024-01-02.parquet", "NQ_mbp-1_1302_20220728T1330_T.parquet"])
def test_refuses_protected(name):
    with pytest.raises(G.ProtectedDataError):
        G.refuse(Path("/home/user/aurum_data/whatever") / name)


def test_allows_pinned_names_without_opening():
    for p in ("databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst",
              "databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst"):
        assert G.refuse(Path(G.DATA_ROOT) / p).name.endswith(".dbn.zst")


def test_timestamp_guard():
    G.assert_before_2022([G.END_NS - 1])
    with pytest.raises(G.ProtectedDataError):
        G.assert_before_2022([G.END_NS])


def test_frozen_hashes_match():
    out = G.frozen_hash_check()
    assert "research/tpi/framework/build_catalogue.py" in out


def test_isolation_hook_blocks_probe(tmp_path):
    G.start_isolation()
    try:
        with pytest.raises(G.ProtectedDataError):
            open("/home/user/aurum_data/__isolation_probe_does_not_exist__")
        (tmp_path / "ok.txt").write_text("fine")           # elsewhere is allowed
    finally:
        v = G.stop_isolation()
    assert v == ["/home/user/aurum_data/__isolation_probe_does_not_exist__"]


def test_allowlist_clean_and_detects(tmp_path):
    for m in ("state", "transitions", "engine", "bars30"):
        assert G.allowlist_violations(HERE / f"{m}.py") == [], m
    bad = tmp_path / "bad.py"
    bad.write_text("from . import retro\nimport pandas\nfrom .gates import x\n")
    assert len(G.allowlist_violations(bad)) == 3


# ---------------------------------------------------------------- sessions (frozen rules, synthetic inputs)
def test_trading_day_rule_dst():
    ts = pd.Series(pd.to_datetime(["2013-03-08 22:59", "2013-03-08 23:00", "2013-07-08 21:59", "2013-07-08 22:00"], utc=True))
    td = SS.trading_day(ts).dt.strftime("%Y-%m-%d").tolist()
    assert td == ["2013-03-08", "2013-03-09", "2013-07-08", "2013-07-09"]      # 18:00 ET belongs to the next day


def test_contract_expiry_third_friday():
    assert SS.contract_expiry("NQH3") == pd.Timestamp("2013-03-15")
    assert SS.contract_expiry("NQZ6") == pd.Timestamp("2016-12-16")


def test_eval_times_dst():
    w = SS.eval_times_ns("2001-01-02")
    s = SS.eval_times_ns("2001-07-02")
    assert pd.Timestamp(int(w[0]), tz="UTC").hour == 15 and pd.Timestamp(int(s[0]), tz="UTC").hour == 14
    assert pd.Timestamp(int(w[-1]), tz="UTC").hour == 21 and len(w) == 13


def _sess(n_bars=390, contract="SYN", multi=False):
    return dict(n_bars=n_bars, contract=contract, multi_contract=multi)


def test_chain_rule():
    # excluded (379 bars) breaks the NEXT session's chain; a contract change breaks; a multi-contract session is
    # excluded post hoc, so it breaks the chain of the session after it
    ss = [_sess(), _sess(379), _sess(), _sess(), _sess(contract="X"), _sess(contract="X", multi=True), _sess(contract="X")]
    assert SS.chain_ids(ss) == [0, 0, 1, 1, 2, 2, 3]


def test_build_sessions_parity_with_array_path():
    rng = SY.rng_for(99, 0)                                     # smoke seed (not a gate seed)
    sess = SY.scenario(rng, np.ones(13))[-1]
    df = SY.minute_frame(sess, set())
    df["tday"] = df.ts.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    (_, b), = SS.build_sessions(df).items()
    for k in ("o", "h", "l", "c", "v"):
        assert np.array_equal(b[k], sess[k]), k
    assert b["n_bars"] == 390 and not b["imp"].any() and not b["multi_contract"]


def test_build_sessions_gap_semantics():
    rng = SY.rng_for(99, 1)
    sess = SY.scenario(rng, np.ones(13))[-1]
    df = SY.minute_frame(sess, {0, 1, 2, 125, 126, 127, 128, 129, 130})
    df["tday"] = df.ts.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    (_, b), = SS.build_sessions(df).items()
    assert b["n_bars"] == 381 and np.isnan(b["c"][:3]).all() and b["imp"][125:131].all() and b["imp"].sum() == 6


# ---------------------------------------------------------------- availability
def _rec(t, kind="STATE", **kw):
    return dict(kind=kind, event_time=t, available_time=t, **kw)


def test_available_before_event_refused():
    with pytest.raises(ValueError):
        RecordStore("x").add(dict(kind="STATE", event_time=10, available_time=9))


def test_recorded_time_not_hashed_and_rejected_in_payload():
    a = RecordStore("a").extend([_rec(1_000_000_000_000_000_000, i=1)]).seal().content_hash()
    b = RecordStore("a").extend([_rec(1_000_000_000_000_000_000, i=1)]).seal().content_hash()
    assert a == b
    with pytest.raises(ValueError):
        RecordStore("a").add(dict(_rec(1), recorded_time=5))


def test_as_of_versions():
    t1, t2 = 978_447_600_000_000_000, 978_449_400_000_000_000
    st = RecordStore("v").extend([_rec(t1, kind="TRANSITION", status="CANDIDATE", cid="c"),
                                  _rec(t2, kind="TRANSITION", status="CONFIRMED", cid="c")]).seal()
    assert [r["status"] for r in st.as_of(t1 + 1)] == ["CANDIDATE"]
    assert [r["status"] for r in st.as_of(t2)] == ["CANDIDATE", "CONFIRMED"]


def test_protected_period_refused():
    with pytest.raises(PermissionError):
        RecordStore("p").add(_rec(G.END_NS))


def test_side_store_invisible_before_computation():
    s = SideStore("retro")
    s.add(dict(kind="RETRO_T0"))
    assert s.as_of(978_447_600_000_000_000) == [] and len(s.as_of(4_000_000_000_000_000_000)) == 1
