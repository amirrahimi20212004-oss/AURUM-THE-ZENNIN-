"""EX1 exploratory walk-forward — implements EX1_PREREG_FROZEN.md exactly. CME DEV bars only (2017-04..2021-12).

No validation (2022-2023) or holdout (2024-2026) data is loaded: the input pickle contains DEV sessions only and
`assert_dev_only` aborts otherwise. Run once after the freeze commit:  PYTHONPATH=../src python ex1.py
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

from engine import TICK  # noqa: E402
from stats import holm, norm_sf  # noqa: E402
import features as FT  # noqa: E402

# ---------------------------------------------------------------- frozen constants (spec §1-§7)
COMM = 4.50 / 20.0                       # $4.50 RT / $20 per point
MIN_PTS, MIN_R = 2.0, 0.05               # minimum economically meaningful effect, per trade
TEST_YEARS = (2019, 2020, 2021)
LAMBDAS = (1.0, 10.0, 100.0, 1000.0)
KS = (0.0, 0.5, 1.0)
ABSTAIN_R = 0.05
B, SEED = 10_000, 11
N_PLACEBO, PLACEBO_SEED, MIN_SHIFT = 200, 12, 60
OPEN8 = ["rv20", "vol_exp", "gap", "on_range", "open_vs_va", "va_width", "prev_eff", "fb5"]
ALL12 = OPEN8 + ["or_width", "or_drive", "relvol30", "eff30"]
S1_FIRST, S1_LAST, OR_N = 30, 269, 30
S2_IN, S2_OUT = 360, 389
S3_FIRST, S3_LAST, S3_MAX = 90, 329, 2
S4_IN, S4_OUT = 1, 150
TE = 385
CANDS = ["U1", "U2", "U3", "U4", "H1", "H2", "H3", "H4", "P-CELL", "P-RIDGE"]
U_OF = {"U1": "S1", "U2": "S2", "U3": "S3", "U4": "S4"}


# ---------------------------------------------------------------- execution (spec §2)
def fill_trade(O, H, L, SPK, k, d, exit_k, stop=None, target=None, dyn_target=None):
    """One trade on a single session's bar arrays. Entry at open of bar k (+1 tick adverse).
    Per bar: stop first (pessimistic), then limit target. Stop-market: fill min(open, stop) (long) - 1 tick
    - 1 tick if spike bar. Limit: fills only on a 1-tick trade-through at the limit price; a limit already
    through at a bar's open fills at that open. Time exit: open of bar exit_k - 1 tick (+1 if spike bar).
    dyn_target[j-1] is the target resting during bar j (VWAP as of the prior bar's close).
    Returns (net_pts, cost_pts, exit_bar, reason)."""
    e = O[k] + d * TICK
    for j in range(k, exit_k):
        if stop is not None:
            if d > 0 and L[j] <= stop:
                slip = TICK * (1 + SPK[j])
                return d * (min(O[j], stop) - slip - e) - COMM, COMM + TICK + slip, j, "stop"
            if d < 0 and H[j] >= stop:
                slip = TICK * (1 + SPK[j])
                return d * (max(O[j], stop) + slip - e) - COMM, COMM + TICK + slip, j, "stop"
        t = dyn_target[j - 1] if dyn_target is not None else target
        if t is not None:
            if d > 0:
                f = O[j] if O[j] >= t + TICK else (t if H[j] >= t + TICK else None)
            else:
                f = O[j] if O[j] <= t - TICK else (t if L[j] <= t - TICK else None)
            if f is not None:
                return d * (f - e) - COMM, COMM + TICK, j, "target"
    slip = TICK * (1 + SPK[exit_k])
    return d * (O[exit_k] - d * slip - e) - COMM, COMM + TICK + slip, exit_k, "time"


def s1_trades(O, H, L, C, SPK, start=S1_FIRST):
    orh, orl = H[:OR_N].max(), L[:OR_N].min()
    mid = (orh + orl) / 2
    for j in range(max(S1_FIRST, start), S1_LAST + 1):
        d = 1 if C[j] > orh else (-1 if C[j] < orl else 0)
        if d == 0:
            continue
        k = j + 1
        R = max(abs(O[k] + d * TICK - mid), TICK)
        return [fill_trade(O, H, L, SPK, k, d, TE, stop=mid) + (R,)]
    return []


def s2_trades(O, H, L, C, SPK, pclose, rv20):
    d = int(np.sign(C[29] - pclose))
    if d == 0:
        return []
    R = (O[S2_IN] + d * TICK) * rv20 * math.sqrt(30)
    return [fill_trade(O, H, L, SPK, S2_IN, d, S2_OUT) + (R,)]


def s3_trades(O, H, L, C, SPK, VW, rng, start=S3_FIRST):
    out, j, R = [], max(S3_FIRST, start), 0.25 * rng
    while j <= S3_LAST and len(out) < S3_MAX:
        dev = C[j] - VW[j]
        if abs(dev) >= 0.25 * rng:
            d = -1 if dev > 0 else 1
            k = j + 1
            stop = O[k] + d * TICK - d * R
            tr = fill_trade(O, H, L, SPK, k, d, TE, stop=stop, dyn_target=VW)
            out.append(tr + (R,))
            j = tr[2]           # next signal may form at the close of the exit bar (flat by then)
            if tr[3] == "time":
                break
        else:
            j += 1
    return out


def s4_trades(O, H, L, C, SPK, pclose, rng):
    gap = O[0] - pclose
    if abs(gap) < 0.25 * rng:
        return []
    d = -1 if gap > 0 else 1
    R = 0.5 * abs(gap)
    stop = O[S4_IN] + d * TICK - d * R
    return [fill_trade(O, H, L, SPK, S4_IN, d, S4_OUT, stop=stop, target=pclose) + (R,)]


def _agg(trs):
    if not trs:
        return 0.0, 0.0, 0, 0.0
    return (float(sum(t[0] for t in trs)), float(sum(t[0] / t[4] for t in trs)), len(trs),
            float(sum(t[1] for t in trs)))


# ---------------------------------------------------------------- sample, calendar, outcomes
def build_sample(m):
    """EX1 sample (spec §1): tradeable DEV sessions whose immediately preceding exchange RTH session is the
    previous grid session (so the prior 16:00 close exists), with known RNG and rv20."""
    f, _ = FT.compute(m)
    d = m.d
    rth_days = pd.DatetimeIndex(sorted(d.loc[d.rth, "gday"].unique()))
    pos = rth_days.get_indexer(m.days)
    prior_valid = np.zeros(m.S, bool)
    for s in range(1, m.S):
        prior_valid[s] = pos[s] > 0 and rth_days[pos[s] - 1] == m.days[s - 1]
    dev = m.tradeable & (m.split == "DEV")
    ok = dev & prior_valid & ~np.isnan(m.med20_range) & f["rv20"].notna().values
    cal = dict(rth_dates_in_raw=int(len(rth_days)), grid_sessions_ge380=int(m.S),
               early_close_or_short_excluded=int(len(rth_days) - m.S),
               tradeable_dev=int(dev.sum()), prior_session_not_full_excluded=int((dev & ~prior_valid).sum()),
               sample=int(ok.sum()))
    return np.flatnonzero(ok), f, cal


def outcomes(m, sidx, f):
    rows = []
    for s in sidx:
        O, H, L, C, SPK, VW = m.O[s], m.H[s], m.L[s], m.C[s], m.SPK[s].astype(int), m.VWAP[s]
        pclose, rng, rv = m.C[s - 1, -1], m.med20_range[s], f.at[s, "rv20"]
        t1, t2 = s1_trades(O, H, L, C, SPK), s2_trades(O, H, L, C, SPK, pclose, rv)
        t3, t4 = s3_trades(O, H, L, C, SPK, VW, rng), s4_trades(O, H, L, C, SPK, pclose, rng)
        r = {"s": s}
        for name, trs in (("S1", t1), ("S2", t2), ("S3", t3), ("S4", t4)):
            r[name + "_pts"], r[name + "_R"], r[name + "_n"], r[name + "_cost"] = _agg(trs)
            r[name + "_win"] = sum(t[0] > 0 for t in trs)
        r["S2_elig"], r["S4_elig"] = len(t2) > 0, len(t4) > 0
        x4 = t4[0][2] if t4 else 0
        r["S4_exit"] = x4
        # post-S4 versions (portfolio overlap rule): signals only at closes of bars >= S4's exit bar
        p1 = s1_trades(O, H, L, C, SPK, start=x4) if t4 else t1
        p3 = s3_trades(O, H, L, C, SPK, VW, rng, start=x4) if t4 else t3
        for name, trs in (("S1p", p1), ("S3p", p3)):
            r[name + "_pts"], r[name + "_R"], r[name + "_n"], r[name + "_cost"] = _agg(trs)
            r[name + "_win"] = sum(t[0] > 0 for t in trs)
        rows.append(r)
    Y = pd.DataFrame(rows)
    Y["year"] = [m.days[s].year for s in sidx]
    Y["date"] = [str(m.days[s].date()) for s in sidx]
    return Y


# ---------------------------------------------------------------- folds (spec §3)
def split_idx(years, test_year):
    """Outer fold: train = sample sessions before test_year minus the last one (1-session embargo)."""
    tr = np.flatnonzero(years < test_year)[:-1]
    te = np.flatnonzero(years == test_year)
    return tr, te


def inner_idx(years, tr):
    last = years[tr].max()
    itr = tr[years[tr] < last][:-1]
    iva = tr[years[tr] == last]
    return itr, iva


# ---------------------------------------------------------------- models
def rows_for(Y, S, idx):
    """Training rows for a strategy model: S2/S4 on eligible days (eligibility known at decision time);
    S1/S3 on all days (no signal -> day-R 0)."""
    if S in ("S2", "S4"):
        return idx[Y[S + "_elig"].values[idx]]
    return idx


class Cell:
    def __init__(self, Y, F, tr):
        self.q = np.nanquantile(F["rv20"].values[tr], [1 / 3, 2 / 3])
        self.tab = {}
        for S in ("S1", "S2", "S3", "S4"):
            r = rows_for(Y, S, tr)
            t = self.terc(F, r)
            y = Y[S + "_R"].values[r]
            for c in range(3):
                v = y[t == c]
                self.tab[(S, c)] = ((v.mean(), v.std(ddof=1) / math.sqrt(len(v))) if len(v) >= 2 else (np.nan, np.nan))

    def terc(self, F, idx):
        x = F["rv20"].values[idx]
        return np.where(x < self.q[0], 0, np.where(x < self.q[1], 1, 2))

    def score(self, S, F, idx, k):
        t = self.terc(F, idx)
        mu = np.array([self.tab[(S, c)][0] for c in t])
        se = np.array([self.tab[(S, c)][1] for c in t])
        sc = mu - k * se
        return np.where(np.isnan(sc), -np.inf, sc)


class Ridge:
    def __init__(self, Y, F, tr, lam):
        self.m = {}
        for S in ("S1", "S2", "S3", "S4"):
            cols = OPEN8 if S == "S4" else ALL12
            r = rows_for(Y, S, tr)
            X0 = F[cols].values[r].astype(float)
            mu, sd = np.nanmean(X0, 0), np.nanstd(X0, 0)
            sd = np.where(sd > 0, sd, 1.0)
            X = np.nan_to_num((X0 - mu) / sd)
            y = Y[S + "_R"].values[r]
            xm, ym = X.mean(0), y.mean()
            Xc = X - xm
            A = Xc.T @ Xc + lam * np.eye(len(cols))
            Ai = np.linalg.inv(A)
            beta = Ai @ Xc.T @ (y - ym)
            res = y - ym - Xc @ beta
            n, p = len(y), len(cols)
            s2 = float(res @ res) / max(n - p - 1, 1)
            V = s2 * Ai @ (Xc.T @ Xc) @ Ai
            self.m[S] = (cols, mu, sd, xm, ym, beta, V, s2 / n)

    def score(self, S, F, idx, k):
        cols, mu, sd, xm, ym, beta, V, v0 = self.m[S]
        X = np.nan_to_num((F[cols].values[idx].astype(float) - mu) / sd) - xm
        pred = ym + X @ beta
        sig = np.sqrt(v0 + np.einsum("ij,jk,ik->i", X, V, X))
        return pred - k * sig


def act(model, Y, F, idx, k):
    """Portfolio actions on sessions idx: a4 (take S4 at 09:31) and a10 in {0 none, 1 S1, 2 S2, 3 S3}."""
    e4 = Y["S4_elig"].values[idx]
    a4 = e4 & (model.score("S4", F, idx, k) > ABSTAIN_R)
    sc = np.vstack([model.score("S1", F, idx, k), model.score("S2", F, idx, k), model.score("S3", F, idx, k)])
    sc[1, ~Y["S2_elig"].values[idx]] = -np.inf
    best = sc.argmax(0)
    a10 = np.where(sc.max(0) > ABSTAIN_R, best + 1, 0)
    return a4, a10


def evaluate(Y, idx, a4, a10):
    """Daily (pts, R, n, cost, wins) of executing actions on sessions idx (one contract, no overlap)."""
    g = lambda c: Y[c].values[idx]
    t4 = a4 & g("S4_elig")
    out = {}
    for q in ("pts", "R", "n", "cost", "win"):
        v = np.where(t4, g("S4_" + q), 0).astype(float)
        s1 = np.where(t4, g("S1p_" + q), g("S1_" + q))
        s3 = np.where(t4, g("S3p_" + q), g("S3_" + q))
        v = v + np.select([a10 == 1, a10 == 2, a10 == 3], [s1, g("S2_" + q), s3], 0)
        out[q] = v
    return out


def policy(kind, Y, F, tr, te, years):
    itr, iva = inner_idx(years, tr)
    grid = [(None, k) for k in KS] if kind == "cell" else [(lam, k) for lam in LAMBDAS for k in KS]
    best, best_v = None, -np.inf
    inner_models = {}
    for lam, k in grid:
        if lam not in inner_models:
            inner_models[lam] = Cell(Y, F, itr) if kind == "cell" else Ridge(Y, F, itr, lam)
        a4, a10 = act(inner_models[lam], Y, F, iva, k)
        v = evaluate(Y, iva, a4, a10)["R"].sum()
        if v > best_v + 1e-12:
            best, best_v = (lam, k), v
    lam, k = best
    model = Cell(Y, F, tr) if kind == "cell" else Ridge(Y, F, tr, lam)
    a4, a10 = act(model, Y, F, te, k)
    return a4, a10, dict(lam=lam, k=k, inner_val_total_R=float(best_v))


def pipeline(Y, F, years, with_policies=True):
    """Full walk-forward. Returns per-candidate daily outcome dicts over OOS sessions (time order)."""
    res = {c: [] for c in CANDS + ["BEST-TRAIN"]}
    meta = {"folds": []}
    acts = {"P-CELL": [], "P-RIDGE": []}
    for ty in TEST_YEARS:
        tr, te = split_idx(years, ty)
        fm = dict(test_year=ty, n_train=int(len(tr)), n_test=int(len(te)),
                  train_first=Y.date.values[tr[0]], train_last=Y.date.values[tr[-1]])
        z = np.zeros(len(te), bool)
        for c, S in U_OF.items():
            res[c].append(_daily(Y, S, te, ~z))
        q_rv = np.nanquantile(F["rv20"].values[tr], [1 / 3, 2 / 3])
        q_or = np.nanquantile(F["or_width"].values[tr], [1 / 3, 2 / 3])
        rv, orw, ova = (F[c].values[te] for c in ("rv20", "or_width", "open_vs_va"))
        res["H1"].append(_daily(Y, "S2", te, rv >= q_rv[1]))
        res["H2"].append(_daily(Y, "S1", te, orw <= q_or[0]))
        res["H3"].append(_daily(Y, "S3", te, (ova >= 0) & (ova <= 1)))
        res["H4"].append(_daily(Y, "S4", te, rv <= q_rv[1]))
        fm.update(rv20_q=q_rv.round(8).tolist(), or_width_q1=float(q_or[0]))
        # best-in-training baseline: highest training mean R per trade
        trm = {S: Y[S + "_R"].values[tr].sum() / max(Y[S + "_n"].values[tr].sum(), 1) for S in U_OF.values()}
        bS = max(trm, key=trm.get)
        res["BEST-TRAIN"].append(_daily(Y, bS, te, ~z))
        fm.update(best_in_training=bS, train_mean_R=trm)
        if with_policies:
            for c, kind in (("P-CELL", "cell"), ("P-RIDGE", "ridge")):
                a4, a10, info = policy(kind, Y, F, tr, te, years)
                res[c].append(evaluate(Y, te, a4, a10))
                acts[c].append((te, a4, a10))
                fm[c] = dict(info, n_s4=int(a4.sum()), n_s1=int((a10 == 1).sum()), n_s2=int((a10 == 2).sum()),
                             n_s3=int((a10 == 3).sum()), n_none=int((a10 == 0).sum()))
        meta["folds"].append(fm)
    out = {c: {q: np.concatenate([d[q] for d in v]) for q in v[0]} for c, v in res.items() if v}
    return out, meta, acts


def _daily(Y, S, idx, mask):
    return {q: np.where(mask, Y[f"{S}_{q}"].values[idx], 0).astype(float) for q in ("pts", "R", "n", "cost", "win")}


def trade_mean(d):
    n = d["n"].sum()
    return float(d["pts"].sum() / n) if n > 0 else 0.0


# ---------------------------------------------------------------- inference (spec §5, §6)
def boot_stats(d, bidx):
    pts, R, n = d["pts"], d["R"], d["n"]
    obs_day = pts.mean()
    bp, bR, bn = pts[bidx].sum(1), R[bidx].sum(1), n[bidx].sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        tm, tR = bp / bn, bR / bn
    bday = bp / pts.size
    p = (1 + np.sum(bday - obs_day >= obs_day)) / (B + 1)
    q = lambda a: [float(np.nanquantile(a, 0.025)), float(np.nanquantile(a, 0.975))]
    return dict(p_boot=float(p), ci_trade_pts=q(tm), ci_trade_R=q(tR), ci_day_pts=q(bday))


def summary(d, years):
    n = d["n"].sum()
    s = dict(n_trades=int(n), days_traded=int((d["n"] > 0).sum()), oos_days=int(d["n"].size),
             trade_mean_pts=trade_mean(d), trade_mean_R=float(d["R"].sum() / n) if n else 0.0,
             trade_mean_usd=trade_mean(d) * 20, day_mean_pts=float(d["pts"].mean()),
             total_pts=float(d["pts"].sum()), cost_per_trade_pts=float(d["cost"].sum() / n) if n else 0.0,
             gross_trade_mean_pts=float((d["pts"].sum() + d["cost"].sum()) / n) if n else 0.0,
             win_rate=float(d["win"].sum() / n) if n else 0.0)
    by = {}
    for y in TEST_YEARS:
        mk = years == y
        sub = {q: v[mk] for q, v in d.items()}
        ny = sub["n"].sum()
        by[str(y)] = dict(n_trades=int(ny), trade_mean_pts=trade_mean(sub),
                          trade_mean_R=float(sub["R"].sum() / ny) if ny else 0.0, total_pts=float(sub["pts"].sum()))
    s["by_year"] = by
    s["years_positive"] = int(sum(by[str(y)]["trade_mean_pts"] > 0 and by[str(y)]["n_trades"] > 0 for y in TEST_YEARS))
    return s


def prior_pvalues():
    R = ROOT / "results"
    main, n1, v2 = (json.load(open(R / f)) for f in ("main_results.json", "n1_results.json", "v2_results.json"))
    st1 = json.load(open(ROOT / "e1" / "stage1_results.json"))
    p = {}
    for v in ("A1", "A2", "A3", "A4", "B-A", "B-B", "B-Bt", "B-E", "B-F"):
        p[v] = main["DEV"][v]["p_ctrl"]
        p["N1-" + v] = n1["DEV"][v]["p_ctrl"]
    for v in v2["DEV"]:
        p["V2:" + v] = v2["DEV"][v]["p_ctrl"]
    for a in ("A1", "A2"):
        p["E1-" + a] = norm_sf(st1["tests"][a]["z"])
    assert len(p) == 26, len(p)
    return p


def assert_dev_only(m):
    assert set(np.unique(m.split)) == {"DEV"}, "non-DEV sessions present"
    assert m.days.max() <= pd.Timestamp("2021-12-31") and m.days.min() >= pd.Timestamp("2017-04-02")


def timing_audit(m):
    d = m.d
    r = d[d.rth]
    out = {}
    for day in ("2019-01-15", "2019-07-15", "2020-03-06", "2020-03-09", "2020-11-02", "2020-11-04"):
        x = r[r.gday == day]
        if len(x):
            out[day] = dict(first_utc=str(x.time.iloc[0]), first_et=str(x.time_et.iloc[0]), last_et=str(x.time_et.iloc[-1]),
                            bars=int(len(x)))
    return out


# ---------------------------------------------------------------- main
def main():
    m = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    assert_dev_only(m)
    sidx, f, cal = build_sample(m)
    F = f.iloc[sidx].reset_index(drop=True)
    Y = outcomes(m, sidx, f)
    years = Y["year"].values
    obs, meta, acts = pipeline(Y, F, years)
    oos = np.isin(years, TEST_YEARS)
    oyears = years[oos]
    N_oos = int(oos.sum())
    rng = np.random.default_rng(SEED)
    bidx = rng.integers(0, N_oos, size=(B, N_oos))

    out = dict(calendar=cal, timing_audit=timing_audit(m), sample_by_year=pd.Series(years).value_counts().sort_index().to_dict(),
               folds=meta["folds"], candidates={}, baselines={})
    for c in CANDS:
        out["candidates"][c] = dict(summary(obs[c], oyears), **boot_stats(obs[c], bidx))
    out["baselines"]["NO-TRADE"] = dict(trade_mean_pts=0.0, day_mean_pts=0.0)
    out["baselines"]["BEST-TRAIN"] = dict(summary(obs["BEST-TRAIN"], oyears), **boot_stats(obs["BEST-TRAIN"], bidx))
    for c in CANDS:   # day-level difference vs best-in-training
        dd = obs[c]["pts"] - obs["BEST-TRAIN"]["pts"]
        bd = dd[bidx].mean(1)
        out["candidates"][c]["vs_best_train_day_pts"] = [float(dd.mean()), float(np.quantile(bd, 0.025)), float(np.quantile(bd, 0.975))]

    # descriptive: conditional expectancy by rv20 tercile (training thresholds), per strategy
    desc = {}
    for S in ("S1", "S2", "S3", "S4"):
        desc[S] = {}
        for t in range(3):
            pts = n = Rs = 0.0
            for ty, fm in zip(TEST_YEARS, meta["folds"]):
                te = np.flatnonzero(years == ty)
                x = F["rv20"].values[te]
                q = fm["rv20_q"]
                tt = np.where(x < q[0], 0, np.where(x < q[1], 1, 2))
                sel = te[tt == t]
                pts += Y[S + "_pts"].values[sel].sum(); n += Y[S + "_n"].values[sel].sum(); Rs += Y[S + "_R"].values[sel].sum()
            desc[S][["low", "mid", "high"][t]] = dict(n_trades=int(n), trade_mean_pts=pts / n if n else 0.0, trade_mean_R=Rs / n if n else 0.0)
    out["conditional_by_rv20_tercile"] = desc

    # placebos (spec §5)
    prng = np.random.default_rng(PLACEBO_SEED)
    N = len(F)
    offs = prng.integers(MIN_SHIFT, N - MIN_SHIFT + 1, size=N_PLACEBO)
    ph = {c: [] for c in ("H1", "H2", "H3", "H4", "P-CELL", "P-RIDGE")}
    for i, off in enumerate(offs):
        Fs = F.iloc[(np.arange(N) - off) % N].reset_index(drop=True)
        o, _, _ = pipeline(Y, Fs, years)
        for c in ph:
            ph[c].append(trade_mean(o[c]))
        if (i + 1) % 50 == 0:
            print("feature-shift placebo", i + 1, flush=True)
    for c, v in ph.items():
        v = np.array(v)
        obs_m = out["candidates"][c]["trade_mean_pts"]
        out["candidates"][c]["feature_shift"] = dict(p=float((1 + np.sum(v >= obs_m)) / (N_PLACEBO + 1)),
                                                     placebo_mean=float(v.mean()), placebo_q95=float(np.quantile(v, 0.95)))
    for c in ("P-CELL", "P-RIDGE"):
        v = []
        for r in range(N_PLACEBO):
            dd = []
            for te, a4, a10 in acts[c]:
                e = np.flatnonzero(Y["S4_elig"].values[te])
                a4s = a4.copy()
                if len(e) > 1:
                    a4s[e] = np.roll(a4[e], prng.integers(1, len(e)))
                a10s = np.roll(a10, prng.integers(1, len(te)))
                dd.append(evaluate(Y, te, a4s, a10s))
            v.append(trade_mean({q: np.concatenate([x[q] for x in dd]) for q in dd[0]}))
        v = np.array(v)
        obs_m = out["candidates"][c]["trade_mean_pts"]
        out["candidates"][c]["action_shift"] = dict(p=float((1 + np.sum(v >= obs_m)) / (N_PLACEBO + 1)),
                                                    placebo_mean=float(v.mean()), placebo_q95=float(np.quantile(v, 0.95)))

    # multiplicity over the research history (spec §6)
    pv = prior_pvalues()
    for c in CANDS:
        pv["EX1:" + c] = out["candidates"][c]["p_boot"]
    adj = holm(pv)
    out["holm_family_m"] = len(pv)
    out["prior_pvalues"] = {k: v for k, v in pv.items() if not k.startswith("EX1:")}
    for c in CANDS:
        out["candidates"][c]["holm_p"] = adj["EX1:" + c]

    # pass rule (spec §7)
    passed = []
    for c in CANDS:
        x = out["candidates"][c]
        why = []
        if not (x["trade_mean_pts"] >= MIN_PTS):
            why.append(f"net {x['trade_mean_pts']:+.2f} pts/trade < +{MIN_PTS}")
        if not (x["trade_mean_R"] >= MIN_R):
            why.append(f"net {x['trade_mean_R']:+.3f} R/trade < +{MIN_R}")
        if x["years_positive"] < 2:
            why.append(f"positive in {x['years_positive']}/3 years")
        if not (x["holm_p"] < 0.05):
            why.append(f"Holm p {x['holm_p']:.3g} >= 0.05")
        if c.startswith("H") or c.startswith("P"):
            if not (x["feature_shift"]["p"] < 0.05):
                why.append(f"feature-shift p {x['feature_shift']['p']:.3g} >= 0.05")
        if c.startswith("P") and not (x["action_shift"]["p"] < 0.05):
            why.append(f"action-shift p {x['action_shift']['p']:.3g} >= 0.05")
        x["pass"] = not why
        x["fail_reasons"] = why
        if not why:
            passed.append(c)
    if passed:
        surv = min(passed, key=lambda c: (out["candidates"][c]["holm_p"], -out["candidates"][c]["trade_mean_R"]))
        out["decision"] = dict(verdict="PROCEED", survivor=surv, passed=passed)
    else:
        out["decision"] = dict(verdict="STOP", survivor=None, passed=[])
    Y.to_csv(HERE / "ex1_daily_outcomes.csv", index=False)
    json.dump(out, open(HERE / "ex1_results.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    for c in CANDS:
        x = out["candidates"][c]
        print(f"{c:8s} n={x['n_trades']:4d} pts/tr={x['trade_mean_pts']:+.2f} R/tr={x['trade_mean_R']:+.3f} "
              f"day={x['day_mean_pts']:+.2f} p={x['p_boot']:.4f} holm={x['holm_p']:.3f} yrs+={x['years_positive']} "
              f"pass={x['pass']}")
    print(json.dumps(out["decision"]))


if __name__ == "__main__":
    main()
