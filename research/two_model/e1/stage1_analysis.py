"""E1 Stage-1 analysis — FROZEN before any Stage-1 data or outcome (see E1_STAGE1_FROZEN_ANALYSIS.md).

Order (each step completes before the next starts):
  1. data integrity / ordering / completeness  (no outcomes)
  2. prevalence rule on features               (no outcomes)
  3. CME baseline outcomes (BV2-VA-4R, signal level; sequenced trades report-only)
  4. interim statistics for the tested hypotheses; decision per frozen boundaries
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "src"))
from absorption import features  # noqa: E402
from engine import BASE, sequence, simulate_b2  # noqa: E402
from zero_cost_diag import episodes  # noqa: E402

RAW = Path("/home/user/aurum_data/databento/mbp-1")
BOUNDS = {"look1": 5.041, "look2": 3.191, "look3": 2.254}       # one-sided alpha 0.0125 each (Bonferroni over A1, A2)
B_BOOT, SEED = 10_000, 1
MIN_ABSORBED = 10


def to_df(a):
    return pd.DataFrame({"ts_event": a["ts_event"].astype("int64"), "ts_recv": a["ts_recv"].astype("int64"),
                         "action": a["action"].astype("U1"), "side": a["side"].astype("U1"),
                         "price": a["price"].astype("int64") / 1e9, "size": a["size"].astype("int64"),
                         "bid_px_00": a["bid_px_00"].astype("int64") / 1e9, "ask_px_00": a["ask_px_00"].astype("int64") / 1e9,
                         "bid_sz_00": a["bid_sz_00"].astype("int64"), "ask_sz_00": a["ask_sz_00"].astype("int64")})


def file_index():
    held = pd.read_csv(HERE / "held_pilot_windows_verified.csv", parse_dates=["start", "end"])
    new = pd.read_csv(HERE / "e1_stage1_pieces.csv", parse_dates=["start", "end"])
    new["file"] = [f"NQ_mbp-1_{s}_{pd.Timestamp(a).strftime('%Y%m%dT%H%M')}.dbn.zst" for s, a in zip(new.s, new.start)]
    idx = pd.concat([held[["file", "start", "end"]].assign(src="held"), new[["file", "start", "end"]].assign(src="stage1")])
    idx["a"] = [pd.Timestamp(x).value for x in idx.start]; idx["b"] = [pd.Timestamp(x).value for x in idx.end]
    return idx.sort_values("a").reset_index(drop=True)


def window_records(idx, a, b, cache):
    fs = idx[(idx.a < b) & (idx.b > a)]
    parts = []
    for f in fs.file:
        if f not in cache:
            cache[f] = to_df(db.DBNStore.from_file(str(RAW / f)).to_ndarray())
        parts.append(cache[f])
    if not parts:
        return None, 0
    d = pd.concat(parts).sort_values(["ts_recv"], kind="stable")
    d = d[(d.ts_recv >= a) & (d.ts_recv < b)]
    # completeness: covering files must tile [a, b) without gaps
    cur = a
    for s_, e_ in sorted(zip(fs.a, fs.b)):
        if s_ > cur:
            return d, 1
        cur = max(cur, e_)
    return d, int(cur < b)


def boot_diff(r, flag, sess, rng):
    days, inv = np.unique(sess, return_inverse=True)
    sw1 = np.bincount(inv, weights=r * flag); c1 = np.bincount(inv, weights=flag)
    sw0 = np.bincount(inv, weights=r * (1 - flag)); c0 = np.bincount(inv, weights=1 - flag)
    pick = rng.integers(0, len(days), size=(B_BOOT, len(days)))
    m1 = sw1[pick].sum(1) / np.maximum(c1[pick].sum(1), 1e-12)
    m0 = sw0[pick].sum(1) / np.maximum(c0[pick].sum(1), 1e-12)
    ok = c1[pick].sum(1) > 0
    return (m1 - m0)[ok]


def main():
    out = {"frozen_bounds": BOUNDS, "look": 1}
    mc = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    order = pd.read_csv(HERE / "ie_session_order.csv", index_col=0)
    full = order.cost.sum()
    st1 = set(order[order.cum_cost <= 0.2 * full + 1e-9].index.astype(int))
    w = pd.read_csv(HERE / "cme_dev_signal_windows.csv", parse_dates=["start", "end"])
    w = w[w.s.isin(st1)].copy()
    # two-sided bars excluded (v1.3.1)
    F = mc.F
    vah, val = mc.prior(mc.vp["vah"]), mc.prior(mc.vp["val"])
    two = set()
    for s, k in zip(w.s, w.k):
        q = k // 5 - 1
        if (F["low"][s, q] < val[s] and val[s] <= F["close"][s, q] <= vah[s]) and (F["high"][s, q] > vah[s] and val[s] <= F["close"][s, q] <= vah[s]):
            two.add((s, k))
    w = w[[(s, k) not in two for s, k in zip(w.s, w.k)]].reset_index(drop=True)
    # ---------- 1. integrity / ordering / completeness
    idx = file_index()
    new = idx[idx.src == "stage1"]
    integ = dict(stage1_files_expected=len(new), stage1_files_present=int(sum((RAW / f).exists() for f in new.file)))
    if integ["stage1_files_present"] != integ["stage1_files_expected"]:
        out["integrity"] = integ; out["decision"] = "BLOCKED: missing files"
        json.dump(out, open(HERE / "stage1_results.json", "w"), indent=1, default=str); print(out); return
    bad_bounds, trade_n, pre_ok, unsorted = 0, 0, 0, 0
    for f, a, b in zip(new.file, new.a, new.b):
        x = db.DBNStore.from_file(str(RAW / f)).to_ndarray()
        tr = x["ts_recv"].astype("int64")
        bad_bounds += int(len(x) and (tr.min() < a or tr.max() >= b)); unsorted += int(not np.all(np.diff(tr) >= 0))
        isT = x["action"] == b"T"
        prev = np.maximum.accumulate(np.where(~isT, np.arange(len(x)), -1))[isT]
        ok = prev >= 0
        ti = np.flatnonzero(isT)[ok]; pv = prev[ok]
        pre_ok += int(((x["bid_px_00"][ti] == x["bid_px_00"][pv]) & (x["ask_px_00"][ti] == x["ask_px_00"][pv]) &
                       (x["bid_sz_00"][ti] == x["bid_sz_00"][pv]) & (x["ask_sz_00"][ti] == x["ask_sz_00"][pv])).sum())
        trade_n += int(ok.sum())
    integ.update(files_with_recv_outside_request=bad_bounds, files_not_sorted_by_recv=unsorted,
                 trades_checked=trade_n, prebbo_matches_prior_book_share=pre_ok / max(1, trade_n))
    # ---------- 2. features + prevalence rule (no outcomes)
    cache, rows, gaps = {}, [], 0
    for r in w.itertuples():
        a, b = r.start.value, r.end.value
        d, g = window_records(idx, a, b, cache)
        gaps += g
        if d is None or d.empty:
            rows.append(dict(s=r.s, k=r.k, dir=r.dir, n_trades=0, RR=0.0, LASTMIN=0.0)); continue
        fv = features(d, r.level, r.dir, a, b, clock="ts_recv")
        W = pd.DataFrame({"ts": d.ts_recv.values, "act": d.action.values, "side": d.side.values, "px": d.price.values, "sz": d["size"].values,
                          "bpx": d.bid_px_00.values, "apx": d.ask_px_00.values, "bsz": d.bid_sz_00.values, "asz": d.ask_sz_00.values})
        ep = episodes(W, r.level, r.dir, r.s, r.k)
        rows.append(dict(s=r.s, k=r.k, dir=r.dir, n_trades=fv["n_trades"], LASTMIN=fv["LASTMIN"],
                         RR=float(ep[0]["ep_ratio"]) if ep else 0.0))
        if len(cache) > 60:
            cache.clear()
    X = pd.DataFrame(rows)
    X["A1"] = (X.RR >= 5) & (X.LASTMIN >= 0)
    X["A2"] = (X.RR >= 2) & (X.LASTMIN >= 0)
    integ.update(signal_windows=len(X), windows_with_coverage_gap=gaps, windows_without_trades=int((X.n_trades == 0).sum()),
                 two_sided_excluded=len(two))
    out["integrity"] = integ
    prev = dict(A1=float(X.A1.mean()), A2=float(X.A2.mean()))
    tested = [h for h in ("A1", "A2") if not (h == "A1" and not (0.05 <= prev["A1"] <= 0.95))]
    out["prevalence"] = dict(**prev, rule="A1 not tested if prevalence <5% or >95%", tested=tested)
    X.to_csv(HERE / "stage1_features.csv", index=False)
    # ---------- 3. outcomes (first outcome computation): BV2-VA-4R, base costs, pessimistic, signal level
    o = simulate_b2(mc, X.s.values, X.k.values, X.dir.values, c=BASE)
    X["R"] = o["r"]
    seq = sequence(mc, X[["s", "k", "dir"]].sort_values(["s", "k"]).reset_index(drop=True), simulate_b2, 3, c=BASE)
    out["baseline"] = dict(signals=len(X), sessions=int(X.s.nunique()), mean_R_all_signals=float(X.R.mean()),
                           sequenced_trades=len(seq), mean_R_sequenced=float(seq.r.mean()))
    # ---------- 4. interim statistics and decision
    rng = np.random.default_rng(SEED)
    res = {}
    for h in ("A1", "A2"):
        f = X[h].values.astype(float)
        n1 = int(f.sum())
        entry = dict(tested=h in tested, n_absorbed=n1, n_other=int(len(f) - n1), sessions_with_absorbed=int(X.s[X[h]].nunique()),
                     mean_R_absorbed=float(X.R[X[h]].mean()) if n1 else None, mean_R_other=float(X.R[~X[h]].mean()))
        if n1 >= MIN_ABSORBED:
            diff = entry["mean_R_absorbed"] - entry["mean_R_other"]
            bd = boot_diff(X.R.values, f, X.s.values, rng)
            se = float(bd.std(ddof=1))
            entry.update(diff=diff, se_session_bootstrap=se, z=diff / se, ci95=[float(np.quantile(bd, 0.025)), float(np.quantile(bd, 0.975))])
        else:
            entry.update(diff=None, z=None, note=f"fewer than {MIN_ABSORBED} absorbed signals: counts as z < 0 for futility")
        res[h] = entry
    out["tests"] = res
    zs = [res[h]["z"] if res[h]["z"] is not None else -np.inf for h in tested]
    eff = [h for h in tested if res[h]["z"] is not None and res[h]["z"] >= BOUNDS["look1"] and res[h]["mean_R_absorbed"] > 0]
    if eff:
        decision = f"EFFICACY BOUNDARY CROSSED at look 1 for {eff} (still requires G2/G3 per plan)"
    elif max(zs) < 0:
        decision = "STOP (futility: max tested z < 0 at look 1)"
    else:
        decision = "CONTINUE (no boundary crossed; max tested z >= 0)"
    out["decision"] = decision
    json.dump(out, open(HERE / "stage1_results.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
