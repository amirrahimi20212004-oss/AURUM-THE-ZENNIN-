# ruff: noqa: SIM115
"""P900 driver. Usage: run.py part2 | part3 | consist | mae_sweep |
mae_rules RISK | mae_stack RISK CAP.

Reads P834's grid cache and mae.py's output from the scratch
directory named in L; both are rebuilt by p834/grid.py and mae.py.
"""
import json
import pickle
import statistics as st
import sys

sys.path.insert(0, 'apps/core/scripts/research/p900')
import sim as S  # noqa: N812

L = "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/"
G = pickle.load(open(L + "p834/grid.pkl", "rb"))
SP = json.load(open("docs/evidence/p831/p831_atlas.json"))[
    "01_friction_inventory"]["measured_spreads_bp"]


def cell(sym, om, mult):
    rs = sorted((r for r in G if r["sym"] == sym and r["or_min"] == om),
                key=lambda r: r["day"])
    px = st.median(r["entry"] for r in rs[-250:])
    return S.Cell(f"{sym}/{om}", [r["r"] for r in rs],
                  [r["stop_bp"] for r in rs], SP[sym], px, mult)


FN = S.Venue("FundedNext Rapid Pro 50K", 50_000, 79.99, ((0.06, 1),),
             0.04, True, None, 1, 0.005, 0.90, False)
FTMO = S.Venue("FTMO 100K 2-Step", 100_000, 540.0, ((0.10, 4), (0.05, 4)),
               0.10, False, 0.05, 10, 0.0025, 0.80, True)
CELLS = {"MES/30": (cell("ES.F", 30, 5.0), FN),
         "MES/60": (cell("ES.F", 60, 5.0), FN),
         "US2000/60": (cell("US2000/USD", 60, 0.0), FTMO),
         "US500/30": (cell("SPX500/USD", 30, 0.0), FTMO)}
G_SCEN = {"low": -0.0077, "central": 0.0, "high": 0.0077}
RISKS = (0.0025, 0.005, 0.0075, 0.01)
out = {"part2": {}, "part2_window": {}}
mode = sys.argv[1] if len(sys.argv) > 1 else "part2"

if mode == "part2":
    for cname, (c, v) in CELLS.items():
        for gname, g in G_SCEN.items():
            for rk in RISKS:
                a = S.single(c, v, S.Plan(rk), g, paths=3000, horizon=2000)
                w = S.campaign(c, v, S.Plan(rk), g, paths=3000,
                               budget=v.fee)          # one account, 64 days
                key = f"{cname}|{gname}|{rk}"
                out["part2"][key] = a
                out["part2_window"][key] = w
                print(f"{cname:10s} {gname:8s} risk {rk:.4f}  "
                      f"pass {a['pass_eval']:.3f} paid {a['paid']:.3f} "
                      f"evalbreach {a['eval_breach']:.3f} "
                      f"evalexp {a['eval_expire']:.3f} "
                      f"fundbreach {a['funded_breach']:.3f}  "
                      f"| 64d paid {w['p_payout']:.3f} "
                      f"med day {w['median_day_to_payout']}", flush=True)
    json.dump(out, open(L + "p900_part2.json", "w"), indent=1)

if mode == "part3":
    c, v = CELLS["MES/30"]
    res = {}
    print("RISK SWEEP, MES/30 at FundedNext Rapid Pro 50K")
    print(f"{'risk':>6s} {'g':>8s} {'1 acct':>7s} {'$500 budget':>11s} "
          f"{'fees':>6s} {'$payout':>8s} {'med day':>7s} {'unlim':>6s}")
    for gname, g in G_SCEN.items():
        for rk in (0.005, 0.0075, 0.01, 0.0125, 0.015, 0.02, 0.025, 0.03):
            one = S.campaign(c, v, S.Plan(rk), g, paths=3000, budget=v.fee)
            bud = S.campaign(c, v, S.Plan(rk), g, paths=3000, budget=500)
            un = S.single(c, v, S.Plan(rk), g, paths=3000, horizon=2000)
            res[f"{gname}|{rk}"] = {"one": one, "budget500": bud,
                                    "unlimited": un}
            print(f"{rk:6.4f} {gname:>8s} {one['p_payout']:7.3f} "
                  f"{bud['p_payout']:11.3f} {bud['mean_fees']:6.0f} "
                  f"{bud['mean_payout_usd']:8.0f} "
                  f"{bud['median_day_to_payout']!s:>7s} "
                  f"{un['paid']:6.3f}", flush=True)
    json.dump(res, open(L + "p900_part3.json", "w"), indent=1)

