"""Experiments E1-E20 (see 13_MONTE_CARLO_RESULTS.md). Deterministic seeds; results in results/eXX_*.json.

    python run_experiments.py --only E1,E2       # subset
    python run_experiments.py                    # everything (tens of minutes on 4 cores)
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from pcae import experiments as X
from pcae.engine import simulate, summarise
from pcae.models import PayoutPolicy, PayoutRules, Product, RiskPolicy, Scenario, Stage
from pcae.products import all_products

HERE = Path(__file__).resolve().parent


def load():
    prods, refused = all_products()
    syn = X.synthetic_models()
    emp = X.empirical_models()
    return prods, refused, syn, emp


def std_risk(p: Product) -> float:
    """Standard policy: 8 losing trades exhaust the first stage's allowance (12.5% of it per trade)."""
    return X.k_risk(p, 8)


def flags(p, tm, rp):
    ok_c, why_c = X.compliant(p, rp)
    ok_f, why_f = X.feasible(p, rp.eval_risk, tm)
    return {"compliant": ok_c, "compliance_note": why_c, "feasible": ok_f, "feasibility_note": why_f}


def e1_e2(prods, syn, n):
    out = {"E1_single_attempt": [], "E2_budget_1000gbp": []}
    scs, meta = [], []
    for p in prods:
        r = std_risk(p)
        for m in ("Z0_gross_zero_alpha", "Z0c_zero_alpha_wide_cost", "Z0t_zero_alpha_tight_cost"):
            scs.append(X.scenario(p, syn[m], r, n=n, max_purchases=1, budget_gbp=5000))
            meta.append(("E1_single_attempt", p))
            scs.append(X.scenario(p, syn[m], r, n=n, budget_gbp=1000))
            meta.append(("E2_budget_1000gbp", p))
    res = X.run_many(scs)
    for (key, p), s in zip(meta, res):
        s["analytic_gamblers_ruin_pass"] = (
            p.evaluation[0].dd / (p.evaluation[0].dd + p.evaluation[0].target)
            if p.evaluation and len(p.evaluation) == 1 and p.evaluation[0].dd_type == "static" else None)
        s["flags"] = flags(p, replace(syn["Z0_gross_zero_alpha"]), RiskPolicy("std", std_risk(p), std_risk(p)))
        out[key].append(s)
    return out


def e4_risk_grid(prods, syn, emp, n):
    scs = []
    for p in prods:
        for r in X.RISK_GRID:
            for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                scs.append(X.scenario(p, tm, r, n=n, budget_gbp=1000))
    res = X.run_many(scs)
    for s, sc in zip(res, scs):
        s["flags"] = flags(sc.product, sc.trades, sc.risk)
    return {"E4_risk_grid": res}


def e5_stage(prods, syn, emp, top, n):
    combos = [(0.02, 0.005), (0.015, 0.005), (0.01, 0.01), (0.01, 0.005), (0.0075, 0.0075), (0.005, 0.005),
              (0.005, 0.0025), (0.0025, 0.0025)]
    scs = []
    for p in top:
        for e, f in combos:
            for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                scs.append(X.scenario(p, tm, e, f, n=n, budget_gbp=1000))
        # dynamic policies at the standard risk
        r = std_risk(p)
        for name, rp in (
            ("buffer_scaled", RiskPolicy("buffer_scaled", r, r, mode="buffer_scaled", buffer_frac=0.2)),
            ("loss_streak_half_after_3", RiskPolicy("loss_streak", r, r, loss_streak=(3, 0.5))),
            ("cap_to_target", RiskPolicy("cap_to_target", r, r, cap_to_target=True)),
            ("payout_preserve_half", RiskPolicy("payout_preserve", r, r, payout_preserve_mult=0.5)),
            ("post_payout_half", RiskPolicy("post_payout_half", r, r, post_payout_mult=0.5)),
        ):
            for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                scs.append(X.scenario(p, tm, r, n=n, budget_gbp=1000, risk_policy=rp))
    res = X.run_many(scs)
    for s, sc in zip(res, scs):
        s["flags"] = flags(sc.product, sc.trades, sc.risk)
    return {"E5_stage_and_dynamic_risk": res}


