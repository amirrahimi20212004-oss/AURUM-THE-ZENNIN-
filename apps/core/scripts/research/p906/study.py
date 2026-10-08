"""P906 — falsification runs. `python study.py <stage>`.

    reprice     P905's headline accounts re-priced on Registry v2
    thresholds  Phase 5: required net edge per account, policy and target
    stress      Phase 6: parameter-draw Monte Carlo, four scenarios
    levers      Phase 7: lever ranking at the P906 base case

Policies
--------
P905  each account's own P905 ECAV-optimal cell (fair to P905).
ADM1/ADM3  the admissible shape under the quoted conduct rules, with one
      or three trades a day; ADM is the better of the two at each edge.
"""

from __future__ import annotations

import json
import random
import sys
from dataclasses import replace
from itertools import pairwise
from multiprocessing import Pool
from pathlib import Path

import conduct
import engine as E  # noqa: N812
import friction as F  # noqa: N812
from registry import AVAILABLE, BY_KEY2

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p906"
H = 252
EDGES = (-0.15, -0.10, -0.075, -0.05, -0.035, -0.02, -0.01, 0.0, 0.01,
         0.02, 0.035, 0.05, 0.075, 0.10)


# P905's confirmed ECAV-optimal cell per account (sweep.json, N=10,000):
# (k_eval, k_funded, win rate, trades a day). New products take their
# nearest P905 analogue.
P905_CFG = {
    "fn_rapid_50k": (3, 8, 0.7, 3), "ftmo_2step_100k": (12, 4, 0.3, 1),
    "ftmo_1step_100k": (4, 12, 0.5, 1), "topstep_50k_std": (4, 12, 0.5, 3),
    "topstep_50k_noact": (4, 12, 0.5, 3), "apex_50k_eod": (3, 8, 0.3, 3),
    "mffu_rapid_50k": (3, 4, 0.3, 1), "fn_flex_50k": (3, 8, 0.7, 3),
    "fn_direct_50k": (3, 4, 0.7, 1),
}


def p905(g):
    ke, kf, w, n = P905_CFG[g.key]
    return {"k_eval": ke, "k_funded": kf}, w, n


def _adm(g, n):
    """Admissible under the quoted conduct rules: FTMO <= 1.5% of balance
    per trade (k >= 7), futures <= 20% of drawdown (k >= 5); funded risk
    drawdown/10, but large enough (20% headroom) that one 1 R winner clears the firm's
    winning-day minimum (Flex $200, Topstep $150, Apex $250)."""
    ke = 7 if g.firm == "FTMO" else 5
    kf = 10.0
    if g.win_thr:
        kf = min(kf, int(0.8 * g.f_dd / g.win_thr))
    return {"k_eval": ke, "k_funded": kf}, 0.5, n


def adm1(g):
    return _adm(g, 1)


def adm3(g):
    return _adm(g, 3)


POL = {"P905": p905, "ADM1": adm1, "ADM3": adm3}


def spec(label, keys, pol_name, e, N, seed, budget=1000.0, single=False,
         extra=None, overrides=None, w=None, rho_a=1.0):
    g0 = BY_KEY2[keys[0]]
    pol, w0, n = POL[pol_name](g0)
    pol = dict(pol, budget=budget, **(extra or {}))
    if single:
        pol.update(budget=g0.fee + g0.activation, restart=False)
    return {"label": label, "slots": keys, "pol": pol,
            "stream": (w or w0, e, n), "N": N, "seed": seed,
            "overrides": overrides or {}, "rho_a": rho_a}


def job(sp):
    slots = []
    for k in sp["slots"]:
        g = BY_KEY2[k]
        ov = sp["overrides"].get(k)
        slots.append(replace(g, **ov) if ov else g)
    w, e, n = sp["stream"]
    gen = E.Gen([E.stream_for(w, e, n=n)], rho_a=sp["rho_a"])
    paths = E.run(slots, gen, E.Policy(**sp["pol"]), H=H, N=sp["N"],
                  seed=sp["seed"])
    s = E.summarise(paths)
    s["denied"] = sum(p["denied"] for p in paths) / len(paths)
    return {"label": sp["label"], **s}


def pool(specs):
    with Pool(4) as p:
        return p.map(job, specs, chunksize=1)


