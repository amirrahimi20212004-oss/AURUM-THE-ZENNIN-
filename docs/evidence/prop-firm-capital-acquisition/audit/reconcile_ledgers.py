"""Section E: independent cash-flow reconciliation, transition by transition.

1. Independent simulator (audit/indep_sim.py): every path keeps a ledger; every transition is checked against the
   contract and the cash identity, and path types are counted.
2. Original engine (pcae, unmodified): its own per-path ledger is checked with the same rules (engine event names).
Writes audit/results/E.json.
"""

from __future__ import annotations

import json
import random
import sys
from dataclasses import replace
from pathlib import Path

from indep_sim import Leg, Trades, ftmo, run_path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def check_indep(ledger: list[dict], legs: list[Leg], res: dict, delay: int = 0) -> tuple[list[str], dict]:
    errs, types = [], {"purchases": 0, "eval_fail": 0, "funded": 0, "funded_breach_before_payout": 0,
                       "funded_breach_after_payout": 0, "rewards": 0, "accounts_with_2plus_rewards": 0,
                       "denied": 0}
    fees = [0.0] * len(legs)
    recv = [0.0] * len(legs)
    open_ = [False] * len(legs)
    funded = [False] * len(legs)
    last_anchor = [None] * len(legs)  # day funded or day of last receipt (start of the reward cycle)
    pending = [None] * len(legs)
    n_acc_rewards = [0] * len(legs)
    got_reward = [False] * len(legs)
    for e in ledger:
        i, d, ev, amt = e["leg"], e["day"], e["event"], e["amount"]
        p = legs[i].product
        if ev == "PURCHASE":
            types["purchases"] += 1
            cash_before = legs[i].budget - fees[i] + recv[i]
            if open_[i]:
                errs.append(f"purchase with an open account d{d}")
            if abs(amt - p.fee) > 0.01:
                errs.append(f"purchase amount {amt} != fee {p.fee}")
            if cash_before < p.fee - 1e-6:
                errs.append(f"purchase without cash d{d}")
            fees[i] += p.fee
            open_[i], funded[i], pending[i], n_acc_rewards[i], got_reward[i] = True, False, None, 0, False
            if not p.targets:  # instant account: funded from the purchase day
                funded[i], last_anchor[i] = True, d - 1
        elif ev in ("PHASE_1_PASSED",):
            if not open_[i] or funded[i]:
                errs.append("phase pass on a closed/funded account")
        elif ev == "FUNDED":
            if not open_[i]:
                errs.append("funded on a closed account")
            funded[i], last_anchor[i] = True, d
            types["funded"] += 1
        elif ev in ("BREACH_EVAL", "BREACH_FUNDED"):
            if not open_[i]:
                errs.append("breach on a closed account")
            if ev == "BREACH_EVAL":
                types["eval_fail"] += 1
            elif n_acc_rewards[i] == 0:
                types["funded_breach_before_payout"] += 1
            else:
                types["funded_breach_after_payout"] += 1
            if pending[i] is not None:
                errs.append("breach while a reward was pending (trading should be paused)")
            open_[i] = False
        elif ev == "REWARD_REQUESTED":
            if not (open_[i] and funded[i]) or pending[i] is not None:
                errs.append(f"request on an ineligible account d{d}")
            if d - last_anchor[i] < 10:
                errs.append(f"request after {d - last_anchor[i]} days (< 10 funded trading days)")
            if amt <= 0:
                errs.append("non-positive request")
            if e["balance"] is not None and e["limit"] is not None and e["balance"] <= e["limit"]:
                errs.append("request left the balance at/below the max-loss limit")
            pending[i] = (d, amt)
        elif ev == "REWARD_RECEIVED":
            if pending[i] is None:
                errs.append("receipt without a request")
            else:
                d0, gross = pending[i]
                if d - d0 != 2 + delay:
                    errs.append(f"receipt {d - d0} days after the request")
                expect = gross * p.split + (p.fee if p.refund and not got_reward[i] else 0.0)
                if abs(expect - amt) > 0.02:
                    errs.append(f"receipt {amt} != split x gross (+refund) {expect:.2f}")
                if abs(e["gross"] - gross) > 0.01:
                    errs.append("gross mismatch")
            recv[i] += amt
            got_reward[i] = True
            n_acc_rewards[i] += 1
            types["rewards"] += 1
            if n_acc_rewards[i] == 2:
                types["accounts_with_2plus_rewards"] += 1
            pending[i] = None
            last_anchor[i] = d
        elif ev == "REWARD_DENIED_ACCOUNT_CLOSED":
            types["denied"] += 1
            open_[i], pending[i] = False, None
        else:
            errs.append(f"unknown event {ev}")
        tol = 0.02 + 0.005 * (types["purchases"] + types["rewards"])  # ledger amounts are rounded to pennies
        if abs(e["fees_cum"] - fees[i]) > tol or abs(e["recv_cum"] - recv[i]) > tol:
            errs.append("running totals disagree")
    tol = 0.05 + 0.005 * (types["purchases"] + types["rewards"])
    if abs(sum(fees) - res["fees"]) > tol or abs(sum(recv) - res["recv"]) > tol:
        errs.append("path totals disagree with the ledger")
    if abs(res["net"] - (res["recv"] - res["fees"])) > 1e-6:
        errs.append("net != received - fees")
    return errs, types