def e6_static_vs_trailing(syn, n):
    out = []
    base = {"id": "SYN-50K", "firm": "synthetic", "name": "50K one-step", "size": 50_000, "currency": "USD", "fee": 150.0,
                "payout": PayoutRules(first_min_days=5, cycle_days=5, buffer=0, min_amount=250, splits=(0.9,),
                                   processing_days=2), "category": "one_step"}
    variants = {
        "static": ("static", None), "eod_trailing_lock_at_start+100": ("eod_trailing", 100.0),
        "eod_trailing_no_lock": ("eod_trailing", None), "intraday_trailing_lock+100": ("intraday_trailing", 100.0),
        "intraday_trailing_no_lock": ("intraday_trailing", None),
    }
    scs, names = [], []
    for name, (t, lock) in variants.items():
        p = Product(evaluation=(Stage(target=3000, dd=2000, dd_type=t, dd_lock=lock),),
                    funded=Stage(target=None, dd=2000, dd_type=t, dd_lock=lock), **{**base, "id": f"SYN-{name}"})
        for r in (0.0025, 0.005, 0.01):
            for m in ("Z0_gross_zero_alpha", "Z0c_zero_alpha_wide_cost"):
                scs.append(X.scenario(p, syn[m], r, n=n, budget_gbp=1000))
                names.append(name)
    for s, nm in zip(X.run_many(scs), names):
        s["variant"] = nm
        out.append(s)
    return {"E6_static_vs_trailing": out}


def e7_compat(prods, syn, emp, n):
    tms = [emp[k] for k in ("S1_ORB30_EOD_full", "S1_ORB30_EOD_holdout", "S1_ORB30_EOD_discovery", "S2_ORB15_2R_full",
                            "S3_IMOM_full")] + [syn["Z0c_zero_alpha_wide_cost"], syn["T3_heavy_tail_zero_alpha"],
                                                syn["G_vol_cluster_zero_alpha"]]
    scs = [X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000) for p in prods for tm in tms]
    res = X.run_many(scs)
    for s, sc in zip(res, scs):
        s["flags"] = flags(sc.product, sc.trades, sc.risk)
    return {"E7_account_strategy": res}


def e8_payout(top, syn, emp, n):
    pols = [PayoutPolicy("earliest_max"), PayoutPolicy("threshold_2x_min_or_500", threshold=500.0),
            PayoutPolicy("threshold_1000", threshold=1000.0), PayoutPolicy("half_of_available", fraction=0.5),
            PayoutPolicy("retire_after_1", retire_after=1), PayoutPolicy("retire_after_3", retire_after=3),
            PayoutPolicy("keep_trading_while_pending", stop_while_pending=False),
            PayoutPolicy("keep_room_0", keep_room=0.0), PayoutPolicy("keep_room_half", keep_room=0.5)]
    scs = []
    for p in top:
        for po in pols:
            for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000, payout=po))
    return {"E8_payout_policy": X.run_many(scs)}


def e9_parallel(top, syn, emp, n):
    scs = []
    for p in top:
        for slots in (1, 2, 3):
            for rho in (1.0, 0.5, 0.0):
                if slots == 1 and rho != 1.0:
                    continue
                for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                    scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=2500, slots=slots, correlation=rho,
                                          name=f"slots{slots}_rho{rho}"))
    return {"E9_sequential_vs_parallel": X.run_many(scs)}


def e10_recycling(top, syn, emp, n):
    scs = []
    for p in top:
        for mp in (1, 2, 3, 5, None):
            for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000, max_purchases=mp,
                                      name=f"max_purchases_{mp}"))
    return {"E10_recycling": X.run_many(scs)}


