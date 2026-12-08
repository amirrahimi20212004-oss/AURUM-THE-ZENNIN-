"""Synthetic tests for the F1/F2 pipeline (no market data). Run: python -m pytest -q test_f1f2.py"""
import ast
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import f1f2 as F  # noqa: E402
import f1f2_final as FF  # noqa: E402

NS = F.NS
DATE_W, DATE_S = "2019-01-15", "2019-07-15"


def P(x):
    return int(round(x * 1e9))


def mk(rows, inst=None):
    """rows: (ts_recv, action, side, size, flags, bid, ask, bsz, asz). Prices in points."""
    a = list(zip(*rows))
    n = len(rows)
    return dict(ts_recv=np.array(a[0], np.int64), ts_event=np.array(a[0], np.int64) - 1000,
                action=np.array(a[1]), side=np.array(a[2]), size=np.array(a[3], np.int64), flags=np.array(a[4], np.int64),
                bid_px_00=np.array([P(x) if x is not None else F.UNDEF_PRICE for x in a[5]], np.int64),
                ask_px_00=np.array([P(x) if x is not None else F.UNDEF_PRICE for x in a[6]], np.int64),
                bid_sz_00=np.array(a[7], np.int64), ask_sz_00=np.array(a[8], np.int64),
                instrument_id=np.array(inst if inst is not None else [1] * n, np.int64), price=np.zeros(n, np.int64))


def gen(seed=0, date=DATE_W, n_changes=8000, qi_power=0.0, keep_every=None):
    """Synthetic RTH book: mid changes at random times, a size-only update between changes, trades; next mid
    move direction depends on queue imbalance with strength qi_power (0 = martingale)."""
    rng = np.random.default_rng(seed)
    t0 = F.session_t0(date)
    times = np.sort(rng.integers(t0 + NS, t0 + F.SESSION_S * NS - NS, n_changes))
    rows, mid, sp = [], 15000.0, 1
    bs, as_ = 5, 5
    for i, t in enumerate(times):
        qi = (bs - as_) / (bs + as_)
        d = 1 if rng.random() < 0.5 + qi_power * qi else -1
        mid += d * 0.25
        sp = 1 if rng.random() < 0.7 else 2
        bs, as_ = int(rng.integers(1, 11)), int(rng.integers(1, 11))
        b, a = mid - sp * 0.125, mid + sp * 0.125
        b, a = math.floor(b / 0.25) * 0.25, math.ceil(a / 0.25) * 0.25
        if a <= b:
            a = b + 0.25
        side = "B" if d > 0 else "A"
        rows.append((int(t), "T", side, int(rng.integers(1, 6)), 0, b, a, bs, as_))
        rows.append((int(t) + 1000, "A", "N", 0, F.F_LAST, b, a, bs, as_))
        if i + 1 < len(times) and times[i + 1] - t > 20_000_000:
            bs2 = max(1, bs + int(rng.integers(-2, 3)))
            rows.append((int(t) + 10_000_000, "A", "N", 0, F.F_LAST, b, a, bs2, as_))
            bs = bs2
    # 1-s heartbeat records (not book states: no F_LAST) so the feed has no >5 s gaps
    rows += [(int(t0 + k * NS + 500_000_000), "N", "N", 0, 0, 1.0, 2.0, 1, 1) for k in range(F.SESSION_S)]
    rows.sort(key=lambda r: r[0])
    return mk(rows)


