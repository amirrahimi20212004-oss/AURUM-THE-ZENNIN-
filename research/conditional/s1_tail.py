"""S1 exceptional-winner investigation (S1_TAIL_INVESTIGATION_DESIGN.md + S1_TAIL_AMENDMENT_1.md). Frozen before the run.

  python s1_tail.py        # requires APPROVAL_S1TAIL.json; writes out/s1_tail_results.json

Exploratory and descriptive only (development data 2017-2021). Never proposes an S1 filter as a strategy.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cee import environment as E, evaluate as EV, guard, store as ST  # noqa: E402

TM = guard.ROOT / "research/two_model"
TICK, COMM = 0.25, 4.50 / 20.0
BASE_COST = COMM + 2 * TICK                       # EX1 cost model for a 10:00 market entry and a time exit
K10, K_EXIT = 29, 385                              # close of the 09:59 bar = 10:00 price; open of the 15:55 bar
MKT_MIN = K_EXIT - K10 - 1 + 1                    # 356 minutes, 10:00 -> 15:55
NN_FEATURES = ["eff30", "or_drive", "or_width", "relvol30", "gap", "on_range", "open_vs_va", "ret_asia", "ret_europe",
               "rv20", "rv20_pct", "vol_exp", "prev_range_rel", "ret_prev", "ret5", "ret20", "dd252",
               "release_0830", "fomc_day", "opex_week", "month_end2"]
BOOL = {"release_0830", "fomc_day", "opex_week", "month_end2"}
MAG_FEATURES = {"rv20_pct": None, "vol_exp": None, "eff30": None, "or_drive": "abs", "or_width": None, "relvol30": None,
                "gap": "abs", "ret_europe": "abs", "release_0830": None, "opex_week": None}
DIR_FEATURES = ["or_drive", "gap", "ret_europe", "ret_prev"]
K, EXCL, N_RAND, SEED = 20, 3, 1000, 17
LARGE = (1.5, 2.0, 2.5)                           # 2.0 primary; 1.5 / 2.5 prespecified neighbours


# ---------------------------------------------------------------- panel of eligible mornings
def build_panel():
    m = guard.cme_market_dev()
    env = E.build()
    Y = guard.read_csv(TM / "regime/ex1_daily_outcomes.csv", date_col="date", usecols=["date"])
    t = ST.ex1_trades()
    t1 = t[t.variant == "S1"].set_index("session_date")
    E.attach(t[t.variant == "S1"], env, [f for f in NN_FEATURES])           # every feature known before S1 entry
    idx = pd.Index([str(d.date()) for d in m.days])
    rows = []
    for d in Y.date.astype(str):
        s = idx.get_loc(d)
        rv = float(env.at[d, "rv20"])
        p10, popen, pex = m.C[s, K10], m.O[s, 0], m.O[s, K_EXIT]
        exp_m = p10 * rv * math.sqrt(MKT_MIN)
        r = dict(session_date=d, year=int(d[:4]), p_open=popen, p10=p10, p_exit=pex, mkt_move=pex - p10,
                 exp_move_mkt=exp_m, smove=(pex - p10) / exp_m,
                 day_range_scaled=(m.H[s].max() - m.L[s].min()) / (popen * rv * math.sqrt(390)))     # hindsight
        if d in t1.index:
            x = t1.loc[d]
            exp_t = x.entry_px * rv * math.sqrt(max(K_EXIT - x.entry_min, 1))
            seg_lo, seg_hi = m.L[s, int(x.entry_min):int(x.exit_min) + 1], m.H[s, int(x.entry_min):int(x.exit_min) + 1]
            mae = (seg_lo.min() - x.entry_px) if x.direction > 0 else (x.entry_px - seg_hi.max())       # hindsight
            r.update(traded=True, net=x.net_pts, gross=x.gross_pts, direction=int(x.direction), entry_min=int(x.entry_min),
                     entry_px=x.entry_px, exit_reason=x.exit_reason, snet=x.net_pts / exp_t, mae_pts=float(mae))
        else:
            r.update(traded=False)
        rows.append(r)
    P = pd.DataFrame(rows).set_index("session_date")
    P = P.join(env[NN_FEATURES + ["vol_state"]])
    top10 = P[P.traded].net.nlargest(10).index
    P["group"] = np.where(~P.traded, "no_trade", np.where(P.index.isin(top10), "exceptional_winner",
                                                         np.where(P.net > 0, "ordinary_winner", "loser")))
    return P


# ---------------------------------------------------------------- causal standardisation and neighbours
def causal_z(P: pd.DataFrame) -> pd.DataFrame:
    Z = pd.DataFrame(index=P.index)
    for f in NN_FEATURES:
        x = P[f].astype(float)
        if f in BOOL:
            Z[f] = x
            continue
        mu = x.shift(1).rolling(252, min_periods=126).mean()
        sd = x.shift(1).rolling(252, min_periods=126).std()
        Z[f] = (x - mu) / sd
    return Z


def neighbour_table(Z: pd.DataFrame, k: int = K, metric: str = "mahalanobis") -> dict:
    """{anchor date: [k neighbour dates]} over sessions with complete features, excluding +-EXCL sessions."""
    ok = Z.dropna()
    X = ok.values
    if metric == "rank":
        X = ok.rank(pct=True).values
        D = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).sum(-1))
    else:
        VI = np.linalg.pinv(np.cov(X, rowvar=False))
        diff = X[:, None, :] - X[None, :, :]
        D = np.sqrt(np.maximum(np.einsum("ijk,kl,ijl->ij", diff, VI, diff), 0))
    pos = Z.index.get_indexer(ok.index)
    out = {}
    for i, a in enumerate(ok.index):
        bad = np.abs(pos - pos[i]) <= EXCL
        d = np.where(bad, np.inf, D[i])
        out[a] = list(ok.index[np.argsort(d)[:k]])
    return out


def neighbour_stats(P, NB, anchors, outcome="snet", tail=2.0):
    """Mean over anchors of the neighbours' mean outcome (traded neighbours only) and tail rate; anchors excluded."""
    means, tails, shares = [], [], []
    for a in anchors:
        nb = [n for n in NB.get(a, []) if n != a]
        x = P.loc[nb]
        tr = x[x.traded]
        shares.append(len(tr) / max(len(x), 1))
        if len(tr):
            means.append(tr[outcome].mean())
            tails.append((tr[outcome] >= tail).mean())
    return dict(mean=float(np.mean(means)), tail_rate=float(np.mean(tails)), traded_share=float(np.mean(shares)))