PORTFOLIOS_GBP = {  # name -> [(product id, sub-budget in GBP)]; every sub-budget is ring-fenced
    "1S10K_x1_gbp1000": [("FTMO-1STEP-GBP-10K", 1000)],
    "1S10K+2S10K_gbp1000": [("FTMO-1STEP-GBP-10K", 500), ("FTMO-2STEP-GBP-10K", 500)],
    "1S10K+IN4K_gbp1000": [("FTMO-1STEP-GBP-10K", 500), ("FTMO-INSTANT-GBP-4K", 500)],
    "1S10K+2S10K+IN4K_gbp1000": [("FTMO-1STEP-GBP-10K", 334), ("FTMO-2STEP-GBP-10K", 333),
                                 ("FTMO-INSTANT-GBP-4K", 333)],
    "1S20K+FNDIRECT50K_gbp1000": [("FTMO-1STEP-GBP-20K", 500), ("FN-DIRECT-50K", 500)],
    "1S70K+1S10K+2S10K_gbp2500": [("FTMO-1STEP-GBP-70K", 1500), ("FTMO-1STEP-GBP-10K", 500),
                                  ("FTMO-2STEP-GBP-10K", 500)],
}


def _paths(sc: Scenario) -> dict:
    """Per-path outcomes in GBP (E11 needs the joint distribution, not just summaries)."""
    res = simulate(sc)
    fx = 1.0 if sc.product.currency == "GBP" else 1.0 / X.GBPUSD
    return {"net": res.net * fx, "fees": res.fees * fx, "first": res.first_payout_day >= 0,
            "exhausted": res.exhausted, "cp": {d: v * fx for d, v in res.checkpoint_net.items()}}


def e11_portfolio(prods, syn, emp, n):
    """Multi-product portfolios with ring-fenced sub-budgets. Means add exactly whatever the dependence; the
    distribution is bounded by two couplings of the per-product path outcomes: independent (random pairing,
    different firms / uncorrelated signals) and comonotone (rank pairing: the convex-order worst case, close to
    one strategy on one instrument traded in every account)."""
    from concurrent.futures import ProcessPoolExecutor

    pmap = {p.id: p for p in prods}
    tms = (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"])
    jobs = sorted({(pid, b) for legs in PORTFOLIOS_GBP.values() for pid, b in legs})
    keys, scs = [], []
    for pid, b in jobs:
        for tm in tms:
            keys.append((pid, b, tm.name))
            scs.append(X.scenario(pmap[pid], tm, std_risk(pmap[pid]), n=n, budget_gbp=b))
    with ProcessPoolExecutor() as ex:
        outs = dict(zip(keys, ex.map(_paths, scs, chunksize=1)))
    rng = np.random.default_rng(X.SEED + 11)
    rows = []
    for name, legs in PORTFOLIOS_GBP.items():
        for tm in tms:
            parts = [outs[(pid, b, tm.name)] for pid, b in legs]
            for coupling in ("independent", "comonotone"):
                order = [rng.permutation(n) if coupling == "independent" else np.argsort(o["net"], kind="stable")
                         for o in parts]
                net = sum(o["net"][ix] for o, ix in zip(parts, order))
                first = np.logical_or.reduce([o["first"][ix] for o, ix in zip(parts, order)])
                all_ex = np.logical_and.reduce([o["exhausted"][ix] for o, ix in zip(parts, order)])
                fees = sum(o["fees"][ix] for o, ix in zip(parts, order))
                cps = {}
                for d in sorted(parts[0]["cp"]):
                    v = sum(o["cp"][d][ix] for o, ix in zip(parts, order))
                    cps[str(d)] = {"mean": float(v.mean()), "median": float(np.median(v))}
                rows.append({"portfolio": name, "legs": [{"product": pid, "budget_gbp": b} for pid, b in legs],
                             "trades": tm.name, "coupling": coupling, "budget_gbp": sum(b for _, b in legs),
                             "net_mean": float(net.mean()), "net_se": float(net.std(ddof=1) / np.sqrt(n)),
                             "net_median": float(np.median(net)), "net_p10": float(np.quantile(net, 0.1)),
                             "p_net_pos": float((net > 0).mean()), "p_any_first_payout": float(first.mean()),
                             "p_all_budgets_exhausted": float(all_ex.mean()), "fees_mean": float(fees.mean()),
                             "checkpoints": cps})
    return {"E11_portfolio": rows, "note": "GBP; USD legs converted at GBPUSD " + str(X.GBPUSD)}


def e12_costs(top, n):
    scs = []
    for p in top:
        for c in (0.0, 0.01, 0.025, 0.04, 0.061, 0.10, 0.15):
            tm = X._binary(f"zero_alpha_cost_{c}", -c, c)
            scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000))
    return {"E12_cost_sensitivity": X.run_many(scs)}


