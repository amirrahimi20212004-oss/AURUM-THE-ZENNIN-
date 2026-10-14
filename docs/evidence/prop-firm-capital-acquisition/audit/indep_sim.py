"""Independent scalar Monte Carlo of FTMO accounts with a full per-path cash ledger.

Written for the audit from the contract text (``data/verified_products_2026-10-14.json``); it imports nothing from
``pcae``.  One Python loop per path, so every transition is explicit and checked by assertions.

Conventions shared with the study (so that differences isolate implementation errors, not policy choices):
  standard risk = 1.25% of the initial balance per trade (8 losses exhaust the 10% max loss); touching a limit is a
  breach; Rewards are requested on the first trading day with >= 10 funded trading days in the cycle, positive
  cycle profit and the consistency rule met; 2 trading days processing with no trading while pending; re-buy after a
  failure while cash (budget - fees + received) covers the fee.
"""

from __future__ import annotations

import csv
import gzip
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
EURGBP = 0.84460

# ---- products (verified 2026-10-14; GBP fee = EUR list price x 0.8446, labelled ASSUMED) ----------------------------
FEES_EUR = {"one_step": {10: 79, 20: 199, 35: 319, 70: 499, 140: 999},
            "two_step": {10: 89, 20: 250, 35: 345, 70: 540, 140: 1080},
            "instant": {4: 169, 8: 339, 20: 749, 35: 1499, 70: 2999}}


@dataclass(frozen=True)
class Product:
    kind: str
    size_k: int
    split: float = 0.9
    targets: tuple = (0.10,)
    min_days: int = 0
    dll: float = 0.03
    dd: float = 0.10
    cons_eval: float | None = 0.5
    cons_pay: float | None = 0.5
    refund: bool = False

    @property
    def size(self) -> float:
        return self.size_k * 1000.0

    @property
    def fee(self) -> float:
        return round(FEES_EUR[self.kind][self.size_k] * EURGBP, 2)

    @property
    def name(self) -> str:
        return f"FTMO-{ {'one_step': '1STEP', 'two_step': '2STEP', 'instant': 'INSTANT'}[self.kind]}-GBP-{self.size_k}K"


def ftmo(kind: str, size_k: int) -> Product:
    if kind == "one_step":
        return Product(kind, size_k)
    if kind == "two_step":
        return Product(kind, size_k, split=0.8, targets=(0.10, 0.05), min_days=4, dll=0.05, cons_eval=None,
                       cons_pay=None, refund=True)
    return Product(kind, size_k, targets=(), dll=0.03, cons_eval=None, cons_pay=0.3)


# ---- trade generators ---------------------------------------------------------------------------------------------
def load_s1(split: str | None = None) -> list[tuple[str, float, float]]:
    rows = []
    with gzip.open(HERE.parent / "results" / "strategy_trades.csv.gz", "rt") as fh:
        for r in csv.DictReader(fh):
            if r["strategy"] == "S1_ORB30_EOD" and (split is None or r["split"] == split):
                rows.append((r["date"], float(r["net_r"]), float(r["mae_r"])))
    return rows


@dataclass
class Trades:
    """kind: binary (p, cost, gap_prob, gap_r) | s1_iid | s1_chrono (circular replay from a random start)."""
    kind: str = "binary"
    p: float = 0.5
    cost: float = 0.0
    gap_prob: float = 0.0
    gap_r: float = 2.0
    trade_prob: float = 1.0
    shift: float = 0.0  # added to every S1 trade (degradation)
    pool: list = field(default_factory=list)
    days_per_trade: float = 1.0  # S1: sessions per trade (2,517 / 2,390)

    def stream(self, rng: random.Random):
        """Infinite generator of (net_r, worst_floating_r) per trading day; None = no trade that day."""
        if self.kind == "binary":
            while True:
                if rng.random() >= self.trade_prob:
                    yield None
                    continue
                if rng.random() < self.p:
                    yield (1.0 - self.cost, -0.6 * rng.random())
                elif rng.random() < self.gap_prob:
                    yield (-self.gap_r - self.cost, -self.gap_r - self.cost)
                else:
                    yield (-1.0 - self.cost, -1.0 - self.cost)
        elif self.kind == "s1_iid":
            pool, tp = self.pool, self.trade_prob / self.days_per_trade
            while True:
                if rng.random() >= tp:
                    yield None
                    continue
                _, r, mae = pool[rng.randrange(len(pool))]
                yield (r + self.shift, min(mae, r + self.shift))
        elif self.kind == "s1_chrono":  # history replayed in order from a random start: keeps regimes together
            pool = self.pool
            i = rng.randrange(len(pool))
            while True:
                if rng.random() >= 1.0 / self.days_per_trade:
                    yield None
                    continue
                _, r, mae = pool[i % len(pool)]
                i += 1
                yield (r + self.shift, min(mae, r + self.shift))
        else:
            raise ValueError(self.kind)


