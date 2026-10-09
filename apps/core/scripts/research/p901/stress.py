# ruff: noqa: SIM115
"""P901 — capital acquisition stress test on the P900 playbook.

The playbook is fixed: MES, 30-minute ORB, 2% of the starting balance
per trade, one trade a day, FundedNext Rapid Pro 50K, a $500 fee budget
(six attempts at $79.99) and a 64-trading-day (90 calendar day) window,
restarting immediately on failure. One "journey" is one such 90-day
campaign.

The three scenarios are NET expectancies per trade -- after the
measured spread, P833's stop exit and the assumed $1.00 micro
commission. The gross edge g that delivers each net figure is solved
from the session sample, then HELD FIXED for the cost stresses, so a
doubled commission or doubled slippage reaches the account as a lower
net expectancy, as it would in practice.

Usage: stress.py [paths]
"""
import json
import pickle
import statistics as st
import sys
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p900")
import sim as S  # noqa: N812

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
OUT = Path("docs/evidence/p901")
PATHS = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
CHUNKS = 4

SPREAD_ES = 0.3296730309592687          # P831, one-second tape
PRICE = 6979.0                          # ES, median of last 250 sessions
M = pickle.load(open(SCRATCH / "p900_es30_mae.pkl", "rb"))
BASE = S.Cell("MES/30", [x["r"] for x in M], [x["stop_bp"] for x in M],
              SPREAD_ES, PRICE, 5.0, comm_rt=1.00,
              mae=[x["mae"] for x in M])
VENUE = S.Venue("FundedNext Rapid Pro 50K", 50_000, 79.99, ((0.06, 1),),
                0.04, True, None, 1, 0.005, 0.90, False)


def friction(cell):
    """Mean per-trade friction in R: spread + stop exit, and commission."""
    fr = [(cell.spread_bp + cell.exit_bp) / sb for sb in cell.stop_bp]
    cm = [cell.comm_rt / (cell.price * sb / 1e4 * cell.mult)
          for sb in cell.stop_bp]
    return sum(fr) / len(fr), sum(cm) / len(cm)


FR, CM = friction(BASE)
SCENARIOS = {"A": 0.000, "B": 0.005, "C": 0.010}
GROSS = {k: e + FR + CM for k, e in SCENARIOS.items()}

STRESSES = {
    "base": {},
    "commission x2": {"cell": {"comm_rt": 2.00}},
    "slippage x2": {"cell": {"spread_bp": 2 * SPREAD_ES,
                             "exit_bp": 2 * S.EXIT_BP}},
    "consistency 40%": {"venue": {"consistency": 0.40}},
    "missed 10%": {"plan": {"miss": 0.10}},
    "missed 25%": {"plan": {"miss": 0.25}},
    # levers for the attribution, not stresses
    "risk 1%": {"plan": {"risk": 0.01}},
    "risk 3%": {"plan": {"risk": 0.03}},
    "all four stresses": {"cell": {"comm_rt": 2.00,
                                   "spread_bp": 2 * SPREAD_ES,
                                   "exit_bp": 2 * S.EXIT_BP},
                          "venue": {"consistency": 0.40},
                          "plan": {"miss": 0.10}},
}


def build(stress):
    sp = STRESSES[stress]
    c = BASE
    if "cell" in sp:
        kw = sp["cell"]
        c = S.Cell(BASE.name, BASE.r, BASE.stop_bp,
                   kw.get("spread_bp", BASE.spread_bp), BASE.price,
                   BASE.mult, comm_rt=kw.get("comm_rt", BASE.comm_rt),
                   exit_bp=kw.get("exit_bp", BASE.exit_bp), mae=BASE.mae)
    v = replace(VENUE, **sp.get("venue", {}))
    plan = S.Plan(**{"risk": 0.02, **sp.get("plan", {})})
    return c, v, plan


def chunk(args):
    scen, stress, k, n = args
    c, v, plan = build(stress)
    r = S.campaign(c, v, plan, GROSS[scen], paths=n, budget=500,
                   seed=901_000 + 97 * k)
    return r, n


def merge(parts):
    n = sum(m for _, m in parts)
    stages: dict[str, int] = {}
    for r, _ in parts:
        for s, x in r["stages"].items():
            stages[s] = stages.get(s, 0) + x
    attempts = sum(stages.values())
    passed = sum(x for s, x in stages.items()
                 if s == "paid" or s.startswith("funded"))
    paid = stages.get("paid", 0)
    # median day to payout: the chunks' medians weighted by their hits
    # is not a median, so each chunk returns its own and the pooled
    # figure is the hit-weighted median of chunk medians, reported as
    # such. Chunks are equal-sized random replicas, so they agree to a
    # session.
    meds = [r["median_day_to_payout"] for r, _ in parts
            if r["median_day_to_payout"] is not None]
    return {
        "journeys": n,
        "p_first_payout": sum(r["p_payout"] * m for r, m in parts) / n,
        "mean_fees": sum(r["mean_fees"] * m for r, m in parts) / n,
        "mean_payout_usd": sum(r["mean_payout_usd"] * m for r, m in parts)
        / n,
        "median_day_to_payout": st.median(meds) if meds else None,
        "attempts": attempts,
        "attempts_per_journey": attempts / n,
        "p_pass_challenge": passed / attempts,
        "p_survive_to_payout": paid / passed if passed else None,
        "p_paid_per_attempt": paid / attempts,
        "stages": stages,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"mean friction per trade: spread+exit {FR:.5f} R, commission "
          f"{CM:.5f} R, total {FR + CM:.5f} R")
    print("gross edge solved per scenario: " + ", ".join(
        f"{k} {g:+.5f}" for k, g in GROSS.items()), flush=True)
    res = {"paths": PATHS, "friction_r": {"spread_exit": FR,
                                          "commission": CM},
           "gross_edge": GROSS, "net_scenarios": SCENARIOS, "cells": {}}
    t0 = time.time()
    with Pool(CHUNKS) as pool:
        for scen in SCENARIOS:
            for stress in STRESSES:
                per = PATHS // CHUNKS
                parts = pool.map(chunk, [(scen, stress, k, per)
                                         for k in range(CHUNKS)])
                m = merge(parts)
                res["cells"][f"{scen}|{stress}"] = m
                print(f"{scen} {stress:18s} pass {m['p_pass_challenge']:.4f}"
                      f"  payout {m['p_first_payout']:.4f}  fees "
                      f"${m['mean_fees']:5.0f}  day "
                      f"{m['median_day_to_payout']}  survive "
                      f"{m['p_survive_to_payout']:.4f}  "
                      f"({time.time() - t0:.0f}s)", flush=True)
                json.dump(res, open(OUT / "p901_stress.json", "w"), indent=1)


if __name__ == "__main__":
    main()