def e13_payout_reliability(top, syn, emp, n):
    scs = []
    for p in top:
        for den in (0.0, 0.05, 0.10, 0.25):
            for dl in (0, 5, 21):
                for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                    scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000, payout_denial_prob=den,
                                          payout_delay_days=dl, name=f"deny{den}_delay{dl}"))
    return {"E13_payout_reliability": X.run_many(scs)}


def ev_at_edge(args):
    p, edge, n = args
    tm = X._binary(f"edge_{edge:+.4f}", edge, X.COST_WIDE)
    s = summarise(simulate(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000, seed=X.SEED + 7)))
    return s["net"]["mean"], s["net"]["se"]


def e14_min_edge(prods, n):
    """Bisection on NET expectancy per trade (R, after 0.025 R cost) for E[net, 365 d, GBP1000 budget] = 0."""
    from concurrent.futures import ProcessPoolExecutor

    lo = {p.id: -0.15 for p in prods}
    hi = {p.id: 0.30 for p in prods}
    with ProcessPoolExecutor() as ex:
        for _ in range(9):
            mids = {p.id: (lo[p.id] + hi[p.id]) / 2 for p in prods}
            vals = list(ex.map(ev_at_edge, [(p, mids[p.id], n) for p in prods]))
            for p, (m, se) in zip(prods, vals):
                if m > 0:
                    hi[p.id] = mids[p.id]
                else:
                    lo[p.id] = mids[p.id]
    out = []
    for p in prods:
        e = (lo[p.id] + hi[p.id]) / 2
        out.append({"product": p.id, "category": p.category, "fee": p.fee, "size": p.size,
                    "min_net_edge_r": e, "bracket": [lo[p.id], hi[p.id]],
                    "min_gross_edge_r_at_0.025R_cost": e + X.COST_WIDE,
                    "win_rate_needed_at_1to1": 0.5 + (e + X.COST_WIDE) / 2,
                    "win_rate_needed_at_2to1": (1 + e + X.COST_WIDE) / 3,
                    "zero_alpha_supports_positive_ev": e + X.COST_WIDE < 0,
                    "max_cost_at_zero_gross_alpha_r": max(0.0, -(e + X.COST_WIDE) + X.COST_WIDE) if e < 0 else None})
    return {"E14_minimum_edge": out}


def e15_e16_budget(top, syn, emp, n):
    scs = []
    for p in top:
        for b in X.BUDGETS_GBP:
            for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=b, name=f"budget_gbp_{b}"))
                scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=b, slots=2, correlation=1.0,
                                      name=f"budget_gbp_{b}_two_parallel"))
    return {"E15_E16_budget": X.run_many(scs)}


def e17_degradation(top, emp, n):
    s1 = emp["S1_ORB30_EOD_full"]
    worst = sorted(s1.samples)
    cut = worst[int(0.95 * len(worst))]
    keep = [i for i, x in enumerate(s1.samples) if x < cut]
    no_top5 = replace(s1, name="S1_full_without_best_5pct",
                      samples=tuple(s1.samples[i] for i in keep), sample_mae=tuple(s1.sample_mae[i] for i in keep),
                      sample_mfe=tuple(s1.sample_mfe[i] for i in keep))
    tms = [s1, X.degrade(s1, 0.02, "S1_full_minus_0.02R"), X.degrade(s1, 0.05, "S1_full_minus_0.05R"), no_top5,
           emp["S1_ORB30_EOD_discovery"], emp["S1_ORB30_EOD_holdout"],
           replace(s1, name="S1_full_half_opportunities", trade_prob=s1.trade_prob * 0.5)]
    scs = [X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000) for p in top for tm in tms]
    return {"E17_strategy_degradation": X.run_many(scs)}