# ---- one account ------------------------------------------------------------------------------------------------
class Account:
    def __init__(self, p: Product, risk: float, withdraw: str, fx_adj: float = 0.0):
        self.p, self.risk_amt, self.withdraw = p, risk * p.size, withdraw
        self.fx_adj = fx_adj  # FTMO GTC 5.3.4: 0.7% of realised P/L when the instrument currency differs
        self.stage = 0  # index into targets; len(targets) = funded
        self.reset_stage()
        self.n_req = 0
        self.got_reward = False

    def reset_stage(self):
        self.bal = 0.0  # profit relative to the initial balance
        self.peak = 0.0
        self.floor = -self.p.dd * self.p.size
        self.days = 0
        self.best = 0.0
        self.cyc_days = 0
        self.cyc_best = 0.0
        self.cyc_start = 0.0
        self.pending = 0
        self.pend_amt = 0.0

    @property
    def funded(self) -> bool:
        return self.stage >= len(self.p.targets)

    def trailing(self) -> bool:
        return self.p.kind in ("one_step", "instant")

    def trade_day(self, out) -> str:
        """Apply one trading day. Returns 'breach', 'pass', or ''."""
        p = self.p
        if out is None:
            return ""
        r, worst = out
        r = r - self.fx_adj * abs(r)
        start = self.bal
        lo = self.bal + worst * self.risk_amt
        self.bal += r * self.risk_amt
        # daily loss on floating equity, then max loss on floating equity (touching = breach)
        if start - lo >= p.dll * p.size - 1e-9:
            return "breach"
        if lo <= self.floor + 1e-9 or self.bal <= self.floor + 1e-9:
            return "breach"
        pnl = self.bal - start
        if self.trailing() and self.bal > self.peak:  # EOD (1-Step) / closed balance (Instant): 1 trade a day
            self.peak = self.bal
            self.floor = max(self.floor, self.peak - p.dd * p.size)
        if not self.funded:
            self.days += 1
            self.best = max(self.best, pnl)
            tgt = p.targets[self.stage] * p.size
            ok_cons = p.cons_eval is None or self.best <= p.cons_eval * self.bal + 1e-9
            if self.bal >= tgt - 1e-9 and self.days >= p.min_days and ok_cons:
                return "pass"
        else:
            self.cyc_days += 1
            self.cyc_best = max(self.cyc_best, pnl)
        return ""

    def request(self) -> float:
        """Reward request at the end of a funded trading day; returns the gross amount withdrawn (0 if none)."""
        p = self.p
        if not self.funded or self.pending or self.cyc_days < 10:
            return 0.0
        prof = self.bal - self.cyc_start
        if prof <= 0 or (p.cons_pay is not None and self.cyc_best > p.cons_pay * prof + 1e-9):
            return 0.0
        if self.withdraw == "engine":
            amt = min(self.bal, self.bal - self.floor - 0.25 * p.dd * p.size)
        else:  # literal: all profit; Instant limit does not reset, so the request must not breach it
            amt = self.bal if (p.kind != "instant" or 0.0 > self.floor + 1e-9) else 0.0
        if amt < 20.0 / 1.3247 or amt <= 0:  # FTMO minimum closed profit $20
            return 0.0
        self.bal -= amt
        if p.kind == "one_step":  # new account, the trailing limit fully resets
            if self.withdraw == "engine":
                self.peak, self.floor = self.bal, self.bal - p.dd * p.size
            else:
                self.bal, self.peak, self.floor = 0.0, 0.0, -p.dd * p.size
        elif p.kind == "two_step":  # static limit below the initial balance
            pass
        self.cyc_days, self.cyc_best, self.cyc_start = 0, 0.0, self.bal
        self.pending, self.pend_amt = 2, amt
        self.n_req += 1
        return amt


# ---- a business path ----------------------------------------------------------------------------------------------
@dataclass
class Leg:
    product: Product
    budget: float
    risk: float = 0.0125
    max_purchases: int | None = None


