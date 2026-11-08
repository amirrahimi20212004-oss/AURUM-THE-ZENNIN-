"""P1: prop-firm lifecycle Monte Carlo (evaluation -> funded -> payouts), parameterised rulebooks.

Rulebooks here are GENERIC TEMPLATES, not verified rules of any named firm (official rule pages were
unreachable from this environment). Fees are not assumed: the output is the expected gross cash paid to the
trader per evaluation attempt, i.e. the break-even total fee per attempt.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass

import numpy as np

from engine import BASE, MNQ, Costs
from run import OUT, load, trades_for


@dataclass
class Rulebook:
    name: str
    balance: float = 50_000
    target: float = 3_000
    mll: float = 2_000                # trailing max loss
    trailing: str = "eod"             # "eod" | "trade" (closed-trade high-water; intraday proxy)
    lock_at_start: bool = True        # floor stops trailing once it reaches the starting balance
    dll: float | None = None          # daily loss limit (closed P&L)
    consistency: float | None = 0.5   # best day <= frac of total profit at pass
    min_days: int = 2
    max_eval_days: int = 60
    funded_days: int = 250
    payout_every_wins: int = 5        # winning days (>= win_day_usd) between payout requests
    win_day_usd: float = 150
    payout_frac: float = 0.5          # fraction of profit above start balance withdrawn
    payout_cap: float = 5_000
    split: float = 0.9
    max_contracts_mnq: int = 50


TEMPLATES = [
    Rulebook("T1 50K EOD-trailing, 50% consistency"),
    Rulebook("T2 50K closed-trade trailing, no consistency", trailing="trade", consistency=None),
    Rulebook("T3 50K EOD-trailing, $1,000 daily loss limit", dll=1_000),
]


def day_paths(trades, sessions, usd_per_r):
    """Per-session list of per-trade USD P&L; sessions with no trade -> empty list."""
    by = {s: [] for s in sessions}
    for s, r in zip(trades.s.values, trades.r.values):
        by[s].append(r * usd_per_r)
    return [np.array(by[s]) for s in sessions]


def run_phase(rng, days, rb: Rulebook, funded: bool, block=5):
    bal = rb.balance
    floor = rb.balance - rb.mll
    hwm = bal
    n = len(days)
    wins, profit_days, best_day, paid = 0, 0, 0.0, 0.0
    horizon = rb.funded_days if funded else rb.max_eval_days
    t = 0
    while t < horizon:
        start = rng.integers(0, n - block)
        for d in days[start:start + block]:
            if t >= horizon:
                break
            t += 1
            day_pnl = 0.0
            for x in d:
                if rb.dll is not None and day_pnl <= -rb.dll:
                    break
                bal += x
                day_pnl += x
                if rb.trailing == "trade" and bal > hwm:
                    hwm = bal
                    floor = max(floor, hwm - rb.mll)
                    if rb.lock_at_start:
                        floor = min(floor, rb.balance)
                if bal <= floor:
                    return dict(outcome="fail", days=t, paid=paid)
            if rb.trailing == "eod" and bal > hwm:
                hwm = bal
                floor = max(floor, hwm - rb.mll)
                if rb.lock_at_start:
                    floor = min(floor, rb.balance)
            best_day = max(best_day, day_pnl)
            if not funded:
                prof = bal - rb.balance
                ok_cons = rb.consistency is None or (prof > 0 and best_day <= rb.consistency * prof)
                if prof >= rb.target and ok_cons and t >= rb.min_days:
                    return dict(outcome="pass", days=t, paid=0.0)
            else:
                if day_pnl >= rb.win_day_usd:
                    wins += 1
                if wins >= rb.payout_every_wins and bal > rb.balance:
                    w = min(rb.payout_cap, rb.payout_frac * (bal - rb.balance))
                    bal -= w
                    paid += w * rb.split
                    wins = 0
    return dict(outcome="timeout", days=t, paid=paid)


def lifecycle(days, rb, n_sims=3_000, seed=5):
    rng = np.random.default_rng(seed)
    passes, paid, eval_days, any_payout = 0, [], [], 0
    for _ in range(n_sims):
        e = run_phase(rng, days, rb, funded=False)
        eval_days.append(e["days"])
        if e["outcome"] == "pass":
            passes += 1
            f = run_phase(rng, days, rb, funded=True)
            paid.append(f["paid"])
            any_payout += f["paid"] > 0
        else:
            paid.append(0.0)
    paid = np.array(paid)
    return dict(p_pass=passes / n_sims, p_payout=any_payout / n_sims,
                exp_paid_per_attempt=float(paid.mean()),
                exp_paid_ci=[float(np.quantile(paid, 0.05)), float(np.quantile(paid, 0.95))],
                median_eval_days=float(np.median(eval_days)),
                breakeven_fee_per_attempt=float(paid.mean()))


def main(variants=("A1", "A3", "A4"), split_set=("DEV", "VAL")):
    m, bias = load()
    out = {"note": "GENERIC TEMPLATES - not verified rules of any firm; fees not assumed.",
           "templates": [asdict(t) for t in TEMPLATES], "results": {}}
    for v in variants:
        for costs_name, costs, per_contract in (("MNQ", MNQ, 25 * 2.0),):
            import pandas as pd
            tr = pd.concat([trades_for(m, bias, v, sp, costs=costs) for sp in split_set])
            sessions = [s for s in np.flatnonzero(m.tradeable) if m.split[s] in split_set]
            for contracts in (4, 6, 10):
                days = day_paths(tr, sessions, per_contract * contracts)
                for rb in TEMPLATES:
                    key = f"{v}|{costs_name}x{contracts}|{rb.name}"
                    out["results"][key] = lifecycle(days, rb)
                    print(key, out["results"][key], flush=True)
    # zero-edge baseline: same trade frequency, R drawn from matched random-entry controls
    from stats import ENTRY_FIRST, ENTRY_LAST
    from engine import simulate_a
    rng = np.random.default_rng(1)
    import pandas as pd
    tr = pd.concat([trades_for(m, bias, "A1", sp, costs=MNQ) for sp in split_set])
    k = rng.integers(ENTRY_FIRST, ENTRY_LAST + 1, len(tr))
    d = rng.choice([-1, 1], len(tr))
    ctl = simulate_a(m, tr.s.values, k, d, c=MNQ)
    tr = tr.assign(r=ctl["r"])
    sessions = [s for s in np.flatnonzero(m.tradeable) if m.split[s] in split_set]
    for contracts in (4, 6, 10):
        days = day_paths(tr, sessions, 25 * 2.0 * contracts)
        for rb in TEMPLATES:
            key = f"RANDOM-ENTRY(A1 frequency)|MNQx{contracts}|{rb.name}"
            out["results"][key] = lifecycle(days, rb)
            print(key, out["results"][key], flush=True)
    json.dump(out, open(OUT / "prop_lifecycle.json", "w"), indent=1)


if __name__ == "__main__":
    main()
