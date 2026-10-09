"""P910 Phase 4 — FTMO 1-Step 100K risk-level audit on the P906 engine.

Frozen in 01-preregistration.md: risk 0.25/0.50/1.00/1.40% of initial
balance (1.40% only if no rule forbids it -- none found, 00 audit), the
same risk in evaluation and funded stages, net-edge scenarios
-0.10/-0.06/-0.03/0/+0.02 R, a mixture row whose edge is drawn ONCE per
path and shared by every ticket in it (rebuys are not independent),
$1,000 budget, N 5,000, seed 910, H 252, payout delay 5, review denial
from P906's JUDGEMENT table. Rows also re-run P909's mixed 1.43%/1.0%.

The edge scenarios are conditional inputs, not estimates. A positive EV
at a non-positive edge is the payout option (losses capped at the fee,
payouts uncapped), not evidence of anything a trader can do.
"""

from __future__ import annotations

import importlib.util
import json
import math
import random
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve()
P906 = HERE.parents[1] / "p906"
OUT = HERE.parents[5] / "docs" / "evidence" / "p910"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


E = _load("p906_engine", P906 / "engine.py")
R = _load("p906_registry", P906 / "registry.py")
C = _load("p906_conduct", P906 / "conduct.py")

G = R.BY_KEY2["ftmo_1step_100k"]
# Rule sensitivity: FTMO lists the 50% Best Day objective for the 1-Step
# product; whether it gates rewards on the FTMO Account is UNKNOWN.
G_BESTDAY = replace(G, key="ftmo_1step_100k_bestday_funded", f_consistency=0.50)
RISKS = (0.0025, 0.005, 0.010, 0.014)
EDGES = (-0.10, -0.06, -0.03, 0.0, 0.02)
MIX = (EDGES, (0.20, 0.30, 0.30, 0.15, 0.05))
N, SEED, H, DELAY, BUDGET = 5_000, 910, 252, 5, 1_000.0


def k_of(risk, dd=G.eval_dd / G.size):
    return dd / risk


def policy(ke, kf, reinvest):
    deny = C.per_claim_deny("FTMO", 1 / ke)
    return E.Policy(k_eval=ke, k_funded=kf, budget=BUDGET, restart=True,
                    reinvest=reinvest, deny_p=deny, delay=DELAY)


def eval_outcome(g, gen, pol, rng):
    """First ticket only: 'pass', 'breach' or 'open' after H days."""
    a = E.Acct(g, pol)
    for _ in range(H):
        ev, _ = a.step(gen.day(rng, 1)[0])
        if ev in ("pass", "funded"):
            return "pass"
        if ev in ("breach", "expire"):
            return "breach"
    return "open"


def cell(spec):
    label, g_key, ke, kf, edge, reinvest = spec
    g = G if g_key == G.key else G_BESTDAY
    pol = policy(ke, kf, reinvest)
    gens = {e: E.Gen([E.stream_for(0.5, e, n=1)]) for e in EDGES}
    rng = random.Random(SEED)
    paths, ev = [], {"pass": 0, "breach": 0, "open": 0}
    for _ in range(N):
        e = edge if edge != "mix" else rng.choices(MIX[0], MIX[1])[0]
        paths.append(E.program([g], gens[e], pol, H, rng))
    rng2 = random.Random(SEED + 1)
    for _ in range(N):
        e = edge if edge != "mix" else rng2.choices(MIX[0], MIX[1])[0]
        ev[eval_outcome(g, gens[e], pol, rng2)] += 1
    s = E.summarise(paths)
    return {
        "label": label, "account": g.key, "k_eval": ke, "k_funded": kf,
        "risk_eval_pct": 100 * G.eval_dd / G.size / ke,
        "risk_funded_pct": 100 * G.f_dd / G.size / kf,
        "edge": edge, "reinvest": reinvest, "deny_p": pol.deny_p,
        "p_breach_first_eval": ev["breach"] / N, "p_pass_first_eval": ev["pass"] / N,
        "p_open_first_eval_12m": ev["open"] / N,
        "p_first_payout_12m": s["p_pay"],
        "p_repeat_3plus": sum(1 for p in paths if p["npay"] >= 3) / N,
        "ev_net_usd": s["ecav"], "ev_se": s["ecav_se"],
        "fees_usd": s["fees"], "attempts": sum(p["attempts"] for p in paths) / N,
        "p_net_loss": s["p_loss"], "net_p10": s["net_p10"], "net_p90": s["net_p90"],
        "payouts_per_yr": s["payouts_yr"],
    }


def specs():
    out = []
    for r in RISKS:
        k = k_of(r)
        for e in (*EDGES, "mix"):
            out.append((f"{100 * r:.2f}%", G.key, k, k, e, False))
        out.append((f"{100 * r:.2f}%", G.key, k, k, "mix", True))
    for e in (*EDGES, "mix"):
        out.append(("P909 1.43%/1.0%", G.key, 7.0, 10.0, e, False))
    for e in (-0.06, 0.0, "mix"):
        out.append(("1.00% + funded best-day", G_BESTDAY.key, 10.0, 10.0, e, False))
    return out


def main():
    with Pool(4) as p:
        rows = p.map(cell, specs())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "risk_audit.json").write_text(json.dumps(
        {"config": {"N": N, "seed": SEED, "H": H, "delay": DELAY, "budget": BUDGET,
                    "fee": G.fee, "edges": EDGES, "mixture": MIX,
                    "risks": RISKS},
         "rows": rows}, indent=1))
    for r in rows:
        print(f"{r['label']:24s} e={r['edge']!s:5s} re={int(r['reinvest'])} "
              f"brch {r['p_breach_first_eval']:.3f} pass {r['p_pass_first_eval']:.3f} "
              f"open {r['p_open_first_eval_12m']:.3f} pay {r['p_first_payout_12m']:.3f} "
              f"rep {r['p_repeat_3plus']:.3f} EV {r['ev_net_usd']:7.0f}±{r['ev_se']:4.0f} "
              f"loss {r['p_net_loss']:.2f}")


if __name__ == "__main__":
    assert math.isclose(k_of(0.014), 10 / 1.4)
    main()
