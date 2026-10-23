"""S02 power and gate-satisfiability analysis. SYNTHETIC DATA ONLY.

    python3 s02_power.py    # writes docs/evidence/aree/s02_power.json

No market data is read. The effect target is a correlation rho between the
month-to-date stock-bond signal and the next-window spread return. It is
fixed in standardized units, independent of any cost assumption (MP-6).

For each true rho it estimates, by Monte Carlo with the same estimators
S02 uses (OLS + Newey-West lag 3; the influence-function difference test;
Holm k = 2):
* power of A1 (slope < 0) and B1 (month-end slope < placebo slope);
* how often each falsifier FIRES WHEN THE MECHANISM IS TRUE (a false kill),
  and how often the whole battery passes. This is the gate-satisfiability
  check (MP-1): a battery that kills true effects is mis-designed.
* how often A1 passes when rho = 0 (size).

Scenario 'generic_reversal': the placebo window carries the SAME effect,
i.e. a stock-bond reversal that is not month-end specific. Claim B
must then NOT come out CONSISTENT.

Design history: the first draft gated falsifiers on point-estimate signs
(e.g. Spearman of 5 quintile means <= -0.7). With a true rho 0.15 that
battery passed only 33% of the time, so it would kill a true mechanism.
It was replaced by significance-based falsifiers (s02_core.T_FALSIFY)
before any market data was used.

Synthetic structure (stated assumptions, not estimates):
* n = 179 months, 59 quarter-ends; the placebo signal correlates 0.68 with
  the month-end signal (MTD to session 7 vs MTD to session about 15).
* Variants: correlation 0.6 with the primary noise, same rho.
* Legs: the spread effect is split equally between the equity and bond
  legs; each leg has noise SD 0.8 of the spread's.
* Episodes: 27 of 179 months removed at random.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import s02_core as C  # noqa: N812

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
N, NQ, R_PL, LAG, REPS = 179, 59, 0.68, 3, 2000


def p_one(t: float) -> float:
    return 0.5 * math.erfc(-t / math.sqrt(2))


def sim(rho: float, rng: random.Random, rho_pl: float = 0.0) -> dict[str, bool]:
    x = [rng.gauss(0, 1) for _ in range(N)]
    s = math.sqrt(1 - rho * rho)
    e = [rng.gauss(0, 1) for _ in range(N)]
    y = [-rho * a + s * b for a, b in zip(x, e, strict=True)]
    xp = [R_PL * a + math.sqrt(1 - R_PL**2) * rng.gauss(0, 1) for a in x]
    yp = [-rho_pl * a + math.sqrt(1 - rho_pl**2) * rng.gauss(0, 1) for a in xp]
    a1 = C.ols_hac([[1.0, v] for v in x], y, LAG)
    b_me, psi_me = C.slope_influence(x, y)
    b_pl, psi_pl = C.slope_influence(xp, yp)
    t_b1 = (b_me - b_pl) / math.sqrt(
        C.nw_var([a - b for a, b in zip(psi_me, psi_pl, strict=True)], LAG)
    )
    t_pl = b_pl / math.sqrt(C.nw_var(psi_pl, LAG))
    pa, pb = p_one(a1["t"][1]), p_one(t_b1)
    lo, hi = sorted([pa, pb])
    holm_lo, holm_hi = min(1, 2 * lo), max(min(1, 2 * lo), hi)
    a1_pass = (holm_lo if pa <= pb else holm_hi) < 0.05
    b1_pass = (holm_lo if pb < pa else holm_hi) < 0.05
    # falsifier statistics, then the shared verdict function
    lag = C.ols_hac([[1.0, v] for v in x[:-1]], y[1:], LAG)
    keep = rng.sample(range(N), N - 27)
    bx, _ = C.slope_influence([x[i] for i in keep], [y[i] for i in keep])
    neg = 0
    for _ in range(6):
        ev = [0.6 * a + 0.8 * rng.gauss(0, 1) for a in e]
        bv, _ = C.slope_influence(
            x, [-rho * a + s * b for a, b in zip(x, ev, strict=True)]
        )
        neg += bv < 0
    pos = [i for i in range(N) if x[i] > 0]
    ng = [i for i in range(N) if x[i] <= 0]
    tp = C.ols_hac([[1.0, x[i]] for i in pos], [y[i] for i in pos], LAG)["t"][1]
    tn = C.ols_hac([[1.0, x[i]] for i in ng], [y[i] for i in ng], LAG)["t"][1]
    qs = sorted(x)
    lo_c, hi_c = qs[int(N * 0.2)], qs[int(N * 0.8)]
    ext = [i for i in range(N) if x[i] < lo_c or x[i] >= hi_c]
    tc = C.ols_hac(
        [[1.0, 1.0 if x[i] >= hi_c else 0.0] for i in ext], [y[i] for i in ext], LAG
    )["t"][1]
    leq = [-0.5 * rho * a + 0.8 * rng.gauss(0, 1) for a in x]
    lbd = [0.5 * rho * a + 0.8 * rng.gauss(0, 1) for a in x]
    teq = C.ols_hac([[1.0, v] for v in x], leq, LAG)["t"][1]
    tbd = C.ols_hac([[1.0, v] for v in x], lbd, LAG)["t"][1]
    q = [1.0 if i < NQ else 0.0 for i in range(N)]
    rq = C.ols_hac([[1.0, q[i], x[i], x[i] * q[i]] for i in range(N)], y, LAG)
    v = C.falsifier_verdicts(
        {
            "lag_t": lag["t"][1],
            "placebo_t": t_pl,
            "beta_excl": bx,
            "variants_negative": neg,
            "t_pos_side": tp,
            "t_neg_side": tn,
            "extreme_contrast_t": tc,
            "equity_leg_t": teq,
            "bond_leg_t": tbd,
            "gamma_t": rq["t"][3],
        }
    )
    out = {"A1": a1_pass, "B1": b1_pass}
    out.update({k: not fired for k, fired in v.items()})  # True = falsifier passes
    out["battery"] = not any(v.values())
    out["claim_B_consistent"] = a1_pass and b1_pass and out["battery"]
    return out


def main() -> None:
    rng = random.Random(2002)
    out: dict[str, object] = {
        "assumptions": __doc__.split("Synthetic structure")[1].strip(),
        "reps": REPS,
        "n_months": N,
    }
    for rho in (0.0, 0.10, 0.15, 0.20, 0.27):
        acc: dict[str, int] = {}
        for _ in range(REPS):
            for k, v in sim(rho, rng).items():
                acc[k] = acc.get(k, 0) + v
        out[f"rho={rho:.2f}"] = {k: v / REPS for k, v in acc.items()}
        print(rho, {k: round(v / REPS, 3) for k, v in acc.items()})
    for rho in (0.15, 0.27):
        acc = {}
        for _ in range(REPS):
            for k, v in sim(rho, rng, rho_pl=rho).items():
                acc[k] = acc.get(k, 0) + v
        out[f"generic_reversal_rho={rho:.2f}"] = {k: v / REPS for k, v in acc.items()}
        print("generic", rho, {k: round(v / REPS, 3) for k, v in acc.items()})
    z = 1.959964 + 0.841621
    out["analytic_mde_rho_A1_holm_alpha_0.025"] = z / math.sqrt(N)
    (EV / "s02_power.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