# ------------------------------------------------------------ reprice
def reprice():
    from registry import P905_REGISTRY as R5
    pairs = [("fn_rapid_50k", (3, 8, 0.7, 3)), ("fn_flex_50k", (3, 8, 0.7, 3)),
             ("ftmo_1step_100k", (4, 12, 0.5, 1)),
             ("ftmo_2step_100k", (12, 4, 0.3, 1))]
    out = []
    for key, (ke, kf, w, n) in pairs:
        for tag, g in (("P905", R5.BY_KEY[key]), ("V2", BY_KEY2[key])):
            paths = E.run([g], E.Gen([E.stream_for(w, 0.0, n=n)]),
                          E.Policy(k_eval=ke, k_funded=kf, budget=1000.0),
                          H=H, N=6000, seed=99)
            s = E.summarise(paths)
            out.append({"label": f"{tag}|{key}", **s})
    tp5 = R5.BY_KEY["topstep_50k"]
    for tag, g in (("P905", tp5), ("V2", BY_KEY2["topstep_50k_std"])):
        paths = E.run([g], E.Gen([E.stream_for(0.5, 0.0, n=3)]),
                      E.Policy(k_eval=4, k_funded=12, budget=1000.0),
                      H=H, N=6000, seed=99)
        out.append({"label": f"{tag}|topstep_50k", **E.summarise(paths)})
    return {"rows": out}


# ------------------------------------------------------------ thresholds
def thresholds():
    specs = []
    for g in [*AVAILABLE, BY_KEY2["fn_rapid_50k"]]:
        for pname in POL:
            for e in EDGES:
                specs.append(spec(f"PROG|{g.key}|{pname}|{e}", [g.key], pname,
                                  e, 2000, 17))
                specs.append(spec(f"ONE|{g.key}|{pname}|{e}", [g.key], pname,
                                  e, 3000, 18, single=True))
    rows = pool(specs)
    return {"rows": rows, "edges": EDGES}


def crossing(points, thr):
    """Smallest edge at which the metric reaches thr (linear interp)."""
    pts = sorted(points)
    if pts[0][1] >= thr:
        return f"<{pts[0][0]}"
    for (e1, m1), (e2, m2) in pairwise(pts):
        if m1 < thr <= m2:
            return round(e1 + (thr - m1) / (m2 - m1) * (e2 - e1), 4)
    return f">{pts[-1][0]}"


def threshold_map(rows):
    by = {}
    for r in rows:
        kind, key, pname, e = r["label"].split("|")
        by.setdefault((key, pname), {}).setdefault(kind, []).append((float(e), r))
    for key in {k for k, _ in by}:
        a, b = by.get((key, "ADM1")), by.get((key, "ADM3"))
        if a and b:
            comb = {}
            for kind in ("PROG", "ONE"):
                da, db = dict(a[kind]), dict(b[kind])
                comb[kind] = [(e, da[e] if da[e]["ecav"] >= db[e]["ecav"] else db[e])
                              for e in sorted(da)]
            by[(key, "ADM")] = comb
    out = {}
    for (key, pname), d in by.items():
        prog, one = d["PROG"], d["ONE"]
        out[f"{key}|{pname}"] = {
            "ECAV>0": crossing([(e, r["ecav"]) for e, r in prog], 0.0),
            "P90>=25%": crossing([(e, r["p_pay90"]) for e, r in prog], 0.25),
            "P90>=50%": crossing([(e, r["p_pay90"]) for e, r in prog], 0.50),
            "single account EV>0": crossing([(e, r["ecav"]) for e, r in one], 0.0),
            "payouts>fees on the median path": crossing(
                [(e, 1 - r["p_loss"]) for e, r in prog], 0.5),
        }
    return out


# ------------------------------------------------------------ stress
STRESS_KEYS = ("topstep_50k_std", "fn_flex_50k", "ftmo_2step_100k",
               "apex_50k_eod", "fn_direct_50k")
