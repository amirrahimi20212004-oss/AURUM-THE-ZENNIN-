"""P906 — P905's barrier engine, extended for falsification.

Added to P905 (defaults reproduce P905 exactly):
* Geo fields read with getattr: cycle_min (profit since the last claim
  needed before a claim), max_payouts (the account concludes after the
  n-th claim), cons_perpetual (the all-time best day must be <= c x the
  cycle profit; FundedNext Direct), cons_positive (FTMO 1-Step: best day
  <= c x the sum of POSITIVE days, not net profit).
* Policy fields: deny_p (each claim is denied with this probability and
  the account is closed -- the review/conduct channel), ban_after (after
  this many evaluation breaches the firm sells this programme no more
  accounts -- the account-rolling / stacking enforcement channel),
  delay (trading days between a claim and the money arriving; money
  arriving after the horizon does not count).

P905 docstring follows.

P905 — the generic barrier engine and the ECAV programme simulator.

No market data enters. A trade stream is SYNTHETIC: a Bernoulli R-multiple
(win w pays +b R, a loss costs 1 R plus an optional overnight gap), with a
winner's adverse excursion drawn U(0, mae) R before it closes. The edge is
a SCENARIO, set by the caller; nothing here assumes one exists.

Units: account P&L is a fraction of account size; a trade's outcome is in
R and is multiplied by the slot's risk r (fraction of size). Risk is set
as r = drawdown / k, so k is "losing trades to breach from the start" and
is comparable across geometries.

Known simplifications, stated
-----------------------------
* An intraday-trailing high-water mark updates on CLOSED trade equity; a
  winner's open-profit peak above its close is not modelled. This flatters
  `intra` and `intra_lock` geometries.
* Contracts are continuous (no whole-lot rounding).
* A soft daily limit liquidates the day at exactly the limit.
* After a claim on an unlocked trailing account the trail restarts from
  the new balance (ASSUMED; no firm states otherwise).
* Scaling plans are not modelled; they only add upside to FTMO.

Correlation: trades are a Gaussian copula. Within one account, stream k's
j-th trade of the day has latent z = sqrt(rho_s) M_j + sqrt(1-rho_s) U_kj.
Across accounts (stacking) the same trade has z_slot = sqrt(rho_a) C +
sqrt(1-rho_a) e_slot. A trade wins when z < Phi^-1(w).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from statistics import NormalDist

EVAL_MONTH = 21


@dataclass(frozen=True)
class Stream:
    w: float                 # win rate
    b: float                 # winner in R
    n: int = 1               # trades a day
    mae: float = 0.6         # winners' adverse excursion ~ U(0, mae) R
    gap: float = 0.0         # mean extra loss on a loser, R (overnight)
    weight: float = 1.0      # risk weight inside a portfolio

    @property
    def edge(self):
        return self.w * self.b - (1 - self.w) * (1 + self.gap)


def stream_for(w, e, **kw):
    """The stream with win rate w and edge e (R per trade)."""
    gap = kw.get("gap", 0.0)
    b = (e + (1 - w) * (1 + gap)) / w
    return Stream(w=w, b=b, **kw)


def moments(w, b):
    """Mean, sd, skew, excess kurtosis of one trade (+b w.p. w, else -1)."""
    m = w * b - (1 - w)
    v = w * (1 - w) * (b + 1) ** 2
    q = 1 - w
    skew = (q - w) / math.sqrt(w * q)
    kurt = (1 - 6 * w * q) / (w * q)
    return {"mean": m, "sd": math.sqrt(v), "skew": skew, "exkurt": kurt}


class Gen:
    """Per-day trade outcomes for S accounts trading the same streams."""

    def __init__(self, streams, rho_s=0.0, rho_a=1.0):
        self.streams = streams
        self.th = [NormalDist().inv_cdf(min(max(s.w, 1e-9), 1 - 1e-9))
                   for s in streams]
        self.a1, self.a2 = math.sqrt(rho_s), math.sqrt(1 - rho_s)
        self.c1, self.c2 = math.sqrt(rho_a), math.sqrt(1 - rho_a)
        self.nmax = max(s.n for s in streams)

    def day(self, rng, S):
        g = rng.gauss
        out = [[] for _ in range(S)]
        for j in range(self.nmax):
            m = g(0, 1)
            for k, s in enumerate(self.streams):
                if j >= s.n:
                    continue
                c = self.a1 * m + self.a2 * g(0, 1)
                th = self.th[k]
                for i in range(S):
                    z = c if self.c2 == 0 else self.c1 * c + self.c2 * g(0, 1)
                    if z < th:
                        out[i].append((s.b * s.weight,
                                       rng.random() * s.mae * s.weight))
                    else:
                        loss = 1.0 + (rng.expovariate(1 / s.gap) if s.gap else 0.0)
                        out[i].append((-loss * s.weight, loss * s.weight))
        return out


@dataclass(frozen=True)
class Policy:
    k_eval: float = 8.0      # evaluation risk = eval drawdown / k
    k_funded: float = 8.0    # funded risk = funded drawdown / k
    budget: float = 1_000.0  # $ available for fees over the horizon
    reinvest: bool = False   # payouts add to the fee budget
    cushion: float = 0.0     # claims leave this x drawdown above the floor
    restart: bool = True     # buy again after a breach
    stop_after_first: bool = False
    deny_p: float = 0.0      # P(a claim is denied and the account closed)
    ban_after: int | None = None  # evaluation breaches before a firm ban
    delay: int = 0           # trading days from claim to cash


def _floor(kind, dd, hwm, lock):
    if kind == "static":
        return -dd
    if kind in ("eod_lock", "intra_lock"):
        return min(hwm - dd, lock)
    return hwm - dd


class Acct:
    """One purchased account, normalised to fractions of its size."""

    __slots__ = (
        "S",
        "best",
        "best_all",
        "cdays",
        "cons",
        "cstart",
        "daily",
        "dd",
        "evdays",
        "floor",
        "g",
        "hard",
        "hwm",
        "kind",
        "lock",
        "mins",
        "npay",
        "nph",
        "p",
        "pol",
        "pos",
        "r",
        "sdays",
        "stage",
        "targets",
        "wins",
    )

    def __init__(self, g, pol):
        self.g, self.pol = g, pol
        S = self.S = g.size
        self.nph = len(g.phases)
        self.targets = [t / S for t, _ in g.phases]
        self.mins = [m for _, m in g.phases]
        self.lock = g.lock / S
        self.npay = 0
        self.evdays = 0
        self.best_all = 0.0
        self._enter(0)

    def _enter(self, stage):
        g, S = self.g, self.S
        self.stage = stage
        self.p = self.hwm = 0.0
        self.sdays = self.cdays = self.wins = 0
        self.best = 0.0
        self.pos = 0.0
        self.cstart = 0.0
        if stage < self.nph:
            self.dd, self.kind = g.eval_dd / S, g.eval_kind
            self.daily = g.eval_daily / S if g.eval_daily else None
            self.hard, self.cons = g.eval_daily_hard, g.eval_consistency
            self.r = self.dd / self.pol.k_eval
        else:
            self.dd, self.kind = g.f_dd / S, g.f_kind
            self.daily = g.f_daily / S if g.f_daily else None
            self.hard, self.cons = g.f_daily_hard, g.f_consistency
            self.r = self.dd / self.pol.k_funded
        self.floor = _floor(self.kind, self.dd, 0.0, self.lock)

    @property
    def funded(self):
        return self.stage >= self.nph

    def step(self, trades):
        """One day. Returns ('breach'|'pass'|'funded'|'expire'|None, $paid)."""
        g, r = self.g, self.r
        intra = self.kind in ("intra", "intra_lock")
        cum = 0.0
        for x, m in trades:
            if self.p + cum - m * r <= self.floor + 1e-12:
                return "breach", 0.0
            if self.daily is not None and cum - m * r <= -self.daily:
                if self.hard:
                    return "breach", 0.0
                cum = -self.daily
                break
            cum += x * r
            if intra and self.p + cum > self.hwm:
                self.hwm = self.p + cum
                self.floor = _floor(self.kind, self.dd, self.hwm, self.lock)
        self.p += cum
        if self.p <= self.floor + 1e-12:
            return "breach", 0.0
        if self.kind in ("eod", "eod_lock") and self.p > self.hwm:
            self.hwm = self.p
            self.floor = _floor(self.kind, self.dd, self.hwm, self.lock)
        if trades:
            self.sdays += 1
            self.cdays += 1
            if cum > 0 and cum >= g.win_thr / self.S:
                self.wins += 1
            if cum > self.best:
                self.best = cum
            if cum > 0:
                self.pos += cum
            if self.funded and cum > self.best_all:
                self.best_all = cum
        if not self.funded:
            st = self.stage
            self.evdays += 1
            denom = self.pos if getattr(g, "cons_positive", False) else self.p
            if (self.p >= self.targets[st] - 1e-12 and self.sdays >= self.mins[st]
                    and (self.cons is None
                         or self.best <= self.cons * denom + 1e-12)):
                self._enter(st + 1)
                return ("funded" if self.funded else "pass"), 0.0
            if g.eval_max_days and self.sdays >= g.eval_max_days:
                return "expire", 0.0
            return None, 0.0
        need = g.first_days if self.npay == 0 else g.cycle_days
        prof = self.p - self.cstart
        bestc = self.best_all if getattr(g, "cons_perpetual", False) else self.best
        if (self.cdays >= need and self.wins >= g.win_days
                and self.p >= g.gate / self.S - 1e-12 and prof > 0
                and prof >= getattr(g, "cycle_min", 0.0) / self.S - 1e-12
                and (self.cons is None or bestc <= self.cons * prof)):
            avail = self.p - g.buffer / self.S
            room = self.p - self.floor - self.pol.cushion * self.dd
            amt = min(g.pay_frac * avail, room)
            if g.pay_cap is not None:
                amt = min(amt, g.pay_cap / self.S)
            if amt > 0 and amt * self.S >= g.min_wd:
                self.p -= amt
                if self.kind == "eod" or self.kind == "intra":
                    self.hwm = self.p
                    self.floor = _floor(self.kind, self.dd, self.hwm, self.lock)
                self.npay += 1
                self.cdays = self.wins = 0
                self.best = 0.0
                self.pos = 0.0
                self.cstart = self.p
                mx = getattr(g, "max_payouts", None)
                if mx is not None and self.npay >= mx:
                    return "done", amt * self.S
                return None, amt * self.S
        return None, 0.0


def program(slots, gen, pol, H, rng, H90=63):
    """One path of a funded-account programme.

    slots: list of Geo. Every slot buys at day 0 (simultaneous); on a
    breach, a denied claim or a concluded account the slot rebuys while
    the budget lasts and the firm has not banned the programme.
    """
    budget = pol.budget
    spent = income = 0.0
    first_pay = first_pass = None
    npay = attempts = funded_n = funded_paid = denied = 0
    accts = [None] * len(slots)
    slot_paid = [False] * len(slots)
    slot_passed = [False] * len(slots)
    breaches = {}
    pending = []                          # (arrival day, amount)

    def buy(i, retry):
        nonlocal spent, attempts, funded_n
        g = slots[i]
        if pol.ban_after is not None and breaches.get(g.firm, 0) >= pol.ban_after:
            return None
        cost = g.reset if (retry and g.reset is not None) else g.fee
        cap = budget + (income if pol.reinvest else 0.0)
        if spent + cost > cap + 1e-9:
            return None
        spent += cost
        attempts += 1
        if g.model == "instant":
            funded_n += 1
        return Acct(g, pol)

    for i in range(len(slots)):
        accts[i] = buy(i, False)
    for d in range(H):
        live = [i for i, a in enumerate(accts) if a is not None]
        if not live and not pending:
            break
        days = gen.day(rng, len(live)) if live else []
        for t, i in enumerate(live):
            a = accts[i]
            g = slots[i]
            ev, paid = a.step(days[t])
            if paid:
                if pol.deny_p and rng.random() < pol.deny_p:
                    denied += 1
                    accts[i] = None
                    if pol.restart:
                        accts[i] = buy(i, False)
                    continue
                amt = paid * g.split
                if a.npay == 1 and g.refund:
                    amt += g.fee
                pending.append((d + pol.delay, amt))
                npay += 1
                if a.npay == 1:
                    funded_paid += 1
                slot_paid[i] = True
            if ev in ("pass", "funded") and first_pass is None:
                first_pass = d + 1
            if ev == "funded":
                slot_passed[i] = True
                funded_n += 1
                if g.activation:
                    cap = budget + (income if pol.reinvest else 0.0)
                    if spent + g.activation > cap + 1e-9:
                        accts[i] = None
                        continue
                    spent += g.activation
            if ev in ("breach", "expire", "done"):
                was_funded = a.funded
                if ev != "done" and not was_funded:
                    breaches[g.firm] = breaches.get(g.firm, 0) + 1
                accts[i] = None
                if pol.restart and not (pol.stop_after_first and first_pay):
                    accts[i] = buy(i, not was_funded and ev != "done")
                continue
            if (not a.funded and g.monthly and a.evdays >= EVAL_MONTH):
                a.evdays = 0
                cap = budget + (income if pol.reinvest else 0.0)
                if spent + g.fee > cap + 1e-9:
                    accts[i] = None
                    continue
                spent += g.fee
        while pending and pending[0][0] <= d:
            _, amt = pending.pop(0)
            income += amt
            if first_pay is None:
                first_pay = d + 1
        if pol.stop_after_first and first_pay:
            break
    return {
        "income": income, "spent": spent, "npay": npay, "denied": denied,
        "first_pay": first_pay, "first_pass": first_pass,
        "attempts": attempts, "funded": funded_n,
        "funded_paid": funded_paid,
        "pay90": first_pay is not None and first_pay <= H90,
        "slot_paid": slot_paid, "slot_passed": slot_passed,
    }


def run(slots, gen, pol, H=252, N=2000, seed=1):
    rng = random.Random(seed)
    return [program(slots, gen, pol, H, rng) for _ in range(N)]


def summarise(paths, H90=63):
    N = len(paths)
    inc = [p["income"] for p in paths]
    sp = [p["spent"] for p in paths]
    net = [a - b for a, b in zip(inc, sp, strict=True)]
    fp = sorted(p["first_pay"] for p in paths if p["first_pay"])
    fnd = sum(p["funded"] for p in paths)
    fpaid = sum(p["funded_paid"] for p in paths)
    m = sum(net) / N
    sd = math.sqrt(sum((x - m) ** 2 for x in net) / max(N - 1, 1))
    return {
        "N": N,
        "p_pass": sum(1 for p in paths if p["first_pass"] or p["funded"]) / N,
        "p_pay90": sum(1 for p in paths if p["pay90"]) / N,
        "p_pay": len(fp) / N,
        "t_first_med": fp[len(fp) // 2] if fp else None,
        "income": sum(inc) / N,
        "fees": sum(sp) / N,
        "ecav": m,
        "ecav_se": sd / math.sqrt(N),
        "eff": (sum(inc) / sum(sp)) if sum(sp) else None,
        "payouts_yr": sum(p["npay"] for p in paths) / N,
        "survival": (fpaid / fnd) if fnd else None,
        "p_loss": sum(1 for x in net if x < 0) / N,
        "net_p10": sorted(net)[N // 10],
        "net_p90": sorted(net)[9 * N // 10],
    }
