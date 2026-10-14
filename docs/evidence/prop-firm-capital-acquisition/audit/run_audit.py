"""Adversarial audit runner. Writes audit/results/*.json only; never touches ../results (the original evidence).

    python run_audit.py            # everything (~20-30 min on 4 cores)
    python run_audit.py --only B5  # one section
"""

from __future__ import annotations

import argparse
import json
import random
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

from exact_dp import solve, value
from indep_sim import Leg, Trades, ftmo, load_s1, run_path, summarise

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
SEED = 20261015
N = 20_000
S1_DAYS_PER_TRADE = 2517 / 2390  # eligible sessions per S1 trade (07_...)

PRODUCTS = {"1S10K": ("one_step", 10), "1S20K": ("one_step", 20), "1S70K": ("one_step", 70),
            "2S10K": ("two_step", 10), "2S70K": ("two_step", 70), "IN4K": ("instant", 4), "IN20K": ("instant", 20)}

ORIGINAL = {"withdraw": "engine", "fx_adj": 0.0}  # the study's conventions
CORRECTED = {"withdraw": "full", "fx_adj": 0.007}  # literal Reward withdrawal + FTMO GTC 5.3.4 FX adjustment


def trades(spec: dict) -> Trades:
    spec = dict(spec)
    kind = spec.pop("kind")
    if kind.startswith("s1"):
        split = spec.pop("split", None)
        return Trades("s1_iid" if kind == "s1_iid" else "s1_chrono", pool=load_s1(split),
                      days_per_trade=S1_DAYS_PER_TRADE, **spec)
    return Trades("binary", **spec)