# ------------------------------------------------------------------ 1. order-book reconstruction
def test_book_reconstruction_uses_only_last_records_and_validity():
    t0 = F.session_t0(DATE_W)
    rows = [(t0 + 1 * NS, "A", "B", 1, 0, 100.0, 100.25, 9, 9),               # intermediate (no F_LAST): not a state
            (t0 + 1 * NS, "A", "B", 1, F.F_LAST, 100.0, 100.25, 3, 4),
            (t0 + 2 * NS, "C", "A", 1, F.F_LAST, 100.25, 100.25, 3, 4),       # locked -> invalid
            (t0 + 3 * NS, "A", "A", 1, F.F_LAST, None, 100.5, 3, 4),          # undefined bid -> invalid
            (t0 + 4 * NS, "A", "A", 1, F.F_LAST, 100.0, 100.5, 0, 4),         # zero size -> invalid
            (t0 + 5 * NS, "A", "A", 1, F.F_LAST, 100.0, 100.5, 2, 4)]
    S = F.Session.from_records(mk(rows), DATE_W, "synthetic")
    assert len(S.st_ts) == 5 and S.valid.tolist() == [True, False, False, False, True]
    assert S.bsz[0] == 3
    i, ok = S.state_at(np.array([t0 + 2 * NS + 1]))
    assert not ok[0]                                    # book invalid while the locked state prevails


# ------------------------------------------------------------------ 2. OFI
def test_ofi_matches_hand_computation_and_window_boundaries():
    t0 = F.session_t0(DATE_W)
    st = [(100.00, 100.25, 5, 5), (100.00, 100.25, 7, 5), (100.25, 100.50, 2, 6), (100.25, 100.50, 2, 3),
          (100.00, 100.50, 4, 3)]
    rows = [(t0 + (k + 1) * NS, "A", "N", 0, F.F_LAST, b, a, qb, qa) for k, (b, a, qb, qa) in enumerate(st)]
    S = F.Session.from_records(mk(rows), DATE_W, "synthetic")
    # e1: bid same (+7 -5), ask same (-5 +5) -> +2 ; e2: bid up +2, ask up +5 -> +7
    # e3: ask same size 6->3: -3 +6 = +3 ; e4: bid down -2, ask same -3 +3 -> -2
    assert S.e.tolist() == [2, 7, 3, -2]
    t = np.array([t0 + 5 * NS])                          # window [t-W, t): state at exactly t is excluded
    assert S.ofi(t, 10)[0] == 2 + 7 + 3
    assert S.ofi(np.array([t0 + 5 * NS + 1]), 10)[0] == 10
    assert S.ofi(np.array([t0 + 5 * NS + 1]), 2)[0] == 3 - 2      # [t0+3s+1ns, t0+5s+1ns)


# ------------------------------------------------------------------ 3. exchange vs receive timestamps
def test_receive_clock_bad_ts_and_ordering():
    t0 = F.session_t0(DATE_W)
    rows = [(t0 + 1 * NS, "A", "N", 0, F.F_LAST, 100.0, 100.25, 1, 1),
            (t0 + 2 * NS, "A", "N", 0, F.F_LAST | F.F_BAD_TS_RECV, 101.0, 101.25, 1, 1),
            (t0 + 3 * NS, "A", "N", 0, F.F_LAST, 100.25, 100.5, 1, 1)]
    r = mk(rows); r["ts_event"] = np.array([t0 + 3 * NS, t0, t0 + 1 * NS], np.int64)   # exchange order differs
    S = F.Session.from_records(r, DATE_W, "synthetic")
    assert S.diag["bad_ts_recv_dropped"] == 1 and len(S.st_ts) == 2
    i, ok = S.state_before(np.array([t0 + 3 * NS]))     # strict: the state AT t is not "before t"
    assert S.bid[i[0]] == 100.0
    i, ok = S.state_at(np.array([t0 + 3 * NS]))         # prevailing at t includes it
    assert S.bid[i[0]] == 100.25
    r2 = mk(rows[::-1])
    with pytest.raises(ValueError):
        F.Session.from_records(r2, DATE_W, "synthetic")


# ------------------------------------------------------------------ 4. causal cutoffs (prefix invariance)
PRED_COLS = ["r10", "r60b", "r300b", "s60", "spread_ticks", "D", "tod", "ofi60", "ofi10", "qi", "tsv60", "hs30"]


def _truncate(rec, t):
    keep = rec["ts_recv"] < t
    return {k: v[keep] for k, v in rec.items()}