def strata_of(P):
    """Amendment 3: year x vol_state (M-R1 definition), the matching variable for stratified random anchors."""
    return P.year.astype(str) + "-" + P.vol_state.astype(str)


def anchor_test(P, NB, anchors, outcome="snet", tail=2.0, n_rand=N_RAND, seed=SEED, stratified=True):
    """Anchors' neighbours vs random anchors' neighbours: rank p for mean and tail rate.
    stratified=True (Amendment 3, primary): each random anchor is drawn from the S1 trades in the SAME year x vol_state
    stratum as the anchor it replaces (the anchors themselves excluded), so the null keeps the anchors' clustering in
    time and volatility. stratified=False reproduces the original design's unstratified null (sensitivity)."""
    pool = [a for a in P[P.traded].index if a in NB]
    obs = neighbour_stats(P, NB, anchors, outcome, tail)
    rng = np.random.default_rng(seed)
    if stratified:
        st = strata_of(P)
        pools = {a: [x for x in pool if st[x] == st[a] and x not in anchors] for a in anchors}
        pools = {a: (v if v else [x for x in pool if x not in anchors]) for a, v in pools.items()}
        draw = lambda: [rng.choice(pools[a]) for a in anchors]
    else:
        draw = lambda: list(rng.choice(pool, len(anchors), replace=False))
    R = [neighbour_stats(P, NB, draw(), outcome, tail) for _ in range(n_rand)]
    rm, rt = np.array([r["mean"] for r in R]), np.array([r["tail_rate"] for r in R])
    return dict(observed=obs, random_mean_q=[float(np.quantile(rm, q)) for q in (.025, .5, .975)],
                random_tail_q=[float(np.quantile(rt, q)) for q in (.025, .5, .975)],
                p_mean=float((1 + (rm >= obs["mean"]).sum()) / (n_rand + 1)),
                p_tail=float((1 + (rt >= obs["tail_rate"]).sum()) / (n_rand + 1)))


# ---------------------------------------------------------------- predictability of moves (independent of S1)
def shift_spearman(x: pd.Series, y: pd.Series, min_shift=20):
    ok = x.notna() & y.notna()
    xv, yv = x[ok].values.astype(float), y[ok].values.astype(float)
    rho = spearmanr(xv, yv).statistic
    n = len(xv)
    null = np.array([spearmanr(xv, np.roll(yv, k)).statistic for k in range(min_shift, n - min_shift, 3)])
    return dict(n=int(n), rho=float(rho), p_shift=float((1 + (np.abs(null) >= abs(rho)).sum()) / (len(null) + 1)))


