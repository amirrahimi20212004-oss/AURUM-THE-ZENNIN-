"""P900 — first-funded-payout simulator on validated inputs only.

What goes in, and its grade
---------------------------
* TRADE SHAPE. The empirical per-session R of one P834 cell graded
  `stands` (15, 30 or 60-minute range on the five-minute tape). The
  shape -- mostly +1 / -1 with a tail of close exits -- is measured.
* GROSS EDGE. Set by SCENARIO, never taken from the sample. P834 found
  no cell that clears both the family-wise null and transfer, so the
  sample mean is not evidence and is removed: every session's R is
  demeaned and a scenario gross edge g is added back.
      g = 0        central. No validated edge.
      g = -0.0077  the lower edge of P834's population 95% interval
                   (2 x 0.00384 below zero)
      g = +0.0077  the upper edge
* FRICTION. Measured, per session, through P820's burden identity:
  (spread + 0.3107 bp stop exit) / stop_bp. Spread from P831's
  one-second tape. Commission on micros is ASSUMED at $1.00 a round
  turn per contract and is a parameter.
* SIZING. Whole contracts. Dollar risk per contract is the session's
  stop width in bp times today's price times the multiplier, so on a
  wide-stop day a fixed risk budget buys fewer contracts and on some
  days none. A day that sizes to zero is not traded. CFD sizing is
  treated as continuous.
* RULES. P800's firm registry, retrieved 2026-09-24 with per-firm
  grades. Imported, not re-typed.

Sessions are drawn with replacement. One trade a session; ORB fires at
most once a day by construction.

Known optimism, stated
----------------------
Without `Cell.mae`, a session that ends as a WINNER cannot breach
intraday, which flatters pass rates materially at high risk: ES
30-minute winners have a median adverse excursion of 0.31 R and 46%
of them reach 0.33 R. Every P900 headline uses the measured MAE.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

EXIT_BP = 0.3107


@dataclass(frozen=True)
class Venue:
    name: str
    size: float
    fee: float
    phases: tuple            # ((target_frac, min_days), ...)
    dd: float                # max drawdown, fraction of start
    trailing: bool           # EOD trailing, locking at start
    daily: float | None      # daily loss limit, fraction of start
    gate_days: int           # funded: trading days before first claim
    gate_profit: float       # funded: profit fraction needed to claim
    split: float
    continuous: bool         # CFD lot granularity treated as continuous
    consistency: float | None = None
    # funded: best single day may be at most this share of total profit
    # at the claim. FundedNext states a consistency rule on Rapid Pro
    # FUNDED accounts and P800 could not locate its percentage, so it is
    # swept rather than assumed.


@dataclass
class Cell:
    """One instrument at one opening-range length, as sessions."""
    name: str
    r: list[float]           # gross R per session
    stop_bp: list[float]
    spread_bp: float
    price: float             # current price, median of last 250
    mult: float              # $ per point per contract (micro), 0 = CFD
    comm_rt: float = 1.00    # ASSUMED $ per contract round turn
    exit_bp: float = EXIT_BP  # P833 stop-exit cost; a parameter so it can be stressed
    mae: list[float] | None = None
    # MEASURED worst adverse excursion in R before exit, per session,
    # from the five-minute tape with the entry bar's adverse extreme
    # charged. When present, a winning session that dips to the floor
    # intraday is a breach, which removes the simulator's one optimism
    mean_r: float = field(init=False)

    def __post_init__(self):
        self.mean_r = sum(self.r) / len(self.r)

    def session(self, i: int, g: float) -> tuple[float, float]:
        """(net R before commission, $ risk per contract) for session i."""
        sb = self.stop_bp[i]
        net = self.r[i] - self.mean_r + g - (self.spread_bp + self.exit_bp) / sb
        dpc = self.price * sb / 1e4 * self.mult if self.mult else 0.0
        return net, dpc


@dataclass
class Plan:
    risk: float                       # fraction of starting balance
    ratchet_at: float | None = None   # halve risk past this share of target
    weekly_stop_r: float | None = None
    monthly_stop_r: float | None = None
    fit_floor: bool = False
    abandon: bool = False
    miss: float = 0.0
    # probability that a session's trade is not taken at all (platform,
    # connection, operator). The session still passes on the clock
    # stop trading an account -- count it failed and buy the next --
    # once a full-size stop would reach the floor. Exact under this
    # simulator: no trade is ever taken where an unrecorded winner's
    # excursion could breach
    # never take a position whose full stop would reach the floor:
    # size down to 95% of the remaining distance. With it, only a full
    # stop can breach and the simulator's one known optimism -- winners'
    # unrecorded intraday excursions -- cannot matter


def _stage(cell, venue, plan, g, rng, days_left, target, min_days,
           claim=False):
    """Run one account stage. Returns (outcome, days_used, profit_frac).

    outcome: 'pass' | 'breach' | 'expire'
    """
    bal = 0.0                     # P&L as a fraction of the start
    peak = 0.0
    floor = -venue.dd
    traded = 0
    used = 0
    week_pl = month_pl = 0.0
    best_day = 0.0
    n = len(cell.r)
    while used < days_left:
        used += 1
        if used % 5 == 1:
            week_pl = 0.0
        if used % 21 == 1:
            month_pl = 0.0
        if plan.weekly_stop_r is not None and \
                week_pl <= -plan.weekly_stop_r * plan.risk:
            continue
        if plan.monthly_stop_r is not None and \
                month_pl <= -plan.monthly_stop_r * plan.risk:
            continue
        risk = plan.risk
        if plan.ratchet_at is not None and target and \
                bal >= plan.ratchet_at * target:
            risk = plan.risk / 2
        if plan.miss and getattr(rng, "miss", rng).random() < plan.miss:
            rng.randrange(n)                   # the session goes by
            continue
        if plan.fit_floor:
            risk = min(risk, 0.95 * (bal - floor))
        if plan.abandon and bal - floor <= risk:
            return "breach", used, bal
        i = rng.randrange(n)
        net, dpc = cell.session(i, g)
        if venue.continuous:
            frac = risk
            pl = net * frac
        else:
            k = int(risk * venue.size // dpc) if dpc > 0 else 0
            if k == 0:
                continue                      # cannot size; no trade
            frac = k * dpc / venue.size
            pl = net * frac - k * cell.comm_rt / venue.size
        traded += 1
        # intraday: a losing session touches its full stop; a winner
        # touches its measured adverse excursion when one is supplied
        if cell.mae is not None:
            low = bal - max(cell.mae[i] * frac, -min(pl, 0.0))
        else:
            low = bal + min(pl, 0.0)
        if venue.daily is not None and min(pl, 0.0) <= -venue.daily:
            return "breach", used, bal + pl
        if low <= floor:
            return "breach", used, low
        bal += pl
        best_day = max(best_day, pl)
        week_pl += pl
        month_pl += pl
        if venue.trailing and bal > peak:
            peak = bal
            floor = min(peak - venue.dd, 0.0)     # locks at start
        if claim:
            ok = venue.consistency is None or \
                best_day <= venue.consistency * bal
            if traded >= min_days and bal >= target and ok:
                return "pass", used, bal
        elif bal >= target and traded >= min_days:
            return "pass", used, bal
    return "expire", used, bal


def attempt(cell, venue, plan, g, rng, days_left):
    """One purchased account, start to first claim or failure.

    Returns (paid: bool, days_used, stage_reached, payout_frac).
    """
    used = 0
    for target, min_days in venue.phases:
        out, d, _ = _stage(cell, venue, plan, g, rng, days_left - used,
                           target, min_days)
        used += d
        if out != "pass":
            return False, used, "eval_" + out, 0.0
    out, d, prof = _stage(cell, venue, plan, g, rng, days_left - used,
                          venue.gate_profit, venue.gate_days, claim=True)
    used += d
    if out == "pass":
        return True, used, "paid", prof
    return False, used, "funded_" + out, 0.0


def campaign(cell, venue, plan, g, *, window=64, budget=None, paths=4000,
             seed=900, accounts=1, stagger=0, unlimited_horizon=False):
    """Sequential attempts inside a window, optionally N slots in parallel.

    `accounts` slots each buy accounts back to back until the window or
    the fee budget runs out. With stagger 0 every slot sees the SAME
    session draw on the same calendar day -- identical execution. With
    stagger s, slot j starts s*j days later but still shares the
    calendar's sessions.
    """
    hits = 0
    fees_total = 0.0
    first_day = []
    payout_frac_sum = 0.0
    stage_count: dict[str, int] = {}
    for p in range(paths):
        rng_cal = random.Random(seed * 1_000_003 + p)
        rng_miss = random.Random(seed * 7_000_003 + p)
        cal = [rng_cal.randrange(len(cell.r)) for _ in range(window + 400)]
        got = False
        best_day = None
        fees = 0.0
        payout = 0.0
        for j in range(accounts):
            day = j * stagger
            while day < window:
                if budget is not None and fees + venue.fee > budget:
                    break
                fees += venue.fee
                rng = _Cal(cal, day, rng_miss)
                horizon = (10_000 if unlimited_horizon else window - day)
                paid, used, stage, prof = attempt(cell, venue, plan, g,
                                                  rng, horizon)
                stage_count[stage] = stage_count.get(stage, 0) + 1
                if paid:
                    got = True
                    payout += prof * venue.size * venue.split
                    d = day + used
                    best_day = d if best_day is None else min(best_day, d)
                    break
                day += used
                if unlimited_horizon:
                    break
        hits += got
        fees_total += fees
        payout_frac_sum += payout
        if best_day is not None:
            first_day.append(best_day)
    first_day.sort()
    return {
        "p_payout": hits / paths,
        "mean_fees": fees_total / paths,
        "mean_payout_usd": payout_frac_sum / paths,
        "median_day_to_payout": first_day[len(first_day) // 2]
        if first_day else None,
        "stages": stage_count,
    }


class _Cal:
    """A session source that reads a shared calendar from day `start`."""

    def __init__(self, cal, start, miss=None):
        self.cal, self.k = cal, start
        self.miss = miss

    def randrange(self, _n):
        v = self.cal[self.k]
        self.k += 1
        return v


def single(cell, venue, plan, g, *, paths=4000, seed=900, horizon=10_000):
    """One account, no window: the per-attempt probabilities."""
    rng = random.Random(seed)
    out = {"pass_eval": 0, "paid": 0, "eval_breach": 0, "eval_expire": 0,
           "funded_breach": 0, "funded_expire": 0, "daily": 0}
    days = []
    for _ in range(paths):
        paid, used, stage, _ = attempt(cell, venue, plan, g, rng, horizon)
        if stage == "paid" or stage.startswith("funded"):
            out["pass_eval"] += 1
        if paid:
            out["paid"] += 1
            days.append(used)
        else:
            out[stage] += 1
    days.sort()
    res = {k: v / paths for k, v in out.items()}
    res["median_days_paid"] = days[len(days) // 2] if days else None
    return res
