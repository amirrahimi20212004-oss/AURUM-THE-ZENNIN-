"""P2 + L1 (interview addendum): is the trader's reported ~4/10 challenge pass rate distinguishable from a
zero-edge "coin-flip" strategy with his exact bracket (25-pt stop, BE at +1R, +40-pt target) and his sizing
(1 / 2 / 5 NQ)? DEV+VAL price paths only. Rulebooks are GENERIC TEMPLATES (UNVERIFIED); fees are not assumed.

L1: the payoff ladder of the trader's brackets on random entries vs the driftless-random-walk prediction
(Model A: P(+1R first)=0.5, P(+1.6R | +1R)=1/1.6=0.625, gross EV 0; Model B v2: P(+4R | +1R)=1/4).
"""
from __future__ import annotations

import json

import numpy as np

from engine import BASE, ENTRY_FIRST, ENTRY_LAST, ZERO, simulate_a, simulate_b2
from prop import Rulebook, lifecycle
from run import OUT, load

NQ_USD_PER_R = 25 * 20.0
TEMPLATES = [
    (Rulebook("G50: $3,000 target / $2,000 EOD-trailing max loss", balance=50_000, target=3_000, mll=2_000,
              max_eval_days=250), 5),
    (Rulebook("G100: $6,000 / $3,000", balance=100_000, target=6_000, mll=3_000, max_eval_days=250), 10),
    (Rulebook("G150: $9,000 / $4,500", balance=150_000, target=9_000, mll=4_500, max_eval_days=250), 15),
]


def coinflip_days(m, sessions, costs, contracts, per_session=1, seed=0):
    rng = np.random.default_rng(seed)
    s = np.repeat(sessions, per_session)
    k = rng.integers(ENTRY_FIRST, ENTRY_LAST + 1, len(s))
    d = rng.choice([-1, 1], len(s))
    r = simulate_a(m, s, k, d, c=costs)["r"]
    usd = r * NQ_USD_PER_R * contracts
    by = {x: [] for x in sessions}
    for x, u in zip(s, usd):
        by[x].append(u)
    return [np.array(by[x]) for x in sessions], r


def ladder(m, sessions, seed=1):
    rng = np.random.default_rng(seed)
    s = np.repeat(sessions, 20)
    k = rng.integers(ENTRY_FIRST, ENTRY_LAST + 1, len(s))
    d = rng.choice([-1, 1], len(s))
    a = simulate_a(m, s, k, d, c=ZERO)
    reached = (a["reason"] != "stop")          # +1R touched before the original stop
    res_a = dict(n=int(len(s)), p_plus1R_first=float((a["event"] == 1).sum() / (a["event"] >= 0).sum()),
                 p_target_given_1R=float((a["reason"] == "target").sum() / max(1, ((a["reason"] == "target") | (a["reason"] == "breakeven")).sum())),
                 share_time_exit=float((a["reason"] == "time").mean()),
                 gross_mean_r=float(a["r"].mean()), theory=dict(p_plus1R_first=0.5, p_target_given_1R=0.625, gross_mean_r=0.0))
    b = simulate_b2(m, s, k, d, c=ZERO)
    be_active = np.isin(b["reason"], ["breakeven", "main+runner_be", "main+runner_time"])
    res_b = dict(n=int(len(s)), p_plus1R_first=float((b["event"] == 1).sum() / (b["event"] >= 0).sum()),
                 p_4R_given_1R=float(b["hit4r"].sum() / max(1, be_active.sum())),
                 share_reaching_4R=float(b["hit4r"].mean()), gross_mean_r=float(b["r"].mean()),
                 theory=dict(p_plus1R_first=0.5, p_4R_given_1R=0.25, gross_mean_r=0.0))
    return dict(model_a_bracket=res_a, model_b_v2_bracket=res_b, note=f"{reached.mean():.3f} share not stopped before +1R")


def main():
    m, _ = load()
    sessions = [s for s in np.flatnonzero(m.tradeable) if m.split[s] in ("DEV", "VAL")]
    out = {"note": "GENERIC TEMPLATES (UNVERIFIED); zero-edge random entries with the trader's Model A bracket.",
           "L1_ladder": ladder(m, sessions), "P2": {}}
    print(json.dumps(out["L1_ladder"], indent=1), flush=True)
    for cname, costs in (("zero_cost", ZERO), ("base_costs", BASE)):
        for per in (1, 2):
            for contracts in (1, 2, 5):
                days, r = coinflip_days(m, sessions, costs, contracts, per_session=per)
                for rb, maxc in TEMPLATES:
                    key = f"{cname}|{per}/session|{contracts} NQ|{rb.name}"
                    worst = (np.abs(r.min()) * NQ_USD_PER_R * contracts)
                    if contracts > maxc or worst >= rb.mll:
                        out["P2"][key] = dict(feasible=False, reason=f"one stop (~${worst:,.0f}) >= max loss or > contract limit")
                        continue
                    x = lifecycle(days, rb)
                    x["gamblers_ruin_driftless"] = rb.mll / (rb.mll + rb.target)
                    x["feasible"] = True
                    out["P2"][key] = x
                    print(key, {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in x.items()}, flush=True)
    json.dump(out, open(OUT / "p2_results.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
