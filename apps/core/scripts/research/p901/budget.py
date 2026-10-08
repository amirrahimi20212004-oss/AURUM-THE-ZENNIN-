# ruff: noqa: SIM115
"""P901 — what the restart budget is worth: one account vs $500 vs unlimited."""
import json
import sys
from multiprocessing import Pool

sys.path.insert(0, "apps/core/scripts/research/p901")
import stress as T  # noqa: N812

BUDGETS = {"one account ($79.99)": T.VENUE.fee, "$250": 250.0,
           "$500 (playbook)": 500.0, "unlimited": None}


def one(args):
    scen, budget, k, n = args
    r = T.S.campaign(T.BASE, T.VENUE, T.S.Plan(0.02), T.GROSS[scen],
                     paths=n, budget=budget, seed=903_000 + 53 * k)
    return r["p_payout"], r["mean_fees"], n


def main():
    out = {}
    with Pool(4) as pool:
        for scen in T.SCENARIOS:
            for name, b in BUDGETS.items():
                parts = pool.map(one, [(scen, b, k, 25_000)
                                       for k in range(4)])
                n = sum(p[2] for p in parts)
                p = sum(p[0] * p[2] for p in parts) / n
                f = sum(p[1] * p[2] for p in parts) / n
                out[f"{scen}|{name}"] = {"p_payout": p, "mean_fees": f}
                print(f"{scen} {name:22s} P {p:.4f}  fees ${f:.0f}",
                      flush=True)
    json.dump(out, open(T.OUT / "p901_budget.json", "w"), indent=1)


if __name__ == "__main__":
    main()