def predictability(P):
    mag, dirn = {}, {}
    for f, tr in MAG_FEATURES.items():
        x = P[f].astype(float)
        mag[f] = shift_spearman(x.abs() if tr == "abs" else x, P.smove.abs())
    for f in DIR_FEATURES:
        dirn[f] = shift_spearman(P[f].astype(float), P.smove)
    hm, hd = EV.holm({f: v["p_shift"] for f, v in mag.items()}), EV.holm({f: v["p_shift"] for f, v in dirn.items()})
    for f in mag:
        mag[f]["holm"] = hm[f]
    for f in dirn:
        dirn[f]["holm"] = hd[f]
    ok = P.rv20.notna()
    check = np.polyfit(np.log(P.exp_move_mkt[ok]), np.log(P.mkt_move[ok].abs() + 0.25), 1)[0]
    return dict(magnitude=mag, direction=dirn, scaling_check_slope_log_absmove_on_log_expected=float(check))


# ---------------------------------------------------------------- S1 decomposition and baseline policies
def baselines(P, n_rand=N_RAND, seed=SEED):
    mv = P.mkt_move.values
    exp_m = P.exp_move_mkt.values
    d1 = np.sign(P.p10 - P.p_open).values
    pol = {"B0_no_trade": np.zeros(len(P)), "B1_opening_drive": d1 * mv - BASE_COST * (d1 != 0),
           "B4_long_only": mv - BASE_COST, "B3_oracle_NOT_TRADEABLE": np.abs(mv) - BASE_COST}
    out = {}
    large = np.abs(P.smove.values) >= 2.0
    for k, x in pol.items():
        out[k] = dict(mean_net=float(x.mean()), total=float(x.sum()), tail_raw=float((x >= 150).mean()),
                      tail_scaled=float((x / exp_m >= 2).mean()), mean_net_large_move=float(x[large].mean()),
                      mean_net_other=float(x[~large].mean()))
    rng = np.random.default_rng(seed)
    rd = rng.choice([-1, 1], (n_rand, len(P)))
    rn = rd * mv - BASE_COST
    out["B2_random_direction"] = dict(mean_net_q=[float(np.quantile(rn.mean(1), q)) for q in (.025, .5, .975)],
                                      mean_net_large_move_q=[float(np.quantile(rn[:, large].mean(1), q)) for q in (.025, .5, .975)])
    s1 = P.net.fillna(0).values
    out["S1"] = dict(mean_net_per_morning=float(s1.mean()), mean_net_per_trade=float(P.net.mean()), total=float(s1.sum()),
                     tail_raw=float((P.net >= 150).mean()), tail_scaled=float((P.snet >= 2).mean()),
                     mean_net_large_move=float(s1[large].mean()), mean_net_other=float(s1[~large].mean()))
    return out


def decomposition(P):
    out = {}
    for thr in LARGE:
        L = P.smove.abs() >= thr
        T = P[L & P.traded]
        agree = (np.sign(T.direction) == np.sign(T.smove))
        out[str(thr)] = dict(
            large_mornings=int(L.sum()), share_of_mornings=float(L.mean()), s1_traded=int(len(T)),
            s1_direction_matches_move=float(agree.mean()) if len(T) else None,
            capture_gross_over_absmove=float((T.gross / T.mkt_move.abs()).median()) if len(T) else None,
            s1_net_total_large=float(P.net[L].fillna(0).sum()), s1_net_total_other=float(P.net[~L].fillna(0).sum()),
            s1_mean_net_large=float(T.net.mean()) if len(T) else None, s1_mean_net_other=float(P[~L & P.traded].net.mean()),
            large_by_year={int(y): int(v) for y, v in L.groupby(P.year).sum().items()},
            exceptional_on_large=int((P.group[L] == "exceptional_winner").sum()))
    return out