if mode == "rules":
    c, v = CELLS["MES/30"]
    rk = float(sys.argv[2])
    res = {}
    plans = {"constant": S.Plan(rk),
             "ratchet 70%": S.Plan(rk, ratchet_at=0.7),
             "ratchet 50%": S.Plan(rk, ratchet_at=0.5),
             "weekly stop 2R": S.Plan(rk, weekly_stop_r=2),
             "weekly stop 3R": S.Plan(rk, weekly_stop_r=3),
             "monthly stop 4R": S.Plan(rk, monthly_stop_r=4),
             "monthly stop 6R": S.Plan(rk, monthly_stop_r=6)}
    for gname, g in G_SCEN.items():
        for pn, pl in plans.items():
            a = S.campaign(c, v, pl, g, paths=4000, budget=500)
            res[f"{gname}|{pn}"] = a
            print(f"{gname:8s} {pn:16s} P(payout, 64d, $500) "
                  f"{a['p_payout']:.3f}  fees {a['mean_fees']:.0f}",
                  flush=True)
    json.dump(res, open(L + f"p900_rules_{rk}.json", "w"), indent=1)

if mode == "stack":
    c, v = CELLS["MES/30"]
    rk = float(sys.argv[2])
    res = {}
    for gname, g in G_SCEN.items():
        for n in (1, 3, 5, 10):
            for stag in (0, 5):
                if n == 1 and stag:
                    continue
                a = S.campaign(c, v, S.Plan(rk), g, paths=3000,
                               accounts=n, stagger=stag)
                res[f"{gname}|{n}|{stag}"] = a
                print(f"{gname:8s} N {n:2d} stagger {stag}  "
                      f"P(>=1 payout) {a['p_payout']:.3f}  "
                      f"fees {a['mean_fees']:6.0f}  "
                      f"payout $ {a['mean_payout_usd']:7.0f}  "
                      f"med day {a['median_day_to_payout']}", flush=True)
    json.dump(res, open(L + f"p900_stack_{rk}.json", "w"), indent=1)

if mode == "consist":
    import dataclasses
    c, v0 = CELLS["MES/30"]
    res = {}
    print("CONSISTENCY-CAP SENSITIVITY, MES/30, central g, $500 budget, 64d")
    print(f"{'cap':>6s} " + " ".join(f"{r:>7.4f}" for r in
                                      (0.0075, 0.01, 0.015, 0.02, 0.03)))
    for cap in (None, 0.5, 0.4, 0.3):
        v = dataclasses.replace(v0, consistency=cap)
        row = []
        for rk in (0.0075, 0.01, 0.015, 0.02, 0.03):
            a = S.campaign(c, v, S.Plan(rk), 0.0, paths=3000, budget=500)
            u = S.single(c, v, S.Plan(rk), 0.0, paths=3000, horizon=2000)
            res[f"{cap}|{rk}"] = {"budget": a, "single": u}
            row.append(a["p_payout"])
        print(f"{cap!s:>6s} " + " ".join(f"{x:7.3f}" for x in row),
              flush=True)
    json.dump(res, open(L + "p900_consist.json", "w"), indent=1)

if mode == "fit":
    import dataclasses
    c, v0 = CELLS["MES/30"]
    res = {}
    for cap in (None, 0.4):
        v = dataclasses.replace(v0, consistency=cap)
        for rk in (0.01, 0.015, 0.02, 0.025, 0.03):
            for fit in (False, True):
                a = S.campaign(c, v, S.Plan(rk, fit_floor=fit), 0.0,
                               paths=3000, budget=500)
                o = S.campaign(c, v, S.Plan(rk, fit_floor=fit), 0.0,
                               paths=3000, budget=v.fee)
                res[f"{cap}|{rk}|{fit}"] = {"budget": a, "one": o}
                print(f"cap {cap!s:4s} risk {rk:.3f} fit {fit!s:5s}  "
                      f"$500: {a['p_payout']:.3f} (fees {a['mean_fees']:.0f}"
                      f", day {a['median_day_to_payout']})  one acct: "
                      f"{o['p_payout']:.3f}", flush=True)
    json.dump(res, open(L + "p900_fit.json", "w"), indent=1)