def run_indep(tag: str, legs: list[Leg], tr: Trades, n: int, **kw) -> dict:
    agg = {"paths": n, "paths_with_errors": 0, "errors": [], "examples": {}}
    tot = {}
    for k in range(n):
        led: list[dict] = []
        res = run_path(legs, tr, random.Random(777_000 + k), ledger=led, **kw)
        errs, types = check_indep(led, legs, res, kw.get("delay", 0))
        for a, b in types.items():
            tot[a] = tot.get(a, 0) + b
        if errs:
            agg["paths_with_errors"] += 1
            agg["errors"].extend(errs[:3])
        kind = ("repeated_withdrawals" if types["accounts_with_2plus_rewards"] else
                "funded_terminated_early" if types["funded_breach_before_payout"] and not types["rewards"] else
                "replacement_after_failure" if types["purchases"] >= 3 and not types["funded"] else
                "funded_no_payout_alive" if types["funded"] and not types["rewards"] else
                "failed_evaluation_only" if not types["funded"] else "single_reward")
        if kind not in agg["examples"]:
            agg["examples"][kind] = {"path": k, "net": round(res["net"], 2), "fees": round(res["fees"], 2),
                                     "received": round(res["recv"], 2), "ledger": led[:40]}
    agg["event_totals"] = tot
    agg["tag"] = tag
    return agg


def run_engine(n_log: int = 400) -> list[dict]:
    from pcae import experiments as X
    from pcae.engine import reconcile, simulate
    from pcae.products import all_products

    prods = {p.id: p for p in all_products()[0]}
    tm = X.synthetic_models()["Z0c_zero_alpha_wide_cost"]
    out = []
    for pid in ("FTMO-1STEP-GBP-10K", "FTMO-2STEP-GBP-10K", "FTMO-INSTANT-GBP-4K"):
        p = prods[pid]
        sc = replace(X.scenario(p, tm, X.k_risk(p, 8), n=n_log, budget_gbp=1000), log_paths=n_log)
        res = simulate(sc)
        errs = []
        split = p.payout.splits[0]
        for i in range(n_log):
            ev = [e for e in res.ledger if e["path"] == i]
            fees = sum(e["amount"] for e in ev if e["event"] == "PURCHASE")
            recv = sum(e["amount"] for e in ev if e["event"] == "PAYOUT_RECEIVED")
            if abs(fees - res.fees[i]) > 0.01 or abs(recv - res.received[i]) > 0.01:
                errs.append(f"path {i}: ledger totals disagree")
            req, got = {}, False
            open_acc = False
            for e in ev:
                if e["event"] == "PURCHASE":
                    if open_acc:
                        errs.append(f"path {i}: purchase with an open account")
                    if abs(e["amount"] - p.fee) > 0.01:
                        errs.append(f"path {i}: purchase amount")
                    open_acc, got = True, False
                elif e["event"] in ("EVAL_BREACHED", "FUNDED_BREACHED", "PAYOUT_DENIED_ACCOUNT_TERMINATED"):
                    open_acc = False
                elif e["event"] == "PAYOUT_REQUESTED":
                    req[e["slot"]] = (e["day"], e["amount"])
                elif e["event"] == "PAYOUT_RECEIVED":
                    d0, gross = req.pop(e["slot"], (None, None))
                    if d0 is None:
                        errs.append(f"path {i}: receipt without request")
                        continue
                    expect = gross * split + (p.fee if p.payout.refund_fee_on_first and not got else 0.0)
                    if abs(expect - e["amount"]) > 0.02 or e["day"] - d0 != p.payout.processing_days:
                        errs.append(f"path {i}: receipt mismatch {e['amount']} vs {expect}")
                    got = True
        out.append({"product": pid, "paths": n_log, "engine_reconcile_max_abs": reconcile(res),
                    "paths_with_errors": len({x.split(':')[0] for x in errs}), "errors": errs[:10],
                    "events": len(res.ledger)})
        print(out[-1]["product"], out[-1]["paths_with_errors"], out[-1]["engine_reconcile_max_abs"], flush=True)
    return out


if __name__ == "__main__":
    z = Trades("binary", p=0.5, cost=0.025)
    res = {"independent": [], "engine": []}
    for tag, legs, kw in (
            ("1S10K_gbp1000_corrected", [Leg(ftmo("one_step", 10), 1000)], {"withdraw": "full", "fx_adj": 0.007}),
            ("1S10K_gbp1000_original", [Leg(ftmo("one_step", 10), 1000)], {"withdraw": "engine"}),
            ("2S10K_gbp1000_corrected_refund", [Leg(ftmo("two_step", 10), 1000)], {"withdraw": "full",
                                                                                   "fx_adj": 0.007}),
            ("IN4K_gbp500_corrected", [Leg(ftmo("instant", 4), 500)], {"withdraw": "full", "fx_adj": 0.007}),
            ("1S10K_deny25_delay5", [Leg(ftmo("one_step", 10), 1000)], {"withdraw": "full", "deny": 0.25,
                                                                         "delay": 5}),
            ("portfolio_1S10K+IN4K_shared", [Leg(ftmo("one_step", 10), 500), Leg(ftmo("instant", 4), 500)],
             {"withdraw": "full"})):
        r = run_indep(tag, legs, z, 3000, **kw)
        res["independent"].append(r)
        print(tag, r["paths_with_errors"], r["event_totals"], flush=True)
    res["engine"] = run_engine()
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "E.json").write_text(json.dumps(res, indent=1, default=str))