def test_prefix_invariance_f1_features():
    rec = gen(1)
    S = F.Session.from_records(rec, DATE_W, "synthetic")
    rng = np.random.default_rng(0)
    for t in rng.choice(F.grid(S.t0), 25, replace=False):
        a = F.features(S, np.array([t]))[PRED_COLS].values
        St = F.Session.from_records(_truncate(rec, t), DATE_W, "synthetic")
        b = F.features(St, np.array([t]))[PRED_COLS].values
        assert np.allclose(a, b, equal_nan=True), (t, a, b)


def sweep_session(seed=3):
    """Synthetic session with injected buy sweeps (big buy volume + 4-tick ask jump)."""
    rec = gen(seed, n_changes=6000)
    t0 = F.session_t0(DATE_W)
    rows = list(zip(rec["ts_recv"], rec["action"], rec["side"], rec["size"], rec["flags"],
                    rec["bid_px_00"] / 1e9, rec["ask_px_00"] / 1e9, rec["bid_sz_00"], rec["ask_sz_00"]))
    S = F.Session.from_records(rec, DATE_W, "synthetic")
    add = []
    for k in (3000, 6000, 9000, 15000):
        ts = t0 + k * NS
        i, _ = S.state_before(np.array([ts]))
        b, a = S.bid[i[0]], S.ask[i[0]]
        add.append((ts + 100_000_000, "T", "B", 200, 0, b, a, 1, 1))
        add.append((ts + 200_000_000, "A", "N", 0, F.F_LAST, b + 1.0, a + 1.0, 4, 2))
    rows = sorted([tuple(r) for r in rows] + add, key=lambda r: r[0])
    return mk([(int(r[0]), str(r[1]), str(r[2]), int(r[3]), int(r[4]), float(r[5]), float(r[6]), int(r[7]), int(r[8])) for r in rows])


def test_sweep_detection_and_prefix_invariance_f2():
    rec = sweep_session()
    S = F.Session.from_records(rec, DATE_W, "synthetic")
    ev = F.sweeps(S)
    ks = set(ev.k.tolist())
    assert len({3000, 6000, 9000, 15000} & ks) >= 3      # a natural state inside the second may undo one injection
    cols = ["dir", "V", "Q", "disp_ticks", "RR", "R2", "spread_tc", "ofi60"]
    for r in ev.itertuples():
        St = F.Session.from_records(_truncate(rec, r.tc), DATE_W, "synthetic")
        e2 = F.sweeps(St)
        m = e2[e2.k == r.k]
        assert len(m) == 1
        assert np.allclose(m[cols].values.astype(float), ev[ev.k == r.k][cols].values.astype(float), equal_nan=True)


# ------------------------------------------------------------------ 5. missing / interrupted data
def test_gaps_flags_and_truncation_invalidate_predictions():
    rec = gen(2)
    t0 = F.session_t0(DATE_W)
    gap_a, gap_b = t0 + 12000 * NS, t0 + 12030 * NS
    keep = (rec["ts_recv"] < gap_a) | (rec["ts_recv"] >= gap_b)
    r = {k: v[keep] for k, v in rec.items()}
    S = F.Session.from_records(r, DATE_W, "synthetic")
    tg = F.grid(t0)
    f = F.features(S, tg)
    hit = (tg - 300 * NS <= gap_b) & (tg + 2 * F.L_NS + 60 * NS >= gap_a)
    assert not f.valid[hit].any() and f.valid[~hit].mean() > 0.95
    assert S.diag["gaps_over_5s"] >= 1
    # MAYBE_BAD_BOOK and book clear mark intervals invalid
    r2 = {k: v.copy() for k, v in rec.items()}
    j = np.searchsorted(r2["ts_recv"], t0 + 15000 * NS); r2["flags"][j] |= F.F_MAYBE_BAD_BOOK
    jr = np.searchsorted(r2["ts_recv"], t0 + 18000 * NS); r2["action"] = r2["action"].astype("U1"); r2["action"][jr] = "R"
    S2 = F.Session.from_records(r2, DATE_W, "synthetic")
    assert not S2.clear(np.array([t0 + 15000 * NS]), np.array([t0 + 15001 * NS]))[0]
    assert not S2.clear(np.array([t0 + 18000 * NS]), np.array([t0 + 18001 * NS]))[0]
    # interrupted file: data ends at 14:00 -> later predictions invalid / targets not ok
    r3 = _truncate(rec, t0 + 16200 * NS)
    S3 = F.Session.from_records(r3, DATE_W, "synthetic")
    f3, g3 = F.features(S3, tg), F.targets(S3, tg)
    late = tg > t0 + 16200 * NS - 60 * NS
    assert not (f3.valid[late]).any()


