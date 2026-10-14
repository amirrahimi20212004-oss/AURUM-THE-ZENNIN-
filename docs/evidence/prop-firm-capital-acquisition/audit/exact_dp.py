"""Exact (no Monte Carlo) single-attempt value of FTMO 1-Step / 2-Step / Instant under a lattice trade model.

Independent of ``pcae``: written from the contract text in ``data/verified_products_2026-10-14.json``.

Model (stated, not tuned):
  * one trade per trading day, outcome +1 step with probability p, else -1 step; 1 step = risk = D / 8
    (the study's standard sizing: 8 consecutive losses exhaust the 10% max-loss allowance);
  * a breach happens when the balance touches or crosses the max-loss limit (engine convention);
  * targets: 1-Step 8 steps (10%); 2-Step 8 then 4 steps (10% / 5%), 4 minimum trading days per phase;
  * daily-loss limits (3% / 5%) cannot bind with one 1.25% trade a day and are therefore omitted;
  * 1-Step max loss trails the end-of-day balance high (floor = max(peak, start) - 8) and resets after a Reward;
    2-Step floor is static at start - 8; Instant floor trails the closed-balance high and never resets;
  * Reward requests: earliest trading day with >= 10 funded trading days in the cycle (14 calendar days), profit in
    the cycle > 0, consistency (best day <= 50% / 30% of cycle profit; every winning day is exactly 1 step);
    processing 2 trading days with no trading while pending (study assumption);
  * withdrawal rule, two variants:
      'engine'  - the study's policy: withdraw min(profit, room above floor - 2 steps) (keep_room = 0.25 D);
      'full'    - FTMO's literal reading: the whole profit is withdrawn and a new account starts at the initial
                  balance; a request that would leave the balance at or below the limit is impossible.
Horizon: 252 trading days from purchase.  Outputs E[received] (split x withdrawals + 2-Step refund),
P(funded), P(first payout received), E[payouts], and the distribution of the first-payout day.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from dataclasses import dataclass

D = 8  # max-loss allowance in steps
KEEP = 2  # keep_room 0.25 * D
CYCLE = 10
PROC = 2
CAP = 60  # balance / peak cap in steps (probability beyond it is reported as 'mass_capped')


@dataclass(frozen=True)
class Spec:
    kind: str  # one_step | two_step | instant
    split: float
    cons: float | None  # payout consistency (best day <= cons * cycle profit)


SPECS = {"one_step": Spec("one_step", 0.9, 0.5), "two_step": Spec("two_step", 0.8, None),
         "instant": Spec("instant", 0.9, 0.3)}


def min_profit(cons: float | None) -> int:
    """Smallest cycle profit (steps) that satisfies the consistency rule when the best day is one step."""
    if cons is None:
        return 1
    k = 1
    while 1 > cons * k + 1e-12:
        k += 1
    return k


def solve(kind: str, p: float, H: int = 252, withdraw: str = "engine") -> dict:
    sp = SPECS[kind]
    need = min_profit(sp.cons)
    q = 1.0 - p
    # state tuples:
    #   eval 1-Step : ('E', b, m)                       m = EOD peak (>= 0)
    #   eval 2-Step : ('P1', b, days) / ('P2', b, days) days capped at 4
    #   funded      : ('F', b, m, c, d, w)              b balance, m floor anchor (peak), c cycle start balance,
    #                                                   d funded trading days in cycle (cap CYCLE), w any win in cycle
    #   pending     : ('W', left, F-state)              no trading for `left` more days, then cash arrives
    #   first-payout flag tracked by splitting mass into two dicts
    dist = [defaultdict(float), defaultdict(float)]  # index = got first payout already (0/1)
    if kind == "one_step":
        dist[0][("E", 0, 0)] = 1.0
    elif kind == "two_step":
        dist[0][("P1", 0, 0)] = 1.0
    else:
        dist[0][("F", 0, 0, 0, 0, 0)] = 1.0
    exp_recv = 0.0
    exp_payouts = 0.0
    p_funded = 1.0 if kind == "instant" else 0.0
    first_day = defaultdict(float)
    capped = 0.0
    by_day: dict[int, tuple[float, float]] = {}
    for t in range(H):
        new = [defaultdict(float), defaultdict(float)]
        for g in (0, 1):
            for st, pr in dist[g].items():
                if pr == 0.0:
                    continue
                tag = st[0]
                if tag == "W":  # pending payout: no trading
                    _, left, amt, fst = st
                    if left > 1:
                        new[g][("W", left - 1, amt, fst)] += pr
                    else:  # cash arrives today
                        exp_recv += pr * sp.split * amt  # 2-Step fee refund is added in value()
                        exp_payouts += pr
                        if g == 0:
                            first_day[t] += pr
                        new[1][fst] += pr
                    continue
                for win, w_pr in ((1, p), (-1, q)):
                    m2 = pr * w_pr
                    if tag == "E":  # 1-Step evaluation, EOD trailing
                        _, b, m = st
                        b2 = b + win
                        if b2 <= m - D:
                            continue  # breach
                        m2p = max(m, b2)
                        if b2 >= 8:  # target (consistency: best day 1 step <= 0.5 * 8)
                            new[g][("F", 0, 0, 0, 0, 0)] += m2
                            p_funded += m2
                        else:
                            new[g][("E", b2, m2p)] += m2
                    elif tag in ("P1", "P2"):
                        _, b, days = st
                        b2 = b + win
                        if b2 <= -D:
                            continue
                        days2 = min(days + 1, 4)
                        tgt = 8 if tag == "P1" else 4
                        if b2 >= tgt and days2 >= 4:
                            if tag == "P1":
                                new[g][("P2", 0, 0)] += m2
                            else:
                                new[g][("F", 0, 0, 0, 0, 0)] += m2
                                p_funded += m2
                        else:
                            new[g][(tag, b2, days2)] += m2
                    else:  # funded
                        _, b, m, c, d, w = st
                        b2 = b + win
                        floor = -D if kind == "two_step" else m - D
                        if b2 <= floor:
                            continue
                        m_new = m if kind == "two_step" else max(m, b2)
                        if b2 > CAP or m_new > CAP:
                            capped += m2
                            continue
                        d2 = min(d + 1, CYCLE)
                        w2 = 1 if (w or win > 0) else 0
                        prof = b2 - c
                        ready = d2 >= CYCLE and prof >= need and w2 and b2 > 0
                        if ready:
                            fl = -D if kind == "two_step" else m_new - D
                            if withdraw == "engine":
                                amt = min(b2, b2 - fl - KEEP)
                            else:  # 'full': all profit above the initial balance, balance back to 0
                                # the limit resets (1-Step) or is static below the start (2-Step); only the
                                # never-resetting Instant limit can make a full withdrawal impossible
                                amt = b2 if (kind != "instant" or 0 > fl) else 0
                            if amt <= 0:
                                ready = False
                        if ready:
                            b3 = b2 - amt
                            if kind == "one_step":
                                if withdraw == "full":
                                    nxt = ("F", 0, 0, 0, 0, 0)  # new account, fresh trail
                                else:
                                    nxt = ("F", b3, b3, b3, 0, 0)  # trail restarts below the kept balance
                            elif kind == "two_step":
                                nxt = ("F", b3, 0, b3, 0, 0)
                            else:  # instant: limit never resets
                                nxt = ("F", b3, m_new, b3, 0, 0)
                            new[g][("W", PROC, amt, nxt)] += m2
                        else:
                            new[g][("F", b2, m_new, c, d2, w2)] += m2
        dist = new
        if t + 1 in (21, 42, 63, 126, 189, 252):
            by_day[t + 1] = (exp_recv, sum(first_day.values()))
    mass = sum(sum(x.values()) for x in dist)
    p_first = sum(first_day.values())
    return {"kind": kind, "p_win": p, "withdraw": withdraw, "horizon": H, "E_received_steps": exp_recv,
            "E_payouts": exp_payouts, "p_funded": p_funded, "p_first_payout": p_first,
            "median_first_day": _median(first_day), "mean_first_day": (sum(k * v for k, v in first_day.items()) /
                                                                     p_first + 1) if p_first else None,
            "mass_alive_or_pending_at_H": mass, "mass_capped": capped, "split": sp.split,
            "by_day": by_day}


def _median(fd: dict) -> float | None:
    tot = sum(fd.values())
    if not tot:
        return None
    acc = 0.0
    for k in sorted(fd):
        acc += fd[k]
        if acc >= tot / 2:
            return k + 1
    return None


def value(res: dict, size: float, fee: float, refund: bool) -> dict:
    """Convert a solve() result to currency for an account of `size` with purchase `fee` (single attempt)."""
    r = 0.0125 * size
    recv = res["E_received_steps"] * r + (fee * res["p_first_payout"] if refund else 0.0)
    return {"E_received": recv, "E_net": recv - fee, "p_first_payout": res["p_first_payout"],
            "p_funded": res["p_funded"]}


if __name__ == "__main__":
    out = []
    for kind in ("one_step", "two_step", "instant"):
        for p in (0.5, 0.4875, 0.4695):
            for wd in ("engine", "full"):
                out.append(solve(kind, p, withdraw=wd))
                print(json.dumps(out[-1]), flush=True)
    with open(sys.argv[1] if len(sys.argv) > 1 else "dp_results.json", "w") as fh:
        json.dump(out, fh, indent=1)
