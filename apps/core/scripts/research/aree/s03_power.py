"""S03 power and falsifier-battery simulation. SYNTHETIC DATA ONLY.

    python3 s03_power.py    # writes docs/evidence/aree/s03_power.json

Effect target: a correlation rho between the month-to-date signal and the
month-end last-hour return. It is standardized and fixed before any cost
assumption (MP-6). Same estimators as s03_month_end: OLS with Newey-West
lag 3; the month-end vs control difference on month-summed influence
functions; Holm k = 2; s02_core.falsifier_verdicts.

Synthetic structure (stated assumptions, not estimates):
* M months: 82 (ES.F 2016-03..2022) and 179 (SPY 2008-02..2022).
* 12 control days per month. A control-day signal is a partial
  month-to-date drift: corr 0.7 with that month's month-end signal.
* Scenario 'true': month-end y = -rho x + noise; control y independent.
* Scenario 'generic': EVERY day's last hour reverses the signal by the
  same rho. Claim B must then NOT come out CONSISTENT.
* Variants: correlation 0.6 with the primary noise. Episodes: 13% of
  months removed. Quarter-ends: 1 in 3 months.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import s02_core as c2

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
LAG, K_CTRL, REPS = 3, 12, 1500


def p_one(t: float) -> float:
    return 0.5 * math.erfc(-t / math.sqrt(2))


def sim(m: int, rho: float, generic: bool, rng: random.Random) -> dict[str, bool]:
    s = math.sqrt(1 - rho * rho)
    x = [rng.gauss(0, 1) for _ in range(m)]
    e = [rng.gauss(0, 1) for _ in range(m)]
    y = [-rho * a + s * b for a, b in zip(x, e, strict=True)]
    cx, cy, cm = [], [], []
    for j in range(m):
        for _ in range(K_CTRL):
            xc = 0.7 * x[j] + math.sqrt(0.51) * rng.gauss(0, 1)
            cx.append(xc)
            cy.append((-rho * xc + s * rng.gauss(0, 1)) if generic else rng.gauss(0, 1))
            cm.append(j)
    a1 = c2.ols_hac([[1.0, v] for v in x], y, LAG)
    b1, p1 = c2.slope_influence(x, y)
    b0, p0 = c2.slope_influence(cx, cy)
    agg0 = [0.0] * m
    for j, p in zip(cm, p0, strict=True):
        agg0[j] += p
    t_b1 = (b1 - b0) / math.sqrt(
        c2.nw_var([a - b for a, b in zip(p1, agg0, strict=True)], LAG)
    )
    t_ctrl = b0 / math.sqrt(c2.nw_var(agg0, LAG))
    pa, pb = p_one(a1["t"][1]), p_one(t_b1)
    lo = min(pa, pb)
    ha = min(1, 2 * pa) if pa == lo else max(min(1, 2 * lo), pa)
    hb = min(1, 2 * pb) if pb == lo else max(min(1, 2 * lo), pb)
    lag = c2.ols_hac([[1.0, v] for v in x[:-1]], y[1:], LAG)["t"][1]
    keep = rng.sample(range(m), int(m * 0.87))
    bx, _ = c2.slope_influence([x[i] for i in keep], [y[i] for i in keep])
    neg = 0
    for _ in range(6):
        ev = [0.6 * a + 0.8 * rng.gauss(0, 1) for a in e]
        bv, _ = c2.slope_influence(
            x, [-rho * a + s * b for a, b in zip(x, ev, strict=True)]
        )
        neg += bv < 0
    pos = [i for i in range(m) if x[i] > 0]
    ng = [i for i in range(m) if x[i] <= 0]
    tp = c2.ols_hac([[1.0, x[i]] for i in pos], [y[i] for i in pos], LAG)["t"][1]
    tn = c2.ols_hac([[1.0, x[i]] for i in ng], [y[i] for i in ng], LAG)["t"][1]
    qs = sorted(x)
    lo_c, hi_c = qs[int(m * 0.2)], qs[int(m * 0.8)]
    ext = [i for i in range(m) if x[i] < lo_c or x[i] >= hi_c]
    tc = c2.ols_hac(
        [[1.0, 1.0 if x[i] >= hi_c else 0.0] for i in ext], [y[i] for i in ext], LAG
    )["t"][1]
    q = [1.0 if i % 3 == 0 else 0.0 for i in range(m)]
    tq = c2.ols_hac([[1.0, q[i], x[i], x[i] * q[i]] for i in range(m)], y, LAG)["t"][3]
    v = c2.falsifier_verdicts(
        {
            "lag_t": lag,
            "placebo_t": t_ctrl,
            "beta_excl": bx,
            "variants_negative": neg,
            "t_pos_side": tp,
            "t_neg_side": tn,
            "extreme_contrast_t": tc,
            "equity_leg_t": 0.0,
            "bond_leg_t": 0.0,
            "gamma_t": tq,
        }
    )
    battery = not any(v.values())
    return {
        "A1": ha < 0.05,
        "B1": hb < 0.05,
        "battery": battery,
        "claim_B_consistent": ha < 0.05 and hb < 0.05 and battery,
    }


def main() -> None:
    rng = random.Random(3003)
    out: dict[str, object] = {"reps": REPS}
    for m in (82, 179):
        for generic in (False, True):
            for rho in (0.0, 0.15, 0.27, 0.40) if not generic else (0.15, 0.27):
                acc: dict[str, int] = {}
                for _ in range(REPS):
                    for k, val in sim(m, rho, generic, rng).items():
                        acc[k] = acc.get(k, 0) + val
                key = f"M={m} {'generic' if generic else 'true'} rho={rho:.2f}"
                out[key] = {k: round(val / REPS, 3) for k, val in acc.items()}
                print(key, out[key])
    for m in (82, 179):
        out[f"analytic_mde_rho_M={m}"] = (1.959964 + 0.841621) / math.sqrt(m)
    (EV / "s03_power.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
