"""Generator shape / determinism and engine integration on a SMOKE seed (scenario index 99; never a gate seed).
No gate statistic is computed here (A3 §5)."""
import json

import numpy as np

from sui1 import engine as EN
from sui1 import synth as SY
from sui1.availability import RecordStore


def test_generator_determinism_and_grid():
    a = SY.minutes(SY.rng_for(99, 2), np.ones((3, 13)), np.zeros((3, 13)))
    b = SY.minutes(SY.rng_for(99, 2), np.ones((3, 13)), np.zeros((3, 13)))
    for k in "ohlc":
        assert np.array_equal(a[k], b[k])
        assert np.allclose(np.round(a[k] / 0.25) * 0.25, a[k])
    flat_o, flat_c = a["o"].reshape(-1), a["c"].reshape(-1)
    assert np.array_equal(flat_o[1:], flat_c[:-1])                  # continuous across minutes and sessions
    assert (a["h"] >= np.maximum(a["o"], a["c"])).all() and (a["l"] <= np.minimum(a["o"], a["c"])).all()


def test_engine_deterministic_schema_and_times():
    sess = SY.scenario(SY.rng_for(99, 3), np.ones((2, 13)))
    r1, r2 = EN.run(sess), EN.run(sess)
    assert json.dumps(r1) == json.dumps(r2)
    st = [r for r in r1 if r["kind"] == "STATE"]
    assert len(st) == 27 * 13
    assert all(r["available_time"] == r["event_time"] for r in r1)
    assert all("NO_BASELINE" in r["quality_flags"] for r in st[: 20 * 13])
    assert all(r["liquidity"] == "unavailable" for r in st)
    h1 = RecordStore("x").extend(r1).seal().content_hash()
    assert h1 == RecordStore("y").extend(r2).seal().content_hash()


def test_post_hoc_exclusion_affects_only_later_sessions():
    sess = SY.scenario(SY.rng_for(99, 4), np.ones((3, 13)))
    base = EN.run(sess)
    mod = [dict(s) for s in sess]
    mod[25] = dict(mod[25], n_bars=379)                            # the same data, later declared excluded
    out = EN.run(mod)
    lab25, lab26 = str(sess[25]["date"].date()), str(sess[26]["date"].date())
    own = lambda rs, lab: [json.dumps(r) for r in rs if r.get("session") == lab]  # noqa: E731
    assert own(base, lab25) == own(out, lab25)                     # its own records are unchanged
    s26 = [r for r in out if r["kind"] == "STATE" and r["session"] == lab26]
    assert s26[0]["chain_id"] == 1 and s26[0]["chain_pos"] == 0    # the next session starts a new chain


def test_truncation_smoke():
    sess = SY.scenario(SY.rng_for(99, 5), np.ones((1, 13)))
    full = EN.run(sess)
    tr = EN.run(sess, upto=(25, 4))
    lab = str(sess[25]["date"].date())
    assert tr == [r for r in full if (r["session"], r["b"]) <= (lab, 4)]
