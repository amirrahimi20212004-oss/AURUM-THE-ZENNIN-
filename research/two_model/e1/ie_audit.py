"""E1 information-efficiency audit (no billable calls, no outcomes, no threshold changes).

Uses: official per-piece get_cost quotes already obtained (final_missing_quotes.jsonl), CME DEV signals/windows,
the CME market object (causal regime features), and pilot FEATURE data (absorption indicators; no returns).
Assumption-based inputs are explicitly labelled: sigma_R (from published V2 base interval) and intra-session
outcome correlation rho (unmeasurable without outcomes; scanned as a grid).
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
sys.path.insert(0, str(HERE.parents[0] / "src"))
SEED = 20261108
SD_R = 0.0885 / 1.96 * math.sqrt(1234)          # ASSUMPTION (published V2 base dispersion)
RHOS = [0.0, 0.1, 0.3, 1.0]                       # ASSUMPTION grid for intra-session outcome correlation
P_A1, P_A1_LO, P_A1_HI = 0.069, 0.039, 0.120      # MEASURED in pilot (features only)
Z_A, Z_B = 1.95996, 0.84162                       # one-sided alpha 0.025 (A1 under Holm), 80% power


def mde(n_signals, n_sessions, p, rho):
    m = n_signals / n_sessions
    deff = 1 + (m - 1) * rho
    n1, n0 = p * n_signals / deff, (1 - p) * n_signals / deff
    return (Z_A + Z_B) * SD_R * math.sqrt(1 / max(n1, 1e-9) + 1 / max(n0, 1e-9))


def main():
    out = {}
    mc = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    w = pd.read_csv(HERE / "cme_dev_signal_windows.csv", parse_dates=["start", "end"])
    pieces = pd.read_csv(HERE / "final_missing_pieces.csv", parse_dates=["start", "end"])
    q = pd.DataFrame([json.loads(l) for l in open(HERE / "final_missing_quotes.jsonl") if l.strip()])
    q["start"] = pd.to_datetime(q.start, utc=True)
    pieces = pieces.merge(q[["s", "start", "cost", "bytes"]], on=["s", "start"], how="left")
    assert pieces.cost.notna().all()
    # ---------------- session frame (all pre-outcome attributes)
    S = w.groupby("s").agg(n_signals=("k", "size"), n_long=("dir", lambda x: int((x > 0).sum())),
                           n_short=("dir", lambda x: int((x < 0).sum())), first_k=("k", "min"))
    S["cost"] = pieces.groupby("s").cost.sum().reindex(S.index).fillna(0.0)    # 0 = fully held already
    S["bytes"] = pieces.groupby("s").bytes.sum().reindex(S.index).fillna(0)
    S["date"] = [mc.days[s] for s in S.index]
    S["year"] = [d.year for d in S.date]
    S["dow"] = [d.dayofweek for d in S.date]
    vol = mc.med20_range[S.index.values] / mc.O[S.index.values, 0]        # causal: prior-20-session median range / open
    S["vol"] = vol
    S["vol_t"] = pd.qcut(S.vol, 3, labels=["low", "mid", "high"]).astype(str)
    S["dir_major"] = np.where(S.n_long >= S.n_short, "L", "S")
    S["stratum"] = S.year.astype(str) + "-" + S.vol_t + "-" + S.dir_major
    out["population"] = dict(sessions=len(S), signals=int(S.n_signals.sum()), official_cost_usd=round(float(S.cost.sum()), 4),
                             sessions_already_fully_held=int((S.cost == 0).sum()),
                             cost_per_session_by_year=S.groupby("year").cost.mean().round(4).to_dict(),
                             strata=S.stratum.value_counts().sort_index().to_dict(),
                             long_share=float(S.n_long.sum() / S.n_signals.sum()))
    # ---------------- stratified random ordering (proportional allocation, seeded, outcome-free)
    rng = np.random.default_rng(SEED)
    S["u"] = rng.random(len(S))
    S["rank_in_stratum"] = S.groupby("stratum").u.rank(method="first")
    S["frac"] = S.rank_in_stratum / S.groupby("stratum").u.transform("size")    # interleave strata proportionally
    order = S.sort_values(["frac", "u"]).index.values
    S["order"] = pd.Series(np.arange(len(order)), index=order)
    S = S.sort_values("order")
    S["cum_cost"] = S.cost.cumsum()
    S.to_csv(HERE / "ie_session_order.csv")
    budgets = [10, 20, 30, float(S.cost.sum())]
    TOD = ["09:30-10:30", "10:30-12:00", "12:00-13:30", "13:30-15:00"]
    full_tod = pd.cut(w.k, [0, 60, 150, 240, 330], labels=TOD).value_counts(normalize=True).reindex(TOD)
    rows = []
    for b in budgets:
        sub = S[S.cum_cost <= b + 1e-9]
        ws = w[w.s.isin(sub.index)]
        tod = pd.cut(ws.k, [0, 60, 150, 240, 330], labels=TOD).value_counts(normalize=True).reindex(TOD)
        r = dict(budget=round(b, 2), official_cost=round(float(sub.cost.sum()), 4), sessions=len(sub), signals=int(sub.n_signals.sum()),
                 gb=round(sub.bytes.sum() / 1e9, 2), long_share=round(float(sub.n_long.sum() / max(1, sub.n_signals.sum())), 3),
                 year_mix=sub.year.value_counts(normalize=True).sort_index().round(3).to_dict(),
                 vol_mix=sub.vol_t.value_counts(normalize=True).round(3).to_dict(),
                 tod_max_abs_dev_vs_full=round(float((tod - full_tod).abs().max()), 3),
                 expected_absorbed_A1=round(P_A1 * sub.n_signals.sum(), 1))
        for rho in RHOS:
            r[f"MDE_A1_rho{rho}"] = round(mde(sub.n_signals.sum(), len(sub), P_A1, rho), 3)
        r["MDE_A1_rho0.3_lowprev"] = round(mde(sub.n_signals.sum(), len(sub), P_A1_LO, 0.3), 3)
        rows.append(r)
    out["subsets"] = rows
    # ---------------- MEASURED in pilot: clustering of the absorption indicator within sessions (features only)
    E = pd.read_csv(HERE / "zero_cost_episodes.csv"); F = pd.read_csv(HERE / "pilot_features_v12fixed_v13candidate.csv")
    X = F.merge(E[["s", "k", "ep_ratio"]], on=["s", "k"], how="left")
    X["A1"] = (X.ep_ratio >= 5) & (X.LASTMIN >= 0)
    g = X.groupby("s").A1
    k_ = g.size(); mbar = k_.mean()
    # one-way ANOVA ICC estimator for a binary indicator
    msb = (k_ * (g.mean() - X.A1.mean()) ** 2).sum() / (len(k_) - 1)
    msw = (k_ * g.mean() * (1 - g.mean())).sum() / (len(X) - len(k_))
    n0 = (len(X) - (k_ ** 2).sum() / len(X)) / (len(k_) - 1)
    icc = (msb - msw) / (msb + (n0 - 1) * msw)
    out["pilot_measured"] = dict(signals=len(X), sessions=int(len(k_)), signals_per_session=round(float(mbar), 2),
                                 A1_prevalence=round(float(X.A1.mean()), 3), A1_icc_within_session=round(float(icc), 3),
                                 sessions_with_any_A1=round(float((g.sum() > 0).mean()), 3),
                                 note="ICC of the absorption INDICATOR (a feature). Outcome ICC is not measurable without outcomes.")
    # ---------------- economic translation of the MDE (uses the published L1 random-entry ladder; no E1 outcomes)
    l1 = json.load(open(HERE.parents[0] / "results" / "p2_results.json"))["L1_ladder"]["model_b_v2_bracket"]
    p0, gm = l1["p_plus1R_first"], l1["gross_mean_r"]
    e_win = (gm + (1 - p0)) / p0                      # E[R | +1R first], implied
    slope = e_win + 1                                 # dMean/dP(+1R first)
    out["economic_translation"] = dict(random_entry_p_plus1R_first=round(p0, 4), implied_E_R_given_plus1R_first=round(e_win, 3),
                                       dmean_dp=round(slope, 3),
                                       **{f"P(+1R first) needed for +{d}R": round(p0 + d / slope, 3) for d in (0.1, 0.2, 0.35, 0.5, 0.71)},
                                       **{f"points per trade for +{d}R": round(12.5 * d, 2) for d in (0.1, 0.35, 0.71)})
    # ---------------- sequential designs: Monte Carlo of the Brownian-motion z process (assumption-based OCs)
    full_cost = float(S.cost.sum())
    sims = 200_000
    rng2 = np.random.default_rng(7)
    base_info = None
    designs = {}

    def obf_bounds(info, alpha=0.025, n=1_000_000):
        """Calibrate c so that P(any Z_j >= c/sqrt(t_j)) = alpha under H0 (efficacy only = non-binding futility)."""
        r = np.random.default_rng(11)
        t = np.array(info); dt = np.diff(np.r_[0, t])
        Z = np.cumsum(r.standard_normal((n, len(t))) * np.sqrt(dt), axis=1) / np.sqrt(t)
        lo, hi = 1.5, 3.5
        for _ in range(40):
            c = (lo + hi) / 2
            a = (Z >= c / np.sqrt(t)).any(axis=1).mean()
            lo, hi = (c, hi) if a > alpha else (lo, c)
        return [float(hi / math.sqrt(x)) for x in t]
    # information proportional to signals (cost order ~ signals); stage costs from the stratified order
    for name, fracs, bounds, fut in (
        ("single-stage full", [1.0], [1.95996], [None]),
        ("2-stage 50/50, OBF, futility z1<0", [0.5, 1.0], [2.79651, 1.97743], [0.0, None]),
        ("2-stage 50/50, OBF, futility z1<0.5", [0.5, 1.0], [2.79651, 1.97743], [0.5, None]),
        ("3-stage 20/50/100, OBF, futility z<0", [0.2, 0.5, 1.0], [4.87688, 2.77894, 1.96262], [0.0, 0.0, None])):
        ccut = [float(S.cost[S.cum_cost <= f * full_cost + 1e-9].sum()) for f in fracs]
        # information fraction by signals at each look
        info = [float(S.n_signals[S.cum_cost <= f * full_cost + 1e-9].sum()) / S.n_signals.sum() for f in fracs]
        bounds = obf_bounds(info) if len(info) > 1 else [1.95996]
        res = {}
        for label, drift in (("H0", 0.0), ("H1 (effect = full-data MDE at 80%)", Z_A + Z_B)):
            inc = rng2.standard_normal((sims, len(info)))
            t = np.array(info)
            dt = np.diff(np.r_[0, t])
            B = np.cumsum(inc * np.sqrt(dt) + drift * dt, axis=1)
            Z = B / np.sqrt(t)
            stop_stage = np.full(sims, len(info) - 1)
            reject = np.zeros(sims, bool)
            alive = np.ones(sims, bool)
            for j in range(len(info)):
                eff = alive & (Z[:, j] >= bounds[j])
                reject |= eff
                stop = eff.copy()
                if fut[j] is not None:
                    stop |= alive & (Z[:, j] < fut[j])
                stop_stage[alive & stop] = j
                alive &= ~stop
            cost = np.array(ccut)[stop_stage]
            # non-binding check: efficacy-only rejection ignoring futility
            nb = np.zeros(sims, bool)
            for j in range(len(info)):
                nb |= Z[:, j] >= bounds[j]
            res[label] = dict(reject_rate=round(float(reject.mean()), 4), reject_rate_if_futility_ignored=round(float(nb.mean()), 4),
                              expected_cost=round(float(cost.mean()), 2))
        designs[name] = dict(efficacy_bounds=[round(b, 3) for b in bounds], stage_costs=[round(c, 2) for c in ccut], info_fractions=[round(x, 3) for x in info], **res)
    out["sequential"] = dict(note="OCs assume normal z with independent increments (session clustering preserves this when stages are session-disjoint); "
                                  "futility is non-binding so the efficacy boundaries keep alpha <= 0.025 even if futility is overridden.",
                             designs=designs)
    json.dump(out, open(HERE / "ie_audit.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