def run_path(legs: list[Leg], trades: Trades, rng: random.Random, H: int = 252, shared: bool = True,
             withdraw: str = "engine", deny: float = 0.0, delay: int = 0, ledger: list | None = None,
             fx_adj: float = 0.0,
             checkpoints=(63, 126, 252)) -> dict:
    """Simulate one path; each leg has its own ring-fenced budget (re-buy on failure while cash covers the fee)."""
    nleg = len(legs)
    fees = [0.0] * nleg
    recv = [0.0] * nleg
    first = None
    acct: list[Account | None] = [None] * nleg
    buys = [0] * nleg
    streams = [trades.stream(rng)] if shared else [trades.stream(rng) for _ in legs]
    cps = {}
    n_paid = 0
    first_amt = None

    def log(t, i, ev, amt=0.0, **kw):
        if ledger is not None:
            a = acct[i]
            ledger.append({"day": t, "leg": i, "event": ev, "amount": round(amt, 2), "fees_cum": round(fees[i], 2),
                           "recv_cum": round(recv[i], 2),
                           "balance": None if a is None else round(a.bal, 2),
                           "limit": None if a is None else round(a.floor, 2), **kw})

    for t in range(H):
        for i, lg in enumerate(legs):  # purchases
            if acct[i] is None:
                cash = lg.budget - fees[i] + recv[i]
                if (lg.max_purchases is None or buys[i] < lg.max_purchases) and cash >= lg.product.fee - 1e-9:
                    fees[i] += lg.product.fee
                    buys[i] += 1
                    acct[i] = Account(lg.product, lg.risk, withdraw, fx_adj)
                    log(t, i, "PURCHASE", lg.product.fee)
        outs = [next(streams[0])] * nleg if shared else [next(s) for s in streams]
        for i, lg in enumerate(legs):
            a = acct[i]
            if a is None:
                continue
            if a.pending:  # no trading while a Reward is processed
                a.pending -= 1
                if a.pending == 0:
                    if rng.random() < deny:
                        log(t, i, "REWARD_DENIED_ACCOUNT_CLOSED", a.pend_amt)
                        acct[i] = None
                        continue
                    cash = a.pend_amt * lg.product.split
                    if lg.product.refund and not a.got_reward:
                        cash += lg.product.fee
                    a.got_reward = True
                    recv[i] += cash
                    n_paid += 1
                    if first is None:
                        first, first_amt = t, cash
                    log(t, i, "REWARD_RECEIVED", cash, gross=round(a.pend_amt, 2))
                    a.pend_amt = 0.0
                continue
            res = a.trade_day(outs[i])
            if res == "breach":
                log(t, i, "BREACH_FUNDED" if a.funded else "BREACH_EVAL")
                acct[i] = None
                continue
            if res == "pass":
                a.stage += 1
                was = a.stage
                a.reset_stage()
                a.stage = was
                log(t, i, "FUNDED" if a.funded else f"PHASE_{a.stage}_PASSED")
                continue
            amt = a.request()
            if amt:
                a.pending += delay
                log(t, i, "REWARD_REQUESTED", amt)
        if t + 1 in checkpoints:
            cps[t + 1] = sum(recv) - sum(fees)
    net = sum(recv) - sum(fees)
    exhausted = all(acct[i] is None and (legs[i].budget - fees[i] + recv[i] < legs[i].product.fee - 1e-9 or (
        legs[i].max_purchases is not None and buys[i] >= legs[i].max_purchases)) for i in range(nleg))
    return {"net": net, "fees": sum(fees), "recv": sum(recv), "first": first, "paid": n_paid, "exhausted": exhausted,
            "cps": cps, "buys": sum(buys),
            "first_amt": first_amt}


def summarise(rows: list[dict]) -> dict:
    n = len(rows)
    nets = sorted(r["net"] for r in rows)
    mean = sum(nets) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in nets) / (n - 1))
    k_ex = sum(r["exhausted"] for r in rows)
    k_fp = sum(r["first"] is not None for r in rows)
    firsts = sorted(r["first"] + 1 for r in rows if r["first"] is not None)
    cp = {}
    for c in (63, 126, 252):
        v = [r["cps"].get(c, r["net"]) for r in rows]
        m = sum(v) / n
        cp[c] = {"mean": m, "se": math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1) / n)}
    return {"n": n, "net_mean": mean, "net_se": sd / math.sqrt(n), "net_median": nets[n // 2],
            "net_p10": nets[int(0.1 * n)], "p_net_pos": sum(x > 0 for x in nets) / n,
            "first_payout_k": k_fp, "p_first_payout": k_fp / n, "exhausted_k": k_ex, "p_exhausted": k_ex / n,
            "p_exhausted_ci95": clopper_pearson(k_ex, n), "p_first_ci95": clopper_pearson(k_fp, n),
            "median_first_day": firsts[len(firsts) // 2] if firsts else None,
            "mean_fees": sum(r["fees"] for r in rows) / n, "mean_recv": sum(r["recv"] for r in rows) / n,
            "mean_paid": sum(r["paid"] for r in rows) / n, "checkpoints": cp}


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact binomial (Clopper-Pearson) interval; binomial tails summed in log space (no underflow)."""
    def log_pmf(j, p):
        return (math.lgamma(n + 1) - math.lgamma(j + 1) - math.lgamma(n - j + 1)
                + j * math.log(p) + (n - j) * math.log1p(-p))

    def cdf(kk, p):  # P(X <= kk)
        if kk < 0:
            return 0.0
        if kk >= n:
            return 1.0
        logs = [log_pmf(j, p) for j in range(kk + 1)] if kk < n / 2 else None
        if logs is None:  # use the complement for large kk
            logs = [log_pmf(j, p) for j in range(kk + 1, n + 1)]
            m = max(logs)
            return 1.0 - math.exp(m) * sum(math.exp(x - m) for x in logs)
        m = max(logs)
        return math.exp(m) * sum(math.exp(x - m) for x in logs)

    def bisect(f):
        lo, hi = 1e-12, 1 - 1e-12
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    lower = 0.0 if k == 0 else bisect(lambda p: 1 - cdf(k - 1, p) < alpha / 2)
    upper = 1.0 if k == n else bisect(lambda p: cdf(k, p) > alpha / 2)
    return (lower, upper)
