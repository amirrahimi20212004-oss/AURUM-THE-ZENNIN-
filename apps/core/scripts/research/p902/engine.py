# ruff: noqa: SIM115
"""P902 — what annual Sharpe a strategy needs to be a payout ENGINE.

Not a backtest of anything. A held, diversified book is modelled as a
daily P&L stream with a chosen daily volatility and a NET annual Sharpe,
fat-tailed (Student t, 4 degrees of freedom, scaled to the stated
volatility, so a 4-sigma day is about seven times likelier than under
a normal). Two questions, on FTMO's 100K 2-Step geometry -- the only
firm in P800's registry that permits overnight holding, which every
multi-day strategy family needs:

1. FIRST PAYOUT. P(evaluation passed, both phases, and a first claim
   made) inside 64 trading days, for one purchased account.
2. ENGINE. Once funded: payouts claimed over the next 252 trading days
   under a fixed withdrawal policy (every 21 trading days, withdraw all
   profit above the starting balance if it is at least 0.5%; balance
   resets to start), and the probability the funded account is still
   alive at the end. Reported against the zero-Sharpe series with the
   same volatility, because a capped-loss account pays out on up-paths
   even with no edge, and only the LIFT over that is earned.

FTMO rules (P800, PRIMARY_FULL): 10% then 5% target, 10% max loss from
the initial balance (static), 5% daily loss, 4 minimum trading days per
phase, first reward claim after 10 trading days, 80% split. The daily
limit is applied close to close, which is OPTIMISTIC for a held book:
intraday excursions are not modelled.
"""
import json
import math
import random
import sys
from multiprocessing import Pool
from pathlib import Path

OUT = Path("docs/evidence/p902")
SHARPES = (0.0, 0.3, 0.5, 0.8, 1.0, 1.5, 2.0)
VOLS = (0.005, 0.0075, 0.01, 0.015)
PATHS = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000
T_DF = 4
T_SCALE = math.sqrt((T_DF - 2) / T_DF)     # unit-variance Student t


def t_draw(rng):
    z = rng.gauss(0.0, 1.0)
    c = sum(rng.gauss(0.0, 1.0) ** 2 for _ in range(T_DF))
    return z / math.sqrt(c / T_DF) * T_SCALE


def phase(rng, mu, sd, target, days, min_days=4):
    bal = 0.0
    for d in range(1, days + 1):
        x = mu + sd * t_draw(rng)
        if x <= -0.05:
            return "breach", d
        bal += x
        if bal <= -0.10:
            return "breach", d
        if bal >= target and d >= min_days:
            return "pass", d
    return "expire", days


def first_payout(rng, mu, sd, window=64):
    used = 0
    for target in (0.10, 0.05):
        out, d = phase(rng, mu, sd, target, window - used)
        used += d
        if out != "pass":
            return False, used
    # funded: claim after 10 trading days with profit >= 0.25%
    bal = 0.0
    for d in range(1, window - used + 1):
        x = mu + sd * t_draw(rng)
        if x <= -0.05:
            return False, used + d
        bal += x
        if bal <= -0.10:
            return False, used + d
        if d >= 10 and bal >= 0.0025:
            return True, used + d
    return False, window


def engine(rng, mu, sd, days=252):
    """A funded account for a year: payouts (fraction of size) and alive."""
    bal, paid = 0.0, 0.0
    for d in range(1, days + 1):
        x = mu + sd * t_draw(rng)
        if x <= -0.05:
            return paid, False
        bal += x
        if bal <= -0.10:
            return paid, False
        if d % 21 == 0 and bal >= 0.005:
            paid += 0.80 * bal
            bal = 0.0
    return paid, True


def cell(args):
    s, sd, k, n = args
    rng = random.Random(902_000 + 7919 * k + int(1000 * s) + int(1e5 * sd))
    mu = s * sd / math.sqrt(252)
    fp = days_sum = 0
    pay = alive = 0.0
    for _ in range(n):
        ok, d = first_payout(rng, mu, sd)
        fp += ok
        days_sum += d if ok else 0
        p, a = engine(rng, mu, sd)
        pay += p
        alive += a
    return fp, days_sum, pay, alive, n


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"paths": PATHS, "cells": {}}
    with Pool(4) as pool:
        for sd in VOLS:
            for s in SHARPES:
                parts = pool.map(cell, [(s, sd, k, PATHS // 4)
                                        for k in range(4)])
                n = sum(p[4] for p in parts)
                fp = sum(p[0] for p in parts)
                r = {"p_first_payout_64d": fp / n,
                     "mean_day_if_paid": (sum(p[1] for p in parts) / fp)
                     if fp else None,
                     "payout_per_year_pct": 100 * sum(p[2] for p in parts)
                     / n,
                     "p_alive_1y": sum(p[3] for p in parts) / n}
                res["cells"][f"{sd}|{s}"] = r
                print(f"vol {100*sd:4.2f}%  Sharpe {s:3.1f}  "
                      f"P(first payout 64d) {r['p_first_payout_64d']:.3f}  "
                      f"funded payouts/yr {r['payout_per_year_pct']:5.2f}% "
                      f"of size  alive 1y {r['p_alive_1y']:.3f}", flush=True)
    json.dump(res, open(OUT / "p902_engine.json", "w"), indent=1)


if __name__ == "__main__":
    main()