SCEN = {
    "best": {"gross": (0.0, 0.0), "delay": 2, "deny_x": 0.5, "ban": None,
             "fee": 1.0, "cons": None, "w": (0.5, 0.5)},
    "base": {"gross": (0.0, 0.0), "delay": 5, "deny_x": 1.0, "ban": 6,
             "fee": 1.0, "cons": None, "w": (0.45, 0.55)},
    "worst": {"gross": (-0.02, 0.0), "delay": 10, "deny_x": 1.5, "ban": 4,
              "fee": 1.25, "cons": 0.40, "w": (0.4, 0.6)},
    "catastrophic": {"gross": (-0.04, -0.01), "delay": 20, "deny_x": 2.0,
                     "ban": 2, "fee": 1.5, "cons": 0.30, "w": (0.35, 0.65)},
}
DRAWS = 40


def _risk_of(pname, g):
    pol, _, _ = POL[pname](g)
    return 1 / pol["k_eval"]


def adm_choice():
    """Per account, ADM1 or ADM3: the better programme ECAV at net edge
    -0.05 in thresholds.json (the grid point nearest the base friction)."""
    th = json.loads((OUT / "thresholds.json").read_text())
    best = {}
    for r in th["rows"]:
        kind, key, pname, e = r["label"].split("|")
        if kind != "PROG" or pname not in ("ADM1", "ADM3") \
                or abs(float(e) + 0.05) > 1e-9:
            continue
        if key not in best or r["ecav"] > best[key][1]:
            best[key] = (pname, r["ecav"])
    return {k: v[0] for k, v in best.items()}


def stress():
    choice = adm_choice()
    specs = []
    rng = random.Random(906)
    draws = {}
    for sc, P in SCEN.items():
        for i in range(DRAWS):
            fr = rng.uniform(*F.SCENARIO[sc])
            gross = rng.uniform(*P["gross"])
            w = rng.uniform(*P["w"])
            net = gross - fr
            draws[(sc, i)] = {"friction": fr, "gross": gross, "w": w}
            for key in STRESS_KEYS:
                g = BY_KEY2[key]
                ov = {"fee": g.fee * P["fee"],
                      "reset": (g.reset or g.fee) * P["fee"]}
                if P["cons"] is not None and g.f_consistency is None:
                    ov["f_consistency"] = P["cons"]
                for tag, pname in (("P905", "P905"), ("ADM", choice[key])):
                    risk = _risk_of(pname, g)
                    deny = min(0.95, conduct.per_claim_deny(g.firm, risk)
                               * P["deny_x"])
                    ban = P["ban"] if tag == "P905" else None
                    extra = {"deny_p": deny, "delay": P["delay"],
                             "ban_after": ban}
                    wd = w if tag == "ADM" else None
                    specs.append(spec(f"{sc}|{i}|{key}|{tag}", [key], pname,
                                      net, 500, 1000 + i, extra=extra,
                                      overrides={key: ov}, w=wd))
                    if tag == "ADM":
                        specs.append(spec(f"{sc}|{i}|{key}|ADM+0.02", [key],
                                          pname, net + 0.02, 500, 1000 + i,
                                          extra=extra, overrides={key: ov},
                                          w=wd))
    rows = pool(specs)
    return {"rows": rows, "draws": {f"{k[0]}|{k[1]}": v for k, v in draws.items()}}


# ------------------------------------------------------------ levers
def levers(base_key, others, choice):
    P = SCEN["base"]
    fr = sum(F.SCENARIO["base"]) / 2
    g = BY_KEY2[base_key]
    deny_adm = conduct.per_claim_deny(g.firm, _risk_of(choice[base_key], g))
    deny_aggr = conduct.per_claim_deny(g.firm, _risk_of("P905", g))
    ex = {"deny_p": deny_adm, "delay": P["delay"]}
    ex_aggr = {"deny_p": deny_aggr, "delay": P["delay"], "ban_after": P["ban"]}

    def mk(label, e=-fr, keys=None, pname=None, budget=1000.0, extra=None,
          overrides=None, rho_a=1.0):
        pname = pname or choice[(keys or [base_key])[0]]
        return spec(label, keys or [base_key], pname, e, 6000, 77,
                    budget=budget, extra=extra or ex, overrides=overrides,
                    rho_a=rho_a)

    specs = [mk("BASE"),
             mk("EDGE +0.01", e=-fr + 0.01), mk("EDGE +0.02", e=-fr + 0.02),
             mk("EDGE +0.05", e=-fr + 0.05),
             mk("FRICTION 0.06 -> 0.02 (execution)", e=-0.02),
             mk("SIZING P905 policy (with conduct risk)", pname="P905",
               extra=ex_aggr),
             mk("BUDGET x2", budget=2000.0),
             mk("ACCOUNTS x3 copy (rho 1)", keys=[base_key] * 3, budget=3000.0),
             mk("ACCOUNTS x3 distinct streams (rho 0.5)", keys=[base_key] * 3,
               budget=3000.0, rho_a=0.5),
             mk("CONSISTENCY removed", overrides={base_key: {
                 "eval_consistency": None, "f_consistency": None}})]
    for k in others:
        specs.append(mk(f"ACCOUNT {k}", keys=[k]))
    rows = pool(specs)
    return {"base_key": base_key, "friction": fr, "rows": rows}