def changed(p: Product, kind: str) -> Product:
    if kind == "fee_plus_25pct":
        return replace(p, id=p.id + "|fee+25%", fee=p.fee * 1.25,
                       reset_fee=None if p.reset_fee is None else p.reset_fee * 1.25)
    if kind == "split_minus_10pts":
        return replace(p, id=p.id + "|split-10", payout=replace(p.payout, splits=tuple(max(0.05, s - 0.1)
                                                                                     for s in p.payout.splits)))
    if kind == "payout_caps_halved":
        caps = tuple(None if c is None else c / 2 for c in p.payout.max_amounts)
        return replace(p, id=p.id + "|caps/2", payout=replace(p.payout, max_amounts=caps if any(
            c is not None for c in caps) else (p.size * 0.01,)))
    if kind == "drawdown_minus_20pct":
        return replace(p, id=p.id + "|dd-20%", evaluation=tuple(replace(s, dd=s.dd * 0.8) for s in p.evaluation),
                       funded=replace(p.funded, dd=p.funded.dd * 0.8))
    if kind == "consistency_30pct_added":
        return replace(p, id=p.id + "|cons30", payout=replace(p.payout, consistency=0.3))
    raise ValueError(kind)


def e18_rules(top, syn, emp, n):
    scs = []
    for p in top:
        for k in ("fee_plus_25pct", "split_minus_10pts", "payout_caps_halved", "drawdown_minus_20pct",
                  "consistency_30pct_added"):
            q = changed(p, k)
            for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"]):
                scs.append(X.scenario(q, tm, std_risk(p), n=n, budget_gbp=1000, name=k))
    return {"E18_rule_changes": X.run_many(scs)}


def e19_overfit(e4: list[dict], prods, syn, emp, n):
    """Pick the best risk level per product on seed A (the E4 grid), re-run the pick on a fresh seed B,
    and also re-run the S1-full pick with S1's discovery-only and holdout-only trade sets."""
    by = {}
    for s in e4:
        if not (s["flags"]["compliant"] and s["flags"]["feasible"]):
            continue
        key = (s["product"], s["trades"])
        if key not in by or s["net"]["mean"] > by[key]["net"]["mean"]:
            by[key] = s
    pmap = {p.id: p for p in prods}
    tmap = {**syn, **emp}
    scs, picks = [], []
    for (pid, tname), s in by.items():
        p, r = pmap[pid], s["scenario"]["risk"]["eval_risk"]
        scs.append(X.scenario(p, tmap[tname], r, n=n, budget_gbp=1000, seed=X.SEED + 99))
        picks.append((pid, tname, "fresh_seed", s["net"]["mean"]))
        if tname == "S1_ORB30_EOD_full":
            for alt in ("S1_ORB30_EOD_discovery", "S1_ORB30_EOD_holdout"):
                scs.append(X.scenario(p, emp[alt], r, n=n, budget_gbp=1000, seed=X.SEED + 99))
                picks.append((pid, alt, "trade_subset", s["net"]["mean"]))
    res = X.run_many(scs)
    out = []
    for (pid, tname, kind, sel), s in zip(picks, res):
        out.append({"product": pid, "trades": tname, "check": kind, "selected_net_seed_A": sel,
                    "net_seed_B": s["net"]["mean"], "net_seed_B_se": s["net"]["se"],
                    "inflation": sel - s["net"]["mean"]})
    return {"E19_overfitting": out, "configurations_searched_E4": len(e4)}


def e20_long(top, syn, emp, n):
    scs = []
    for p in top:
        for tm in (syn["Z0c_zero_alpha_wide_cost"], emp["S1_ORB30_EOD_full"], emp["S1_ORB30_EOD_discovery"]):
            scs.append(X.scenario(p, tm, std_risk(p), n=n, budget_gbp=1000, horizon=X.H365))
    return {"E20_long_term": X.run_many(scs)}