# ---------------------------------------------------------------- four-group environment comparison
def groups_compare(P, B=2000, seed=SEED):
    rng = np.random.default_rng(seed)
    g = P.group.values
    yr = P.year.values
    perms = []
    for _ in range(B):
        x = g.copy()
        for y in np.unique(yr):
            ix = np.flatnonzero(yr == y)
            x[ix] = rng.permutation(x[ix])
        perms.append(x)
    perms = np.array(perms)
    out, p = {}, {}
    for f in NN_FEATURES:
        x = P[f].astype(float).values
        sd = np.nanstd(x)
        row = {G: dict(n=int((g == G).sum()), mean=float(np.nanmean(x[g == G])) if (g == G).any() else None,
                       smd_vs_all=float((np.nanmean(x[g == G]) - np.nanmean(x)) / sd) if (g == G).any() and sd else None)
               for G in ("exceptional_winner", "ordinary_winner", "loser", "no_trade")}
        obs = abs(row["exceptional_winner"]["smd_vs_all"] or 0)
        null = np.array([abs((np.nanmean(x[pp == "exceptional_winner"]) - np.nanmean(x)) / sd) for pp in perms])
        pv = float((1 + (null >= obs).sum()) / (B + 1))
        row["p_exceptional_vs_all"] = pv
        p[f] = pv
        out[f] = row
    h = EV.holm(p)
    for f in out:
        out[f]["holm"] = h[f]
    return out


# ---------------------------------------------------------------- anatomy of the ten days
def anatomy(P, NB):
    pct = lambda f, v: float((P[f].astype(float) <= v).mean())
    rows = []
    for d in P[P.group == "exceptional_winner"].sort_values("net", ascending=False).index:
        r = P.loc[d]
        twin = next((n for n in NB.get(d, []) if P.at[n, "traded"] and P.at[n, "net"] <= 0), None)
        rows.append(dict(
            session=d, net=float(r.net), pre_entry={f: dict(value=float(r[f]), percentile=pct(f, r[f])) for f in NN_FEATURES},
            hindsight=dict(scaled_market_move=float(r.smove), day_range_scaled=float(r.day_range_scaled), entry_time_min_after_0930=int(r.entry_min),
                           mae_pts=float(r.mae_pts), direction=int(r.direction), exit_reason=r.exit_reason),
            losing_twin=None if twin is None else dict(session=twin, net=float(P.at[twin, "net"]),
                                                      scaled_market_move=float(P.at[twin, "smove"]),
                                                      pre_entry={f: float(P.at[twin, f]) for f in NN_FEATURES})))
    return rows


def run():
    p = HERE / "APPROVAL_S1TAIL.json"
    if not p.exists():
        raise SystemExit("REFUSED: APPROVAL_S1TAIL.json not present")
    P = build_panel()
    Z = causal_z(P)
    NB = neighbour_table(Z)
    win = list(P[P.group == "exceptional_winner"].index)
    losers10 = list(P[P.traded].net.nsmallest(10).index)
    med = P[P.traded].net.sort_values()
    mid = list(med.index[len(med) // 2 - 5: len(med) // 2 + 5])
    prim = anchor_test(P, NB, win)
    hp = EV.holm({"mean": prim["p_mean"], "tail": prim["p_tail"]})
    res = dict(
        groups={k: int(v) for k, v in P.group.value_counts().items()},
        primary=dict(test=prim, holm=hp),
        controls={"largest_losers": anchor_test(P, NB, losers10), "median_trades": anchor_test(P, NB, mid)},
        raw_outcome_version=anchor_test(P, NB, win, outcome="net", tail=150.0),
        sensitivity={"k10": anchor_test(P, neighbour_table(Z, 10), win), "k40": anchor_test(P, neighbour_table(Z, 40), win),
                     "rank_euclidean": anchor_test(P, neighbour_table(Z, K, "rank"), win),
                     "unstratified_null_original_design": anchor_test(P, NB, win, stratified=False)},
        regime=dict(
            neighbour_outcomes_by_period={per: neighbour_stats(P.assign(traded=P.traded & sel), NB, win)
                                          for per, sel in (("2017_2019", P.year <= 2019), ("2020_2021", P.year >= 2020))},
            anchors_2020_2021=anchor_test(P, NB, [a for a in win if a >= "2020"]),
            anchor_2018_only=neighbour_stats(P, NB, [a for a in win if a < "2020"]),
            neighbour_year_mix=pd.Series([n[:4] for a in win for n in NB.get(a, [])]).value_counts().sort_index().to_dict()),
        four_groups=groups_compare(P), predictability=predictability(P), decomposition=decomposition(P),
        baselines=baselines(P), anatomy=anatomy(P, NB),
        notes="Exploratory and descriptive; development data; nothing here is a validated predictive condition.")
    (HERE / "out").mkdir(exist_ok=True)
    json.dump(res, open(HERE / "out/s1_tail_results.json", "w"), indent=1, default=float)
    P.reset_index().to_csv(HERE / "out/s1_tail_panel.csv", index=False)


if __name__ == "__main__":
    run()