# ------------------------------------------------------------ checks
def checks():
    """Base-case cells behind the $1,000 answer, with conduct priced at
    the stage that carries the larger risk (funded for FTMO 2-Step's P905
    cell, whose funded risk is 2.5% of balance)."""
    fr = sum(F.SCENARIO["base"]) / 2
    cells = [
        ("MFFU P905", "mffu_rapid_50k", 3, 4, 0.3, 1, 1 / 3, 6),
        ("FTMO 1-Step P905", "ftmo_1step_100k", 4, 12, 0.5, 1, 0.25, 6),
        ("FTMO 1-Step k10/k10", "ftmo_1step_100k", 10, 10, 0.5, 1, 0.10, None),
        ("FTMO 1-Step k7/k7", "ftmo_1step_100k", 7, 7, 0.5, 1, 1 / 7, None),
        ("FTMO 1-Step k10/k7", "ftmo_1step_100k", 10, 7, 0.5, 1, 1 / 7, None),
        ("FTMO 2-Step P905 (funded 2.5%)", "ftmo_2step_100k", 12, 4, 0.3, 1,
         0.25, 6),
        ("FTMO 2-Step k12/k7 w0.3", "ftmo_2step_100k", 12, 7, 0.3, 1, 1 / 7, None),
        ("FTMO 2-Step k7/k7 w0.5", "ftmo_2step_100k", 7, 7, 0.5, 1, 1 / 7, None),
        ("FTMO 2-Step k12/k7 w0.5", "ftmo_2step_100k", 12, 7, 0.5, 1, 1 / 7, None),
    ]
    specs = []
    for label, key, ke, kf, w, n, risk, ban in cells:
        deny = conduct.per_claim_deny(BY_KEY2[key].firm, risk)
        specs.append({"label": label, "slots": [key],
                      "pol": {"k_eval": ke, "k_funded": kf, "budget": 1000.0,
                              "deny_p": deny, "delay": 5, "ban_after": ban},
                      "stream": (w, -fr, n), "N": 6000, "seed": 77,
                      "overrides": {}, "rho_a": 1.0})
    return {"friction": fr, "rows": pool(specs)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    st = sys.argv[1]
    if st == "reprice":
        res = reprice()
    elif st == "thresholds":
        res = thresholds()
        res["map"] = threshold_map(res["rows"])
    elif st == "stress":
        res = stress()
    elif st == "levers":
        th = json.loads((OUT / "thresholds.json").read_text())
        fr = sum(F.SCENARIO["base"]) / 2
        choice = adm_choice()
        best, score = None, -1e18
        for r in th["rows"]:
            kind, key, pname, e = r["label"].split("|")
            if kind == "PROG" and pname == choice.get(key) \
                    and abs(float(e) + 0.05) < 1e-9 \
                    and BY_KEY2[key].available and r["ecav"] > score:
                best, score = key, r["ecav"]
        others = [g.key for g in AVAILABLE if g.key != best]
        res = levers(best, others, choice)
        res["adm_choice"] = choice
        res["note"] = f"base account chosen at net edge -0.05 (nearest grid point to -{fr})"
    elif st == "checks":
        res = checks()
    elif st == "conduct":
        res = conduct.summary()
    elif st == "friction":
        res = {"table": F.table(), "scenario": F.SCENARIO, "cases": F.CASES}
    else:
        raise SystemExit(st)
    (OUT / f"{st}.json").write_text(json.dumps(res, indent=1, default=str))
    print("wrote", st)


if __name__ == "__main__":
    main()