def job(args: dict) -> dict:
    t0 = time.time()
    legs = []
    for code, budget, maxp, *rest in args["legs"]:
        p = ftmo(*PRODUCTS[code])
        if rest and rest[0].get("split_minus"):
            p = replace(p, split=p.split - rest[0]["split_minus"])
        legs.append(Leg(p, budget, risk=args.get("risk", 0.0125), max_purchases=maxp))
    tr = trades(args["trades"])
    kw = {k: args[k] for k in ("withdraw", "fx_adj", "deny", "delay", "shared") if k in args}
    rows = []
    base = args.get("seed", SEED) * 1_000_003
    for i in range(args.get("n", N)):
        rows.append(run_path(legs, tr, random.Random(base + i), H=args.get("H", 252), **kw))
    s = summarise(rows)
    amts = sorted(r["first_amt"] for r in rows if r["first_amt"] is not None)
    if amts:
        s["first_payout_amount"] = {"p10": amts[len(amts) // 10], "median": amts[len(amts) // 2],
                                    "p90": amts[9 * len(amts) // 10], "min": amts[0]}
        s["p_first_payout_but_net_negative"] = sum(r["first"] is not None and r["net"] <= 0 for r in rows) / len(rows)
    s["args"] = args
    s["seconds"] = round(time.time() - t0, 1)
    return s


def z0c(cost=0.025, gap=0.0, gap_r=2.0, tp=1.0):
    return {"kind": "binary", "p": 0.5, "cost": cost, "gap_prob": gap, "gap_r": gap_r, "trade_prob": tp}


def section_jobs(sec: str) -> list[dict]:
    J = []
    if sec == "A3":  # independent replication of the engine's E1 / E2 zero-alpha cells (study conventions)
        for code in ("1S10K", "1S70K", "2S10K", "2S70K", "IN4K", "IN20K"):
            J.append({"tag": f"A3|{code}|single", "legs": [(code, 5000, 1)], "trades": z0c(), **ORIGINAL})
            J.append({"tag": f"A3|{code}|budget1000", "legs": [(code, 1000, None)], "trades": z0c(), **ORIGINAL})
    if sec == "A4":  # corrected model: literal withdrawal, FX adjustment, cost and tail scenarios
        for code in ("1S10K", "1S70K", "2S70K", "IN4K", "IN20K"):
            for cost in (0.025, 0.061):
                for gap in (0.0, 0.05):
                    for mode, budget, maxp in (("single", 5000, 1), ("budget1000", 1000, None)):
                        J.append({"tag": f"A4|{code}|{mode}|c{cost}|gap{gap}", "legs": [(code, budget, maxp)],
                                  "trades": z0c(cost, gap), **CORRECTED})
            for deny in (0.10, 0.25):
                J.append({"tag": f"A4|{code}|budget1000|c0.025|deny{deny}", "legs": [(code, 1000, None)],
                          "trades": z0c(), "deny": deny, **CORRECTED})
    if sec == "B1":  # budget exhaustion of 1-Step 10K
        for budget in (500, 1000):
            for H in (252, 756):
                for name, conv in (("original", ORIGINAL), ("corrected", CORRECTED)):
                    J.append({"tag": f"B1|1S10K|{budget}|H{H}|{name}", "legs": [("1S10K", budget, None)],
                              "trades": z0c(), "H": H, "n": 50_000, **conv})
    if sec == "B2":  # 1-Step 10K (GBP 500) + Instant 4K (GBP 500): first-payout probability
        for shared in (True, False):
            for name, conv in (("original", ORIGINAL), ("corrected", CORRECTED)):
                J.append({"tag": f"B2|{'shared' if shared else 'independent'}|{name}",
                          "legs": [("1S10K", 500, None), ("IN4K", 500, None)], "trades": z0c(), "shared": shared,
                          **conv})
        J.append({"tag": "B2|IN4K_only|original", "legs": [("IN4K", 500, None)], "trades": z0c(), **ORIGINAL})
    if sec == "B3":  # Route C: 1-Step 70K (1,500) + 1-Step 10K (500) + 2-Step 10K (500), one shared signal
        legs = [("1S70K", 1500, None), ("1S10K", 500, None), ("2S10K", 500, None)]
        for name, tr, conv in (
                ("Z0c|original", z0c(), ORIGINAL),
                ("S1_iid_full|original", {"kind": "s1_iid"}, ORIGINAL),
                ("S1_iid_discovery|original", {"kind": "s1_iid", "split": "discovery"}, ORIGINAL),
                ("S1_chrono_full|original", {"kind": "s1_chrono"}, ORIGINAL),
                ("S1_chrono_full|corrected", {"kind": "s1_chrono"}, CORRECTED),
                ("S1_iid_full|corrected", {"kind": "s1_iid"}, CORRECTED),
                ("Z0c|corrected", z0c(), CORRECTED)):
            J.append({"tag": f"B3|{name}", "legs": legs, "trades": tr, **conv})
        for code in ("1S70K", "1S10K", "2S10K"):  # per-leg chronological S1 for attribution
            J.append({"tag": f"B3|leg|{code}|S1_chrono_full|original", "legs": [l for l in legs if l[0] == code],
                      "trades": {"kind": "s1_chrono"}, **ORIGINAL})
    if sec == "F":  # stress matrix on the corrected model, GBP 1,000, the three most promising products
        for code in ("1S10K", "1S70K", "2S70K"):
            base = {"legs": [(code, 1000, None)], **CORRECTED}
            J.append({"tag": f"F|{code}|base", "trades": z0c(), **base})
            J.append({"tag": f"F|{code}|spread_0.04", "trades": z0c(0.04), **base})
            J.append({"tag": f"F|{code}|slippage_gap10pct_3R", "trades": z0c(0.025, 0.10, 3.0), **base})
            J.append({"tag": f"F|{code}|half_frequency", "trades": z0c(0.025, tp=0.5), **base})
            J.append({"tag": f"F|{code}|delay21", "trades": z0c(), "delay": 21, **base})
            J.append({"tag": f"F|{code}|deny25", "trades": z0c(), "deny": 0.25, **base})
            J.append({"tag": f"F|{code}|risk0.75pct", "trades": z0c(), "risk": 0.0075, **base})
            J.append({"tag": f"F|{code}|risk0.50pct", "trades": z0c(), "risk": 0.005, **base})
            J.append({"tag": f"F|{code}|split_minus_10", "legs": [(code, 1000, None, {"split_minus": 0.1})],
                      "trades": z0c(), **CORRECTED})
            J.append({"tag": f"F|{code}|S1_chrono", "trades": {"kind": "s1_chrono"}, **base})
            J.append({"tag": f"F|{code}|S1_chrono_minus0.05R", "trades": {"kind": "s1_chrono", "shift": -0.05},
                      **base})
    return J


def b5_break_even() -> list[dict]:
    """Exact single-attempt break-even net edge per trade (lattice model, literal withdrawal)."""
    out = []
    for code in ("1S10K", "1S70K", "2S10K", "2S70K", "IN4K", "IN20K"):
        p = ftmo(*PRODUCTS[code])
        def f(q, p=p):
            return value(solve(p.kind, q, withdraw="full"), p.size, p.fee, p.refund)["E_net"]
        lo, hi = 0.30, 0.55
        for _ in range(22):
            mid = (lo + hi) / 2
            if f(mid) > 0:
                hi = mid
            else:
                lo = mid
        pstar = (lo + hi) / 2
        zero = value(solve(p.kind, 0.5, withdraw="full"), p.size, p.fee, p.refund)
        out.append({"product": p.name, "fee": p.fee, "p_star": pstar, "break_even_net_edge_R": 2 * pstar - 1,
                    "E_net_at_zero_alpha": zero["E_net"], "p_funded_zero_alpha": zero["p_funded"]})
        print("B5", out[-1], flush=True)
    return out


def b4_timeline() -> list[dict]:
    out = []
    for code in ("1S10K", "1S70K", "2S70K", "IN20K"):
        p = ftmo(*PRODUCTS[code])
        for q in (0.5, 0.4875):
            res = solve(p.kind, q, withdraw="full")
            r = 0.0125 * p.size
            rows = {d: {"E_received": v * r + (p.fee * pf if p.refund else 0.0),
                        "E_net": v * r + (p.fee * pf if p.refund else 0.0) - p.fee, "p_first_payout": pf}
                    for d, (v, pf) in res["by_day"].items()}
            out.append({"product": p.name, "p_win": q, "fee": p.fee, "by_day": rows,
                        "median_first_day": res["median_first_day"], "mean_first_day": res["mean_first_day"]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="A3,A4,B1,B2,B3,F,B4,B5")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    for sec in [s.strip() for s in a.only.split(",") if s.strip()]:
        t0 = time.time()
        if sec == "B5":
            res = b5_break_even()
        elif sec == "B4":
            res = b4_timeline()
        else:
            with Pool() as pool:
                res = pool.map(job, section_jobs(sec), chunksize=1)
        (OUT / f"{sec}.json").write_text(json.dumps(res, indent=1, default=str))
        print(sec, "done", round(time.time() - t0, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