def pick_top(e2: list[dict], prods, k=8, trades="Z0c_zero_alpha_wide_cost"):
    pmap = {p.id: p for p in prods}
    rows = [s for s in e2 if s["trades"] == trades]
    rows.sort(key=lambda s: -s["net"]["mean"])
    chosen, seen_cat = [], set()
    for s in rows:  # best per category first, then fill by EV
        if s["scenario"]["category"] not in seen_cat:
            chosen.append(s["product"])
            seen_cat.add(s["scenario"]["category"])
    for s in rows:
        if len(chosen) >= k:
            break
        if s["product"] not in chosen:
            chosen.append(s["product"])
    return [pmap[i] for i in chosen]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--n", type=int, default=10_000)
    ap.add_argument("--n-final", type=int, default=40_000)
    a = ap.parse_args()
    only = {x.strip().upper() for x in a.only.split(",") if x.strip()}
    want = lambda k: not only or k in only
    prods_all, refused, syn, emp = load()
    unpriced = [p for p in prods_all if p.rule_status.get("price") == "UNKNOWN"]
    prods = [p for p in prods_all if p.rule_status.get("price") != "UNKNOWN"]  # EV needs a verified price
    t0 = time.time()
    manifest = {"code_sha256": X.code_hash(), "seed": X.SEED, "n_paths": a.n, "n_final": a.n_final,
                "products": [p.id for p in prods], "unpriced_break_even_only": [p.id for p in unpriced],
                "refused_products": refused,
                "trade_models": {k: v.name for k, v in {**syn, **emp}.items()}, "gbpusd": X.GBPUSD,
                "risk_grid": X.RISK_GRID, "budgets_gbp": X.BUDGETS_GBP, "runs": {}}
    e2_path = X.RESULTS / "e01_e02_zero_alpha.json"
    if want("E1") or want("E2"):
        X.write("e01_e02_zero_alpha", e1_e2(prods_all, syn, a.n))
        manifest["runs"]["E1_E2"] = time.time() - t0
    priced_ids = {p.id for p in prods}
    e2 = [s for s in json.loads(e2_path.read_text())["E2_budget_1000gbp"] if s["product"] in priced_ids]
    top = pick_top(e2, prods)
    manifest["top_products"] = [p.id for p in top]
    steps = [
        ("E4", "e04_risk_grid", lambda: e4_risk_grid(prods, syn, emp, a.n // 2)),
        ("E5", "e05_stage_risk", lambda: e5_stage(prods, syn, emp, top, a.n)),
        ("E6", "e06_static_vs_trailing", lambda: e6_static_vs_trailing(syn, a.n)),
        ("E7", "e07_account_strategy", lambda: e7_compat(prods, syn, emp, a.n // 2)),
        ("E8", "e08_payout_policy", lambda: e8_payout(top, syn, emp, a.n)),
        ("E9", "e09_parallel", lambda: e9_parallel(top, syn, emp, a.n)),
        ("E10", "e10_recycling", lambda: e10_recycling(top, syn, emp, a.n)),
        ("E11", "e11_portfolio", lambda: e11_portfolio(prods, syn, emp, a.n)),
        ("E12", "e12_costs", lambda: e12_costs(top, a.n)),
        ("E13", "e13_payout_reliability", lambda: e13_payout_reliability(top, syn, emp, a.n)),
        ("E14", "e14_min_edge", lambda: e14_min_edge(prods, a.n // 2)),
        ("E15", "e15_e16_budget", lambda: e15_e16_budget(top, syn, emp, a.n)),
        ("E17", "e17_degradation", lambda: e17_degradation(top, emp, a.n)),
        ("E18", "e18_rule_changes", lambda: e18_rules(top, syn, emp, a.n)),
        ("E20", "e20_long_term", lambda: e20_long(top, syn, emp, a.n_final)),
    ]
    for key, fname, fn in steps:
        if want(key):
            t1 = time.time()
            X.write(fname, fn())
            manifest["runs"][key] = round(time.time() - t1, 1)
            print(key, "done", manifest["runs"][key], "s", flush=True)
    if want("E19"):
        e4 = json.loads((X.RESULTS / "e04_risk_grid.json").read_text())["E4_risk_grid"]
        t1 = time.time()
        X.write("e19_overfitting", e19_overfit(e4, prods, syn, emp, a.n))
        manifest["runs"]["E19"] = round(time.time() - t1, 1)
    mpath = X.RESULTS / "manifest.json"
    old = json.loads(mpath.read_text()) if mpath.exists() else {}
    old_runs = old.get("runs", {})
    old_runs.update(manifest["runs"])
    manifest["runs"] = old_runs
    X.write("manifest", manifest)
    print("total", round(time.time() - t0, 1), "s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
