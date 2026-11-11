"""Synthetic tests for the ONZ data layer and engine (no market outcomes). Run: python -m pytest -q test_onz.py"""
import numpy as np

import onz
from onz_data import NB, NS, RTH0, RTH1, assemble

LVL = 100.0
S2 = 2 * NS                       # scripted action lives in the overnight part of session 2, where U == 2.0


def make(G=6, knots=None, spikes=None, excluded=None, iid=None, mirror=False, drop=None):
    """All minutes traded. Flat closes with one +-1 wiggle in every RTH 15-min bar of sessions 0-1 (so U == 2.0 from
    session 2 on). `knots` = [(global minute, price)] linearly interpolated closes; `spikes` = {minute: (high, low)}."""
    N = G * NS
    C = np.full(N, LVL)
    if knots:
        xs, ys = zip(*knots)
        a, b = xs[0], xs[-1]
        C[a:b + 1] = np.interp(np.arange(a, b + 1), xs, ys)
        C[b + 1:] = ys[-1]
    O = np.r_[C[0], C[:-1]]
    H, L = np.maximum(O, C), np.minimum(O, C)
    for g in (0, 1):
        for j in range(RTH0 // 15, RTH1 // 15):
            n = g * NS + j * 15 + 7
            H[n] += 1.0; L[n] -= 1.0
    for n, (hi, lo) in (spikes or {}).items():
        H[n], L[n] = max(H[n], hi), min(L[n], lo)
    if mirror:
        O, H, L, C = 2 * LVL - O, 2 * LVL - L, 2 * LVL - H, 2 * LVL - C
    keep = np.ones(N, bool)
    if drop is not None:
        keep[list(drop)] = False
    n = np.arange(N)[keep]
    days = (np.datetime64("2019-01-07") + np.arange(G)).astype("datetime64[D]")
    return assemble(days, n // NS, n % NS, O[keep], H[keep], L[keep], C[keep],
                    np.zeros(G, int) if iid is None else np.asarray(iid),
                    np.zeros(G, bool) if excluded is None else np.asarray(excluded))


BASE = {S2 + 157: (100.4, 99.6), S2 + 172: (100.4, 99.6), S2 + 187: (100.4, 99.6)}      # three base bars, range 0.8
DISP = [(S2 + 194, 100.0), (S2 + 209, 104.0)]                                              # displacement bar 13: body 4.0 = 2 U
TOUCH = DISP + [(S2 + 300, 104.0), (S2 + 360, 100.2)]                                      # slow return: A at 357
REB = TOUCH + [(S2 + 420, 104.0), (S2 + 480, 104.0), (S2 + 540, 100.6), (S2 + 570, 99.0)]  # B 395, C 535, D1 569
WICK = {S2 + 360: (100.2, 99.0)}                                                           # wick through the far edge at the touch


def seq(knots, spikes=None, **kw):
    g = make(knots=knots, spikes={**BASE, **(spikes or {})}, **kw)
    cx = onz.Ctx(g)
    zs = [(z, e) for z, e in onz.scan(cx) if z.kind == "demand" and abs(z.lo - 99.6) < 1e-9]
    return g, cx, zs[0]


def test_unit_is_causal_and_uses_regular_hours_only():
    rng = np.random.default_rng(0)
    N = 5 * NS
    C = 100 + np.cumsum(rng.normal(0, 0.3, N))
    O = np.r_[C[0], C[:-1]]; H = np.maximum(O, C) + 0.2; L = np.minimum(O, C) - 0.2
    n = np.arange(N)
    days = (np.datetime64("2019-01-07") + np.arange(5)).astype("datetime64[D]")
    mk = lambda H_, L_: assemble(days, n // NS, n % NS, O, H_, L_, C, np.zeros(5, int), np.zeros(5, bool))
    g1 = mk(H, L)
    H2, L2 = H.copy(), L.copy()
    H2[4 * NS:] += 50                                             # change the future (session 4)
    g2 = mk(H2, L2)
    assert np.allclose(g1.U[:4 * NS], g2.U[:4 * NS], equal_nan=True)
    H3 = H.copy()
    H3[3 * NS + 100:3 * NS + 400] += 50                           # huge overnight ranges: not regular hours
    g3 = mk(H3, L)
    assert np.allclose(g1.U, g3.U, equal_nan=True)
    assert np.isnan(g1.U[RTH0 + 19 * 15 + 13]) and np.isfinite(g1.U[RTH0 + 19 * 15 + 14])   # needs 20 completed bars


def test_missing_minutes_are_flat_and_flagged():
    g = make(knots=DISP, spikes=BASE, drop=range(S2 + 400, S2 + 410))
    assert not g.T[S2 + 400:S2 + 410].any() and g.T[S2 + 399] and g.T[S2 + 410]
    assert np.all(g.C[S2 + 400:S2 + 410] == g.C[S2 + 399]) and np.all(g.H[S2 + 400:S2 + 410] == g.C[S2 + 399])
    cx = onz.Ctx(g)
    assert cx.next_real(S2 + 400, len(g.C) - 1) == S2 + 410 and cx.next_real(S2 + 400, S2 + 405) == -1


def test_zone_is_the_complete_base_before_the_displacement():
    g = make(knots=DISP, spikes=BASE)
    assert abs(g.U[S2] - 2.0) < 1e-12
    zs = onz.detect_zones(g)
    assert len(zs) == 1
    z = zs[0]
    assert z.kind == "demand" and (z.lo, z.hi) == (99.6, 100.4) and z.base_n == 8          # greedy: up to N_MAX bars
    assert z.n_create == S2 + 13 * 15 + 14                                                   # usable only after the close
    assert z.seg_end == 6 * NS - 1 and z.n_expire == min(z.n_create + 5 * NS, z.seg_end)    # 6-session fixture: capped
    # a second displacement bar straight after the first has no base (the previous bar is too tall): no new zone
    g2 = make(knots=DISP + [(S2 + 224, 108.0)], spikes=BASE)
    assert [z.n_create for z in onz.detect_zones(g2)] == [S2 + 13 * 15 + 14]
    # a perfectly flat "base" has no height: below W_MIN, no zone
    assert onz.detect_zones(make(knots=DISP)) == []
    # the displacement must close beyond the base
    g3 = make(knots=[(S2 + 194, 100.0), (S2 + 209, 102.2)],
              spikes={S2 + 157: (102.9, 100.0), S2 + 172: (102.9, 100.0)})                   # base hi 102.9 >= close
    assert onz.detect_zones(g3) == []


def test_zone_never_crosses_a_segment_and_expires_after_five_days():
    g = make(G=9, knots=DISP, spikes=BASE, excluded=[0, 0, 0, 0, 1, 0, 0, 0, 0])
    z = onz.detect_zones(g)[0]
    assert z.seg_end == 4 * NS - 1 and z.n_expire == z.seg_end                               # capped by the excluded session
    g = make(G=9, knots=DISP, spikes=BASE)
    z = onz.detect_zones(g)[0]
    assert z.n_expire == z.n_create + 5 * NS < z.seg_end
    g = make(G=9, knots=DISP, spikes=BASE, iid=[0, 0, 0, 1, 1, 1, 1, 1, 1])                 # contract change = new segment
    assert onz.detect_zones(g)[0].seg_end == 3 * NS - 1


def test_sequence_order_wick_tolerance_and_mirror():
    g, cx, (z, ev) = seq(REB, WICK)
    A, B, Cv, D1 = (ev[k] - S2 for k in ("A", "B", "Cv", "D1"))
    assert (A, B, Cv, D1) == (357, 395, 535, 569)                 # the wick at the touch did not invalidate the zone
    assert ev["reb_class"] == "meaningful" and ev["D_1m"] - S2 == 559 and ev["D_5m"] - S2 == 559 and ev["D_wick"] - S2 == 564
    assert abs(ev["reb_max_u"] - (104 - 100.4) / 2) < 1e-9 and ev["reb_high_min"] - S2 == 420 and ev["death"] == ev["D1"]
    gm = make(knots=REB, spikes={**BASE, **WICK}, mirror=True)
    cm = onz.Ctx(gm)
    zm, em = [(a, b) for a, b in onz.scan(cm) if a.kind == "supply"][0]
    assert (zm.lo, zm.hi) == (99.6, 100.4)
    for k in ("A", "B", "Cv", "D_wick", "D_1m", "D_5m", "D1", "F1", "D2", "P3"):
        assert ev[k] == em[k], k
    assert abs(ev["reb_max_u"] - em["reb_max_u"]) < 1e-9


def test_15m_close_before_rebound_invalidates_and_is_an_ordinary_break():
    g, cx, (z, ev) = seq(DISP + [(S2 + 300, 104.0), (S2 + 370, 99.0)])
    assert ev["A"] > 0 and ev["B"] == -1 and ev["reb_class"] == "none" and ev["X"] == ev["death"] and ev["D1"] == -1
    # a bounce of 0.7 U that fails, then the close through: "small"
    g, cx, (z, ev) = seq(DISP + [(S2 + 300, 104.0), (S2 + 360, 100.2), (S2 + 390, 101.8), (S2 + 450, 99.0)])
    assert ev["B"] == -1 and ev["reb_class"] == "small" and ev["X"] > ev["A"]
    # touched, never rebounds 1 U, never closes through: unresolved until expiry
    g, cx, (z, ev) = seq(DISP + [(S2 + 300, 104.0), (S2 + 360, 100.2), (S2 + 390, 101.8)])
    assert ev["reb_class"] == "unresolved" and ev["death"] == z.n_expire


def test_failed_first_break_then_second_break():
    g, cx, (z, ev) = seq(REB + [(S2 + 600, 101.5), (S2 + 660, 98.0)], WICK)
    assert ev["D1"] - S2 == 569 and ev["Rin"] - S2 == 584 and ev["F1"] - S2 == 599 and ev["D2"] - S2 == 644
    assert ev["P3"] == -1                                          # the reclaim came before any retest rejection
    # no reclaim inside one trading day -> no failure, no second break
    g, cx, (z, ev) = seq(REB, WICK)
    assert ev["F1"] == -1 and ev["D2"] == -1 and ev["P3"] == -1    # price never came back to the zone


def test_retest_confirmation():
    g, cx, (z, ev) = seq(REB + [(S2 + 577, 99.9), (S2 + 584, 98.8)], WICK)
    assert ev["D1"] - S2 == 569 and ev["P3"] - S2 == 584 and ev["F1"] == -1


def test_sequence_is_prefix_invariant():
    g, cx, (z, ev) = seq(REB + [(S2 + 600, 101.5), (S2 + 660, 98.0)], WICK)
    keys = ("A", "B", "Cv", "D_wick", "D_1m", "D_5m", "D1", "reb_max_u", "reb_dur", "lh_c", "lh_d", "u", "max_exc_u")
    g2, cx2, (z2, ev2) = seq(REB + [(S2 + 600, 97.0), (S2 + 660, 120.0)], WICK)             # different future after D1
    assert z == z2
    for k in keys:
        assert ev[k] == ev2[k], k
    g3, cx3, (z3, ev3) = seq(TOUCH + [(S2 + 420, 104.0), (S2 + 480, 104.0), (S2 + 534, 101.0), (S2 + 600, 130.0)], WICK)
    for k in ("A", "B", "u"):                                      # different future after the rebound
        assert ev[k] == ev3[k], k


def test_lower_highs_are_counted_only_once_confirmed():
    # rebound high 104 at 420, then 102 -> bounce to 103.2 (lower high) -> down to the zone
    kn = TOUCH + [(S2 + 420, 104.0), (S2 + 450, 102.0), (S2 + 472, 103.2), (S2 + 540, 100.6), (S2 + 570, 99.0)]
    g, cx, (z, ev) = seq(kn, WICK)
    assert ev["lh_c"] == 1 and ev["lh_c_desc"] == 1 and ev["lh_d"] == 1
    v = cx.views[1]
    bar = (S2 + 472) // 15                                         # the swing bar; known when bar + 2 has closed
    conf = (bar + 2) * 15 + 14
    assert onz.lower_highs(v, ev["reb_high_min"], 104.0, conf) == (1, 1)
    assert onz.lower_highs(v, ev["reb_high_min"], 104.0, conf - 1) == (0, 0)


def test_overlapping_zone_is_dropped_while_the_first_is_live():
    # a second base+displacement at the same price while the first zone is still on the chart
    again = {S2 + 667: (100.4, 99.7), S2 + 682: (100.4, 99.7)}
    kn = DISP + [(S2 + 300, 104.0), (S2 + 360, 100.9), (S2 + 420, 100.9), (S2 + 600, 100.0), (S2 + 689, 100.0), (S2 + 704, 104.0)]
    g = make(knots=kn, spikes={**BASE, **again})
    cx = onz.Ctx(g)
    assert len([z for z in onz.detect_zones(g) if z.kind == "demand"]) == 2
    assert len([z for z, _ in onz.scan(cx) if z.kind == "demand"]) == 1


def test_trade_fills():
    g = make(knots=REB + [(S2 + 600, 101.5), (S2 + 660, 98.0)], spikes={**BASE, **WICK}, drop=[S2 + 570, S2 + 571])
    cx = onz.Ctx(g)
    z, ev = [(a, b) for a, b in onz.scan(cx) if a.kind == "demand"][0]
    d1 = ev["D1"]
    assert d1 - S2 == 569
    stop = z.hi + onz.TICK
    t = onz.trade(cx, 1, d1, stop, z.seg_end)
    assert t["n_entry"] == S2 + 572 and abs(t["entry"] - (g.O[S2 + 572] - onz.TICK)) < 1e-12   # next TRADED open, 1 tick worse
    assert t["reason"] == "stop" and abs(t["exit"] - (stop + onz.TICK)) < 1e-12              # the rally back stops it out
    assert abs(t["net_pts"] - (t["entry"] - t["exit"] - onz.COMM)) < 1e-12 and t["net_R"] < 0
    # stop is checked before the target inside one bar; a bar opening beyond the stop fills at its open
    g2 = make(knots=[(S2 + 100, 100.0), (S2 + 101, 100.0), (S2 + 102, 103.0)], spikes={S2 + 101: (101.3, 90.0)})
    c2 = onz.Ctx(g2)
    t = onz.trade(c2, 1, S2 + 99, 101.25, 6 * NS - 1)
    assert t["n_entry"] == S2 + 100 and t["reason"] == "stop" and t["n_exit"] == S2 + 101     # both hit: stop first
    t = onz.trade(c2, 1, S2 + 100, 101.25, 6 * NS - 1)
    assert t["reason"] == "stop" and t["n_exit"] == S2 + 101
    g3 = make(knots=[(S2 + 100, 100.0), (S2 + 101, 100.0), (S2 + 102, 103.0), (S2 + 103, 103.0)], drop=[S2 + 102])
    c3 = onz.Ctx(g3)
    t = onz.trade(c3, 1, S2 + 100, 101.25, 6 * NS - 1)                                        # entry bar 101 opens 100
    assert g3.O[S2 + 103] == 103.0 and not g3.T[S2 + 102]                                     # next traded bar gaps over the stop
    assert t["reason"] == "stop" and t["n_exit"] == S2 + 103 and abs(t["exit"] - (103.0 + onz.TICK)) < 1e-12
    # target needs a trade through it; time exit after MAX_HOLD; nothing crosses the segment end
    g4 = make(knots=[(S2 + 100, 100.0), (S2 + 160, 97.0)])
    c4 = onz.Ctx(g4)
    t = onz.trade(c4, 1, S2 + 99, 101.0, 6 * NS - 1)
    e = g4.O[S2 + 100] - onz.TICK
    assert t["reason"] == "target" and abs(t["exit"] - (e - 1.5 * (101.0 - e))) < 1e-12
    assert g4.L[t["n_exit"]] <= t["exit"] - onz.TICK
    t = onz.trade(c4, 1, S2 + 99, 101.0, 6 * NS - 1, tgt_r=None)
    assert t["reason"] == "time" and t["n_exit"] == t["n_entry"] + onz.MAX_HOLD
    t = onz.trade(c4, 1, S2 + 99, 101.0, S2 + 500, tgt_r=None)
    assert t["reason"] == "segment_end" and t["n_exit"] == S2 + 500
    assert onz.trade(c4, 1, S2 + 500, 101.0, S2 + 500) is None


def test_continuation_sign_and_windows():
    g, cx, (z, ev) = seq(REB, WICK)
    c = onz.continuation(z, cx, ev["D1"])
    assert c["n_entry"] == ev["D1"] + 1 and c["ret15_u"] > 0 and c["mfe60_u"] >= c["ret60_u"] and c["mae60_u"] >= 0
    z2 = onz.Zone(z.kind, z.lo, z.hi, z.n_create, z.n_expire, ev["D1"] + 100, z.u, z.base_n, z.disp_body_u, z.width_u)
    c2 = onz.continuation(z2, cx, ev["D1"])
    assert np.isfinite(c2["ret60_u"]) and np.isnan(c2["ret120_u"]) and np.isnan(c2["mfe240_u"])