if mode == "abandon":
    import dataclasses
    c, v0 = CELLS["MES/30"]
    res = {}
    for cap in (None, 0.5, 0.4):
        v = dataclasses.replace(v0, consistency=cap)
        for gname, g in G_SCEN.items():
            for rk in (0.01, 0.015, 0.02, 0.025, 0.03):
                a = S.campaign(c, v, S.Plan(rk, abandon=True), g,
                               paths=3000, budget=500)
                o = S.campaign(c, v, S.Plan(rk, abandon=True), g,
                               paths=3000, budget=v.fee)
                u = S.single(c, v, S.Plan(rk, abandon=True), g,
                             paths=3000, horizon=2000)
                res[f"{cap}|{gname}|{rk}"] = {"budget": a, "one": o,
                                              "single": u}
                print(f"cap {cap!s:4s} {gname:8s} risk {rk:.3f}  "
                      f"$500: {a['p_payout']:.3f} fees {a['mean_fees']:3.0f}"
                      f" day {a['median_day_to_payout']}  | 1 acct 64d "
                      f"{o['p_payout']:.3f} | per attempt {u['paid']:.3f}",
                      flush=True)
    json.dump(res, open(L + "p900_abandon.json", "w"), indent=1)

if mode.startswith("mae"):
    import dataclasses
    M = pickle.load(open(L + "p900_es30_mae.pkl", "rb"))
    es = CELLS["MES/30"][0]
    C = S.Cell("MES/30+MAE", [x["r"] for x in M], [x["stop_bp"] for x in M],
               es.spread_bp, es.price, 5.0, mae=[x["mae"] for x in M])
    v0 = CELLS["MES/30"][1]
    res = {}
    if mode == "mae_sweep":
        for cap in (None, 0.5, 0.4):
            v = dataclasses.replace(v0, consistency=cap)
            for gname, g in G_SCEN.items():
                for rk in (0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015,
                           0.02, 0.025, 0.03):
                    a = S.campaign(C, v, S.Plan(rk), g, paths=3000,
                                   budget=500)
                    o = S.campaign(C, v, S.Plan(rk), g, paths=3000,
                                   budget=v.fee)
                    u = S.single(C, v, S.Plan(rk), g, paths=3000,
                                 horizon=2000)
                    res[f"{cap}|{gname}|{rk}"] = {"budget": a, "one": o,
                                                  "single": u}
                    print(f"cap {cap!s:4s} {gname:8s} risk {rk:.4f}  "
                          f"$500: {a['p_payout']:.3f} fees "
                          f"{a['mean_fees']:3.0f} day "
                          f"{a['median_day_to_payout']}  | 1 acct 64d "
                          f"{o['p_payout']:.3f} | per attempt: eval "
                          f"{u['pass_eval']:.3f} paid {u['paid']:.3f} "
                          f"evalbreach {u['eval_breach']:.3f} "
                          f"evalexp {u['eval_expire']:.3f} fundbreach "
                          f"{u['funded_breach']:.3f}", flush=True)
        json.dump(res, open(L + "p900_mae_sweep.json", "w"), indent=1)
    if mode == "mae_stack":
        rk = float(sys.argv[2])
        cap = None if sys.argv[3] == "None" else float(sys.argv[3])
        v = dataclasses.replace(v0, consistency=cap)
        for gname, g in G_SCEN.items():
            for n in (1, 3, 5, 10):
                for stag in (0, 5):
                    if n == 1 and stag:
                        continue
                    a = S.campaign(C, v, S.Plan(rk), g, paths=3000,
                                   accounts=n, stagger=stag,
                                   budget=None)
                    res[f"{gname}|{n}|{stag}"] = a
                    print(f"{gname:8s} N {n:2d} stagger {stag}  "
                          f"P(>=1) {a['p_payout']:.3f}  fees "
                          f"{a['mean_fees']:5.0f}  payout$ "
                          f"{a['mean_payout_usd']:6.0f}  day "
                          f"{a['median_day_to_payout']}", flush=True)
        json.dump(res, open(L + f"p900_mae_stack_{rk}_{cap}.json", "w"),
                  indent=1)
    if mode == "mae_rules":
        rk = float(sys.argv[2])
        for cap in (None, 0.4):
            v = dataclasses.replace(v0, consistency=cap)
            plans = {"constant": S.Plan(rk),
                     "ratchet 70%": S.Plan(rk, ratchet_at=0.7),
                     "weekly stop 2R": S.Plan(rk, weekly_stop_r=2),
                     "monthly stop 4R": S.Plan(rk, monthly_stop_r=4),
                     "abandon at floor": S.Plan(rk, abandon=True)}
            for pn, pl in plans.items():
                a = S.campaign(C, v, pl, 0.0, paths=4000, budget=500)
                res[f"{cap}|{pn}"] = a
                print(f"cap {cap!s:4s} {pn:17s} {a['p_payout']:.3f} "
                      f"fees {a['mean_fees']:.0f}", flush=True)
        json.dump(res, open(L + f"p900_mae_rules_{rk}.json", "w"), indent=1)