# ------------------------------------------------------------------ 6. contract roll
def test_roll_two_instruments_rejected():
    rec = gen(4, n_changes=200)
    inst = np.ones(len(rec["ts_recv"]), np.int64); inst[len(inst) // 2:] = 2
    rec["instrument_id"] = inst
    with pytest.raises(ValueError, match="roll"):
        F.Session.from_records(rec, DATE_W, "synthetic")


# ------------------------------------------------------------------ 7. positive / negative controls
def test_positive_control_pc2_detects_qi_and_null_does_not():
    import stage_a as SA
    xs, ys, gs, xn, yn, gn = [], [], [], [], [], []
    for i in range(8):
        S = F.Session.from_records(gen(10 + i, qi_power=0.4, n_changes=3000), DATE_W, "synthetic")
        q = SA.pc2_queue_imbalance(S); xs.append(q[0]); ys.append(q[1]); gs.append(np.full(len(q[0]), i))
        S0 = F.Session.from_records(gen(30 + i, qi_power=0.0, n_changes=3000), DATE_W, "synthetic")
        q0 = SA.pc2_queue_imbalance(S0); xn.append(q0[0]); yn.append(q0[1]); gn.append(np.full(len(q0[0]), i))
    assert SA.logit_cluster(xs, ys, gs)["t"] > 5
    assert abs(SA.logit_cluster(xn, yn, gn)["t"]) < 3.5


def test_positive_control_pc1_contemporaneous_ofi():
    S = F.Session.from_records(gen(5, n_changes=12000), DATE_W, "synthetic")
    tg = F.grid(S.t0); f = F.features(S, tg)
    i0, ok0 = S.state_before(tg); i1, ok1 = S.state_before(tg - 60 * NS)
    dmid = (S.bid[i0] + S.ask[i0] - S.bid[i1] - S.ask[i1]) / 2
    m = f.valid.values & ok0 & ok1
    assert np.polyfit(f.ofi60[m], dmid[m], 1)[0] > 0


def test_negative_controls_preserve_structure_and_break_alignment():
    rng = np.random.default_rng(0)
    yrs = {f"s{i}": 2017 + i % 5 for i in range(20)}
    m = FF.nc1_derangement(yrs, rng)
    assert all(m[s] != s and yrs[m[s]] == yrs[s] for s in yrs)
    x = np.sin(np.arange(2148) / 50.0)
    xs = FF.nc2_shift(x, (180, 720), rng)
    assert np.allclose(np.sort(xs), np.sort(x)) and not np.allclose(xs, x)
    # swapped predictor kills a real relation
    G, n = 20, 400
    groups = np.repeat(np.arange(G), n); B = np.ones((G * n, 1))
    xa = rng.normal(size=G * n); y = 0.2 * xa + rng.normal(size=G * n)
    assert FF.clustered_slope(y, B, xa, groups, "synthetic")["p"] < 1e-6
    perm = np.concatenate([np.arange(n) + n * ((g + 1) % G) for g in range(G)])
    assert FF.clustered_slope(y, B, xa[perm], groups, "synthetic")["p"] > 0.001


# ------------------------------------------------------------------ 8. session boundaries / DST
@pytest.mark.parametrize("date,utc_hour", [(DATE_W, 14), (DATE_S, 13)])
def test_grid_boundaries_dst(date, utc_hour):
    t0 = F.session_t0(date)
    assert pd.Timestamp(t0, tz="UTC").hour == utc_hour and pd.Timestamp(t0, tz="UTC").minute == 30
    g = F.grid(t0)
    et = pd.to_datetime(g, utc=True).tz_convert("America/New_York")
    assert len(g) == 2148 and et[0].strftime("%H:%M:%S") == "10:00:00" and et[-1].strftime("%H:%M:%S") == "15:57:50"
    assert g[-1] + 2 * F.L_NS + 60 * NS <= t0 + F.END_S * NS


def test_records_before_open_dropped_and_late_points_invalid():
    rec = gen(6, n_changes=4000)
    t0 = F.session_t0(DATE_W)
    pre = mk([(t0 - 5 * NS, "A", "N", 0, F.F_LAST, 1.0, 2.0, 1, 1)])
    r = {k: np.r_[pre[k], rec[k]] for k in rec}
    S = F.Session.from_records(r, DATE_W, "synthetic")
    assert S.diag["records_before_0930_dropped"] == 1 and S.st_ts.min() >= t0
    f = F.features(S, np.array([t0 + (F.END_S - 30) * NS, t0 + 1700 * NS]))
    assert not f.valid.any()                   # exit after 15:59 / before 10:00 warm-up


# ------------------------------------------------------------------ 9. cross-fitting and clustered inference
def test_crossfit_never_uses_own_session_and_clustered_se_formula():
    rng = np.random.default_rng(1)
    G, n = 10, 50
    groups = np.repeat(np.arange(G), n)
    X = np.column_stack([np.ones(G * n), rng.normal(size=G * n)]); y = rng.normal(size=G * n)
    fold = dict(zip(range(G), FF.fold_of_sessions([f"2019-01-{i + 10:02d}" for i in range(G)])))
    p1 = FF.crossfit(y, X, groups, fold, "synthetic")
    y2 = y.copy(); y2[groups == 3] += 100
    p2 = FF.crossfit(y2, X, groups, fold, "synthetic")
    assert np.allclose(p1[groups == 3], p2[groups == 3])
    # CR1 SE equals the explicit sandwich
    B = np.ones((G * n, 1)); x = X[:, 1]
    r = FF.clustered_slope(y, B, x, groups, "synthetic")
    ro = x - x.mean(); ry = y - y.mean(); b = ro @ ry / (ro @ ro); e = ry - b * ro
    sc = np.array([np.sum((ro * e)[groups == g]) for g in range(G)])
    assert r["se"] == pytest.approx(math.sqrt(sc @ sc * G / (G - 1)) / (ro @ ro))


def test_clustered_slope_null_size_with_session_dependence():
    rng = np.random.default_rng(2)
    rej = 0
    for _ in range(300):
        G, n = 20, 200
        groups = np.repeat(np.arange(G), n)
        u = np.repeat(rng.normal(size=G), n)                     # session effects in y and x
        x = np.repeat(rng.normal(size=G), n) + rng.normal(size=G * n)
        y = u + rng.standard_t(4, G * n)
        rej += FF.clustered_slope(y, np.ones((G * n, 1)), x, groups, "synthetic")["p"] < 0.05
    assert 0.02 <= rej / 300 <= 0.09


# ------------------------------------------------------------------ 10. economic execution
def test_fill_at_live_quote_after_latency_never_pre_signal_price():
    t0 = F.session_t0(DATE_W)
    t = t0 + 5000 * NS
    rows = [(t0 + 4000 * NS, "A", "N", 0, F.F_LAST, 100.0, 100.25, 3, 3),
            (t + 100_000_000, "A", "N", 0, F.F_LAST, 101.0, 101.25, 3, 3),     # quote moves after decision
            (t + F.L_NS, "A", "N", 0, F.F_LAST, 101.25, 101.5, 3, 3),          # state exactly at arrival counts
            (t + 60_400_000_000, "A", "N", 0, F.F_LAST, 102.0, 102.25, 3, 3)]
    S = F.Session.from_records(mk(rows), DATE_W, "synthetic")
    g = F.targets(S, np.array([t]))
    assert g.ask_entry[0] == 101.5 and g.entry_state_ts[0] >= t        # live quote at t+L, not the pre-decision 100.25
    assert g.bid_exit[0] == 102.0
    tr = FF.execute(np.array([t]), np.array([5.0]), np.array([0.5]), g.ask_entry.values, g.bid_entry.values,
                    g.bid_exit.values, g.ask_exit.values, np.array([t + 2 * F.L_NS + 60 * NS]), "synthetic")
    assert len(tr) == 1 and tr[0]["net"] == pytest.approx(102.0 - 101.5 - FF.FEE)


def test_f2_entry_uses_post_confirmation_quote():
    rec = sweep_session()
    S = F.Session.from_records(rec, DATE_W, "synthetic")
    ev = F.sweeps(S); ev = ev[ev.k == 6000]
    g = F.sweep_targets(S, ev)
    pre_i, _ = S.state_before(np.array([S.t0 + 6000 * NS]))
    assert g.entry_state_ts.iloc[0] <= ev.tc.iloc[0] + F.L_NS
    assert g.ask_entry.iloc[0] >= S.ask[pre_i[0]] + 1.0 - 1e-9 or g.entry_state_ts.iloc[0] > ev.t.iloc[0]


def test_execution_one_position_threshold_and_stress():
    t = np.arange(10) * 10 * NS
    mu = np.array([1, 0.1, 1, 1, -1, 1, 1, 1, 1, 1.0]); cost = np.full(10, 0.5)
    px = np.full(10, 100.0)
    ex_time = t + 61 * NS
    tr = FF.execute(t, mu, cost, px + 0.25, px, px + 1, px + 1.25, ex_time, "synthetic")
    assert [x["t"] for x in tr] == [t[0], t[7]]                         # busy until exit; small mu skipped
    st = FF.execute(t, mu, cost, px + 0.25, px, px + 1, px + 1.25, ex_time, "synthetic", extra_ticks=1, fee=5.5 / 20)
    assert st[0]["net"] == pytest.approx(tr[0]["net"] - 0.5 - (5.5 - 4.5) / 20)


# ------------------------------------------------------------------ Stage A lock (owner requirement 3)
def test_final_statistics_locked_for_market_data():
    assert not FF.UNLOCK.exists()
    for fn, args in ((FF.clustered_slope, (np.zeros(4), np.ones((4, 1)), np.arange(4.0), np.arange(4))),
                     (FF.clustered_mean, (np.zeros(4), np.arange(4))),
                     (FF.crossfit, (np.zeros(4), np.ones((4, 1)), np.arange(4), {i: i % 5 for i in range(4)})),
                     (FF.execute, tuple(np.zeros(1) for _ in range(8)))):
        with pytest.raises(PermissionError):
            fn(*args, "market")


def test_stage_a_program_cannot_compute_efficacy_or_pnl():
    src = (HERE / "stage_a.py").read_text()
    tree = ast.parse(src)
    imported = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
                for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert "f1f2_final" not in imported and "f1f2_power_sim" not in imported
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for forbidden in ("clustered_slope", "clustered_mean", "crossfit", "execute", "sweep_targets", "nc1_derangement"):
        assert forbidden not in names
    import stage_a as SA
    assert {"beta", "partial_rho", "pnl", "net_per_trade"} <= set(SA.FORBIDDEN_OUTPUT_KEYS)
    # the only cross-product of predictor and target is forbidden: deff uses separate ACFs
    assert "acf(ols_resid(B, yv)" in src and "acf(ols_resid(B, f.ofi60" in src


def test_fetch_refuses_without_approval_and_manifest_is_dev_only(tmp_path, monkeypatch):
    import fetch_stage_a as FS
    man = pd.read_csv(HERE / "STAGE_A_MANIFEST.csv")
    FS.check_manifest(man)
    if (HERE / "APPROVAL.json").exists():
        pytest.skip("approval present")
    with pytest.raises(SystemExit, match="REFUSED"):
        FS.main()


def test_sample_size_rule():
    import stage_a as SA
    r = SA.sample_size_rule(4.05, 150)
    assert r["recommended_total_sessions"] == 60
    assert SA.sample_size_rule(8.1, 150)["recommended_total_sessions"] == 80


# ------------------------------------------------------------------ Stage B pre-purchase execution audit
def _perturb_after(rec, t_cut, seed=0):
    """Randomise every book/trade field of records with ts_recv > t_cut (information not yet available)."""
    r = {k: v.copy() for k, v in rec.items()}
    m = r["ts_recv"] > t_cut
    rng = np.random.default_rng(seed)
    r["bid_px_00"][m] = P(10000.0) + rng.integers(0, 40, m.sum()) * P(0.25)
    r["ask_px_00"][m] = r["bid_px_00"][m] + P(0.25)
    r["bid_sz_00"][m] = rng.integers(1, 50, m.sum()); r["ask_sz_00"][m] = rng.integers(1, 50, m.sum())
    r["size"][m] = rng.integers(1, 50, m.sum())
    return r


def test_entry_fill_never_uses_records_after_order_arrival():
    rec = gen(21)
    t0 = F.session_t0(DATE_W)
    for t in np.random.default_rng(1).choice(F.grid(t0), 15, replace=False):
        a = F.targets(F.Session.from_records(rec, DATE_W, "synthetic"), np.array([t]))
        b = F.targets(F.Session.from_records(_perturb_after(rec, t + F.L_NS), DATE_W, "synthetic"), np.array([t]))
        assert a.ask_entry[0] == b.ask_entry[0] and a.bid_entry[0] == b.bid_entry[0]
        assert a.entry_state_ts[0] <= t + F.L_NS
        c = F.targets(F.Session.from_records(_perturb_after(rec, t + 2 * F.L_NS + 60 * NS), DATE_W, "synthetic"), np.array([t]))
        assert a.bid_exit[0] == c.bid_exit[0] and a.ask_exit[0] == c.ask_exit[0] and a.y_pts[0] == c.y_pts[0]


def test_features_never_use_records_at_or_after_decision_time():
    rec = gen(22)
    S = F.Session.from_records(rec, DATE_W, "synthetic")
    for t in np.random.default_rng(2).choice(F.grid(S.t0), 15, replace=False):
        a = F.features(S, np.array([t]))[PRED_COLS].values
        b = F.features(F.Session.from_records(_perturb_after(rec, t - 1), DATE_W, "synthetic"), np.array([t]))[PRED_COLS].values
        assert np.allclose(a, b, equal_nan=True)


def test_uniform_receive_clock_offset_is_equivariant():
    """A session whose ts_recv is uniformly +1 s (Databento 2018 known issue) gives identical features and targets
    on a grid shifted by +1 s: no look-ahead, only a 1-s wall-clock misalignment."""
    rec = gen(23)
    r2 = {k: v.copy() for k, v in rec.items()}; r2["ts_recv"] = r2["ts_recv"] + NS
    S, S2 = F.Session.from_records(rec, DATE_W, "synthetic"), F.Session.from_records(r2, DATE_W, "synthetic")
    tg = F.grid(S.t0)[100:2000:97]
    cols = ["spread_ticks", "ofi60", "ofi10", "qi", "tsv60", "D"]          # raw (unscaled) quantities: exact
    fa, fb = F.features(S, tg), F.features(S2, tg + NS)
    assert np.allclose(fa[cols].values, fb[cols].values, equal_nan=True, rtol=1e-9, atol=1e-9)
    # the vol normaliser samples fixed wall-clock 10-s marks, so the offset session's s60 is up to 1 s staler
    # (still strictly causal); it differs only slightly
    assert np.nanmax(np.abs(np.log(fb.s60.values / fa.s60.values))) < 0.2
    a, b = F.targets(S, tg), F.targets(S2, tg + NS)
    assert np.allclose(a[["ask_entry", "bid_exit", "y_pts"]].values, b[["ask_entry", "bid_exit", "y_pts"]].values, equal_nan=True)


# ------------------------------------------------------------------ Amendment 2: causal executable evaluation
import f1f2_amend2 as A2  # noqa: E402


def test_amend2_forward_only_never_uses_later_sessions():
    rng = np.random.default_rng(5)
    sess = [dict(X=np.column_stack([np.ones(50), rng.normal(size=50)]), y=rng.normal(size=50), s60=np.ones(50)) for _ in range(20)]
    a = A2.forward_forecasts(sess, "synthetic")
    sess2 = [dict(s) for s in sess]; sess2[18] = dict(sess[18], y=sess[18]["y"] + 50)
    b = A2.forward_forecasts(sess2, "synthetic")
    assert all(np.isnan(a[i]).all() for i in range(A2.MIN_TRAIN))
    assert np.allclose(a[17], b[17]) and np.allclose(a[18], b[18]) and not np.allclose(a[19], b[19])


def test_amend2_eligibility_ignores_future_gaps_and_exits_after_gap():
    rec = gen(31)
    t0 = F.session_t0(DATE_W)
    t = t0 + 12000 * NS
    gap_a, gap_b = t + 30 * NS, t + 120 * NS                          # gap occurs AFTER the decision
    keep = (rec["ts_recv"] < gap_a) | (rec["ts_recv"] >= gap_b)
    S = F.Session.from_records({k: v[keep] for k, v in rec.items()}, DATE_W, "synthetic")
    S0 = F.Session.from_records(rec, DATE_W, "synthetic")
    assert A2.causal_eligible(S, np.array([t]))[0] == A2.causal_eligible(S0, np.array([t]))[0] == True  # noqa: E712
    assert not F.features(S, np.array([t])).valid[0]                  # the frozen filter would have dropped it
    tr = A2.execute_causal(S, np.array([t]), np.array([50.0]), np.array([0.5]), "synthetic")
    assert len(tr) == 1 and tr[0]["exit_delayed"]


def test_amend2_stale_or_invalid_book_handling():
    t0 = F.session_t0(DATE_W)
    t = t0 + 5000 * NS
    rows = [(t0 + 4000 * NS + k * NS, "A", "N", 0, F.F_LAST, 100.0, 100.25, 3, 3) for k in range(0, 995)]
    rows += [(t - 1 * NS, "A", "N", 0, F.F_LAST, 100.0, 100.25, 3, 3), (t + 100_000_000, "C", "N", 0, F.F_LAST, 100.25, 100.25, 3, 3)]
    rows += [(t + 70 * NS, "A", "N", 0, F.F_LAST, 101.0, 101.25, 3, 3)]
    S = F.Session.from_records(mk(rows), DATE_W, "synthetic")
    assert A2.causal_eligible(S, np.array([t]))[0]
    assert A2.execute_causal(S, np.array([t]), np.array([5.0]), np.array([0.5]), "synthetic") == []   # locked book at arrival
    rows2 = [(t0 + 4000 * NS + k * NS, "A", "N", 0, F.F_LAST, 100.0, 100.25, 3, 3) for k in range(0, 990)]
    S2 = F.Session.from_records(mk(rows2), DATE_W, "synthetic")
    assert not A2.causal_eligible(S2, np.array([t]))[0]               # last state 11 s old: stale


def test_amend2_locked_for_market_data():
    with pytest.raises(PermissionError):
        A2.forward_forecasts([], "market")
