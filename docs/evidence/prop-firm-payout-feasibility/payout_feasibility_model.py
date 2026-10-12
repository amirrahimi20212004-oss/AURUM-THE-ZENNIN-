"""Futures prop-firm payout-feasibility model (research tool, stdlib only).

What it does
------------
For each plan/account size in ``plan_rules.json`` it simulates repeated
"campaigns": buy an evaluation (or an instant-funded account), trade it
day by day until it passes, breaches or expires, re-buy/reset on failure,
then trade the funded account until the first payout is eligible,
requested and finally paid. It counts each of those outcomes separately
(an eligible or requested payout is NOT a paid payout) and reports net
cash and ROI after every fee and the profit split.

What it does NOT do
-------------------
* It models ONE account at a time. It does not simulate copy trading across
  several accounts: copies share the same daily losses (correlated, not
  independent), and firm account caps, copier restrictions and per-user
  payout limits apply. Never multiply its results by the number of
  accounts; that needs a separate joint simulation.
* It does not know your edge. Every probability it prints is conditional
  on the daily P&L you feed it (a CSV of realised/simulated NET daily P&L,
  or an explicitly labelled illustrative distribution). The built-in
  scenarios, including ``zero_edge``, are warnings, not estimates.
* It does not fill gaps. A rule that is ``null`` (unknown/UNVERIFIED) in
  ``plan_rules.json`` makes that plan fail visibly with the missing field
  names. ``"none"`` means the firm's primary source says the rule does not
  exist.
* It cannot model discretionary payout reviews, news/holding bans,
  scaling plans, or other rules listed under ``unmodelled_rules``; those
  are printed next to every result.
* No network access, no credentials.

Daily P&L input
---------------
CSV with a header row containing at least ``net_pnl`` (USD per day, net of
commissions, exchange fees and slippage, at the contract size you intend
to trade). Optional columns ``intraday_low`` and ``intraday_high``: the
worst and best open P&L during the day relative to the day's starting
balance (``intraday_low <= min(0, net_pnl)``,
``intraday_high >= max(0, net_pnl)``). Days are resampled in blocks of
consecutive days (``--block``) to keep streaks.

Plans with an intraday-trailing drawdown or any daily loss limit need
intraday excursions. Without the intraday columns such plans are refused
unless ``--assume-close-only`` is passed, in which case results are tagged
``OPTIMISTIC_NO_INTRADAY`` (closing P&L never shows intraday dips).

Usage
-----
    python3 payout_feasibility_model.py --rules-only
    python3 payout_feasibility_model.py --scenarios default --sims 2000
    python3 payout_feasibility_model.py --pnl-csv my_daily_pnl.csv --sims 5000
    python3 payout_feasibility_model.py --plans "MFF-*-50K" --scenarios default

Run ``--help`` for every option.
"""

from __future__ import annotations

import argparse
import csv
import fnmatch
import json
import math
import random
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
DEFAULT_RULES = HERE / "plan_rules.json"

TRADING_DAYS_PER_MONTH = 21  # recurring fees are charged every 21 trading days
NONE = "none"  # rule explicitly absent per primary source
# --strict accepts only primary-sourced values with no conservative
# approximation or assumption.
STRICT_OK = ("VERIFIED", "SOURCED", "ADJUDICATED", "HIGH")


class UnknownRule(Exception):
    """A rule the simulation needs is unknown or UNVERIFIED."""


# ---------------------------------------------------------------------------
# Plan rules
# ---------------------------------------------------------------------------


@dataclass
class Plan:
    id: str
    firm: str
    plan: str
    size: int
    raw: Dict[str, Any]
    missing: List[str] = field(default_factory=list)
    strict: bool = False

    # -- accessors ---------------------------------------------------------
    def get(self, path: str, required: bool = True) -> Any:
        """Return a rule value. ``None`` (unknown) is recorded as missing.

        In strict mode a value whose evidence level is not in STRICT_OK
        (e.g. ADJUDICATED+ASSUMPTION or ASSUMED) also counts as missing.
        """
        node: Any = self.raw
        for part in path.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if node is None and required:
            self.missing.append(path)
        elif (
            node is not None
            and required
            and self.strict
            and self.confidence(path) not in STRICT_OK
        ):
            self.missing.append(f"{path} [{self.confidence(path)} confidence]")
        return node

    def num_or_none(self, path: str) -> Optional[float]:
        """Numeric rule where "none" (rule absent) maps to Python None."""
        v = self.get(path)
        if v is None or v == NONE:
            return None
        return float(v)

    def num(self, path: str, none_as: float = 0.0) -> float:
        """Numeric rule where "none" (rule absent) maps to ``none_as``.

        Unknown (null) is recorded as missing; 0.0 is returned only so
        validation can finish collecting every gap before refusing.
        """
        v = self.get(path)
        if v is None:
            return 0.0
        return none_as if v == NONE else float(v)

    @property
    def unmodelled(self) -> List[str]:
        return list(self.raw.get("unmodelled_rules", []))

    @property
    def assumptions(self) -> List[str]:
        return list(self.raw.get("assumptions", []))

    def confidence(self, path: str) -> str:
        """Evidence level from plan_rules.json field_confidence: VERIFIED
        (researcher and independent verifier both saw it on a primary page),
        SOURCED (one agent quoted it from a primary page), ADJUDICATED,
        ADJUDICATED+ASSUMPTION, ASSUMED, CONTRADICTED or UNVERIFIED."""
        return str(self.raw.get("field_confidence", {}).get(path, "SOURCED"))


@dataclass
class StageRules:
    target: Optional[float]  # None in funded stage
    dd: float
    dd_type: str  # static | eod_trailing | intraday_trailing
    enforcement: str  # realtime (intraday equity) | end_of_day (closing balance only)
    dd_lock: Optional[float]  # threshold level (vs start) at which trailing stops
    dll: Optional[float]
    dll_type: str  # none | hard_breach | soft_day_stop
    consistency: Optional[float]  # max share of total profit from one day
    min_days: int
    max_days: Optional[int]
    forced_transition_profit: Optional[float] = (
        None  # a day at/above this ends the sim path
    )


@dataclass
class PayoutRules:
    min_cycle_days: int
    min_qualifying_days: int
    qualifying_min_profit: Optional[float]
    buffer: float
    min_amount: float
    max_first: Optional[float]
    max_pct: Optional[float]
    split: float
    post_payout: str  # unchanged | locks_at_start_balance | locks_at_offset
    post_payout_offset: float  # lock level (vs start) for locks_at_offset
    processing_days: int


@dataclass
class CompiledPlan:
    plan: Plan
    has_eval: bool
    fee: float
    billing: str
    reset_fee: Optional[float]
    activation_fee: float
    funded_monthly_fee: float
    evaluation: Optional[StageRules]
    funded: StageRules
    payout: PayoutRules

    @property
    def needs_intraday(self) -> bool:
        stages = [self.funded] + ([self.evaluation] if self.evaluation else [])
        return any(
            s.enforcement == "realtime"
            or s.dd_type == "intraday_trailing"
            or s.dll is not None
            for s in stages
        )


def _stage(p: Plan, prefix: str, has_target: bool) -> StageRules:
    dd_type = p.get(f"{prefix}.drawdown_type")
    if dd_type not in (None, "static", "eod_trailing", "intraday_trailing"):
        p.missing.append(f"{prefix}.drawdown_type (unsupported: {dd_type})")
    dll = p.num_or_none(f"{prefix}.daily_loss_limit")
    dll_type = p.get(f"{prefix}.daily_loss_type")
    if dll is None and dll_type not in (None, NONE):
        dll_type = NONE
    if dll is not None and dll_type not in ("hard_breach", "soft_day_stop"):
        p.missing.append(f"{prefix}.daily_loss_type")
    enforcement = p.get(f"{prefix}.drawdown_enforcement")
    if enforcement not in (None, "realtime", "end_of_day"):
        p.missing.append(f"{prefix}.drawdown_enforcement (unsupported: {enforcement})")
    lock = p.get(f"{prefix}.drawdown_lock_offset") if dd_type != "static" else NONE
    max_days = p.num_or_none(f"{prefix}.max_trading_days") if has_target else None
    forced = p.get(f"{prefix}.forced_transition_day_profit", required=False)
    return StageRules(
        target=p.num_or_none(f"{prefix}.profit_target") if has_target else None,
        dd=p.num(f"{prefix}.max_drawdown"),
        dd_type=dd_type or "static",
        enforcement=enforcement or "realtime",
        dd_lock=None if lock in (None, NONE) else float(lock),
        dll=dll,
        dll_type=dll_type or NONE,
        consistency=p.num_or_none(f"{prefix}.consistency_max_day_share"),
        min_days=int(p.num(f"{prefix}.min_days")) if has_target else 0,
        max_days=int(max_days) if max_days else None,
        forced_transition_profit=None if forced in (None, NONE) else float(forced),
    )


def compile_plan(p: Plan, pricing: str, strict: bool = False) -> CompiledPlan:
    """Validate a plan's rules. Raises UnknownRule listing every gap."""
    p.missing = []
    p.strict = strict
    has_eval = p.get("evaluation.present")
    fee_key = "costs.eval_fee_full" if pricing == "full" else "costs.eval_fee_displayed"
    fee = p.get(fee_key)
    billing = p.get("costs.billing")
    if billing not in (None, "one_time", "monthly"):
        p.missing.append(f"costs.billing (unsupported: {billing})")
    # Optional: when unknown, a re-attempt is priced as a new evaluation (conservative).
    reset = p.get("costs.reset_fee", required=False)
    activation = p.get("costs.activation_fee")
    funded_monthly = p.get("costs.funded_monthly_fee")

    evaluation = _stage(p, "evaluation", True) if has_eval else None
    if evaluation is not None and evaluation.target is None:
        p.missing.append("evaluation.profit_target")
    funded = _stage(p, "funded", False)

    q = p.get("payout.qualifying_day_min_profit")
    max_first = p.get("payout.max_first_amount")
    max_pct = p.get("payout.max_pct_of_profit")
    post = p.get("payout.post_payout_threshold")
    post_offset = 0.0
    if isinstance(post, (int, float)):
        post, post_offset = "locks_at_offset", float(post)
    elif post not in (None, "unchanged", "locks_at_start_balance"):
        p.missing.append(f"payout.post_payout_threshold (unsupported: {post})")
    payout = PayoutRules(
        min_cycle_days=int(p.num("payout.min_cycle_days")),
        min_qualifying_days=int(p.num("payout.min_qualifying_days")),
        qualifying_min_profit=None if q in (None, NONE) else float(q),
        buffer=p.num("payout.buffer"),
        min_amount=p.num("payout.min_amount"),
        max_first=None if max_first in (None, NONE) else float(max_first),
        max_pct=None if max_pct in (None, NONE) else float(max_pct),
        split=p.num("payout.trader_split_first"),
        post_payout=post or "unchanged",
        post_payout_offset=post_offset,
        processing_days=int(p.num("payout.processing_business_days")),
    )
    if p.missing:
        raise UnknownRule(", ".join(sorted(set(p.missing))))
    return CompiledPlan(
        plan=p,
        has_eval=bool(has_eval),
        fee=float(fee),
        billing=billing,
        reset_fee=None if reset in (None, NONE) else float(reset),
        activation_fee=float(activation),
        funded_monthly_fee=float(funded_monthly),
        evaluation=evaluation,
        funded=funded,
        payout=payout,
    )


def load_plans(path: Path) -> Tuple[Dict[str, Any], List[Plan]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    plans = [
        Plan(id=r["id"], firm=r["firm"], plan=r["plan"], size=int(r["size"]), raw=r)
        for r in data["plans"]
    ]
    return data, plans


# ---------------------------------------------------------------------------
# Daily P&L sources. Each returns a callable rng -> iterator of days, where a
# day is (net_pnl, intraday_low, intraday_high), all relative to day start.
# ---------------------------------------------------------------------------

Day = Tuple[float, float, float]


@dataclass
class PnlSource:
    name: str
    description: str
    has_intraday: bool
    draw: Callable[[random.Random], Callable[[], Day]]
    tags: List[str] = field(default_factory=list)


def csv_source(path: Path, column: str, block: int, scale: float) -> PnlSource:
    days: List[Day] = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        if column not in cols:
            raise SystemExit(f"{path}: column {column!r} not found (have {cols})")
        intraday = "intraday_low" in cols and "intraday_high" in cols
        for row in reader:
            if row.get(column, "").strip() == "":
                continue
            pnl = float(row[column]) * scale
            if intraday:
                lo = float(row["intraday_low"]) * scale
                hi = float(row["intraday_high"]) * scale
                if lo > min(0.0, pnl) + 1e-9 or hi < max(0.0, pnl) - 1e-9:
                    raise SystemExit(
                        f"{path}: intraday_low/high inconsistent with {column}: {row}"
                    )
            else:
                lo, hi = min(0.0, pnl), max(0.0, pnl)
            days.append((pnl, lo, hi))
    if len(days) < 20:
        raise SystemExit(f"{path}: only {len(days)} days; need a much larger sample")
    n = len(days)

    def make(rng: random.Random) -> Callable[[], Day]:
        state = {"i": rng.randrange(n), "left": block}

        def nxt() -> Day:
            if state["left"] == 0:
                state["i"], state["left"] = rng.randrange(n), block
            d = days[state["i"] % n]
            state["i"] += 1
            state["left"] -= 1
            return d

        return nxt

    mean = statistics.fmean(d[0] for d in days)
    sd = statistics.pstdev(d[0] for d in days)
    return PnlSource(
        name=f"csv:{path.name}",
        description=f"{n} days, block={block}, scale={scale}, mean={mean:.2f}, sd={sd:.2f}",
        has_intraday=intraday,
        draw=make,
    )


def parametric_source(
    name: str, mean: float, sd: float, dist: str, df: float = 4.0
) -> PnlSource:
    """Illustrative distribution with Brownian-bridge intraday excursions.

    The intraday low/high are sampled from the exact Brownian-bridge
    extreme distributions given the close (independently for low and
    high), so intraday-trailing and daily-loss rules are exercised.
    """

    def make(rng: random.Random) -> Callable[[], Day]:
        t_scale = math.sqrt((df - 2) / df) if dist == "t" else 1.0

        def nxt() -> Day:
            if dist == "t":
                z = rng.gauss(0, 1) / math.sqrt(rng.gammavariate(df / 2, 2 / df))
                x = mean + sd * t_scale * z
            else:
                x = rng.gauss(mean, sd)
            var = sd * sd
            u1, u2 = 1.0 - rng.random(), 1.0 - rng.random()
            lo = (x - math.sqrt(x * x - 2 * var * math.log(u1))) / 2
            hi = (x + math.sqrt(x * x - 2 * var * math.log(u2))) / 2
            return (x, min(lo, 0.0, x), max(hi, 0.0, x))

        return nxt

    return PnlSource(
        name=name,
        description=f"ILLUSTRATIVE {dist} daily P&L mean={mean:+.0f} sd={sd:.0f} USD",
        has_intraday=True,
        draw=make,
        tags=["ILLUSTRATIVE"],
    )


def default_scenarios(sd: float) -> List[PnlSource]:
    """Illustrative only. Means are expressed as a fraction of daily sd."""
    out = []
    for label, k in (
        ("negative_edge_after_costs", -0.05),
        ("zero_edge_WARNING", 0.0),
        ("small_edge", 0.05),
        ("moderate_edge", 0.10),
        ("strong_edge", 0.20),
    ):
        out.append(parametric_source(f"{label}(sd={sd:.0f})", k * sd, sd, "t"))
    return out


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------


class Account:
    """Balance and drawdown threshold, both relative to the starting balance."""

    def __init__(self, rules: StageRules, close_only: bool) -> None:
        self.r = rules
        self.close_only = close_only
        self.balance = 0.0
        self.peak = 0.0
        self.threshold = -rules.dd
        self.locked = False
        self.days = 0
        self.best_day = 0.0

    def _trail(self, peak: float) -> float:
        """Threshold implied by a new peak, honouring the lock level."""
        if self.locked:
            return self.threshold
        new = max(self.threshold, peak - self.r.dd)
        if self.r.dd_lock is not None and new >= self.r.dd_lock:
            self.locked = True
            return self.r.dd_lock
        return new

    def trade_day(self, day: Day) -> bool:
        """Apply one day. Returns False if the account breached."""
        pnl, lo, hi = day
        if self.close_only:
            lo, hi = min(0.0, pnl), max(0.0, pnl)
        r = self.r
        if r.dll is not None and lo <= -r.dll:
            if r.dll_type == "hard_breach":
                return False
            pnl, lo = -r.dll, -r.dll  # soft stop: flattened at the limit for the day
        if r.enforcement == "end_of_day":
            lo = min(0.0, pnl)  # only the closing balance is tested
        threshold = self.threshold
        if r.dd_type == "intraday_trailing":
            # Conservative ordering: the day's high is reached before its low.
            threshold = self._trail(max(self.peak, self.balance + hi))
            self.peak = max(self.peak, self.balance + hi)
            self.threshold = threshold
        if self.balance + lo <= threshold:
            return False
        self.balance += pnl
        self.days += 1
        self.best_day = max(self.best_day, pnl)
        if r.dd_type == "eod_trailing":
            self.peak = max(self.peak, self.balance)
            self.threshold = self._trail(self.peak)
        return self.balance > self.threshold

    def consistency_ok(self, profit: float, best_day: float) -> bool:
        c = self.r.consistency
        return c is None or (profit > 0 and best_day <= c * profit + 1e-9)


@dataclass
class CampaignResult:
    attempts: int = 0
    evals_passed: int = 0
    eval_breaches: int = 0
    eval_expiries: int = 0
    funded_breaches: int = 0
    forced_transitions: int = (
        0  # sim path ended by a forced live move (no payout counted)
    )
    eligible: bool = False  # time/qualifying-day/consistency conditions met
    requested: bool = False  # ...and the requestable amount reached the minimum
    paid: bool = (
        False  # request survived processing (before the honour-rate assumption)
    )
    gross_payout: float = 0.0
    trader_cash: float = 0.0
    fees: float = 0.0
    days: int = 0
    days_to_paid: Optional[int] = None


def run_evaluation(
    cp: CompiledPlan, nxt: Callable[[], Day], close_only: bool, day_cap: int
) -> Tuple[str, int, float]:
    """One evaluation attempt -> (outcome, trading days, recurring fees beyond the first)."""
    r = cp.evaluation
    assert r is not None and r.target is not None
    acct = Account(r, close_only)
    extra_fees = 0.0
    while True:
        if r.max_days is not None and acct.days >= r.max_days:
            return "expired", acct.days, extra_fees
        if acct.days >= day_cap:
            return "horizon", acct.days, extra_fees
        if (
            cp.billing == "monthly"
            and acct.days > 0
            and acct.days % TRADING_DAYS_PER_MONTH == 0
        ):
            extra_fees += cp.fee
        if not acct.trade_day(nxt()):
            return "breached", acct.days, extra_fees
        if (
            acct.balance >= r.target
            and acct.days >= r.min_days
            and acct.consistency_ok(acct.balance, acct.best_day)
        ):
            return "passed", acct.days, extra_fees


def run_funded(
    cp: CompiledPlan,
    nxt: Callable[[], Day],
    close_only: bool,
    day_cap: int,
    res: CampaignResult,
    trade_during_processing: bool = False,
) -> int:
    """Trade a funded account until first payout is paid, breach, or day cap.

    Policy: request the largest permitted first payout as soon as it is
    requestable. By default the trader then stops trading until it is paid
    (the rational policy when the objective is the first payout). With
    ``trade_during_processing`` the account keeps trading and the payout
    counts as PAID only if the account survives the processing period.
    """
    f, pr = cp.funded, cp.payout
    acct = Account(f, close_only)
    qualifying = 0
    pending: Optional[Tuple[float, int]] = None  # (amount, days remaining)
    while acct.days < day_cap:
        if (
            cp.funded_monthly_fee
            and acct.days > 0
            and acct.days % TRADING_DAYS_PER_MONTH == 0
        ):
            res.fees += cp.funded_monthly_fee
        day = nxt()
        alive = acct.trade_day(day)
        if not alive:
            res.funded_breaches += 1
            return acct.days
        if (
            f.forced_transition_profit is not None
            and day[0] >= f.forced_transition_profit
        ):
            # Firm moves the account to live; that day's profit is discarded and
            # nothing is counted as a paid first payout (conservative).
            res.forced_transitions += 1
            return acct.days
        if pending is not None:
            amount, left = pending
            left -= 1
            if left <= 0:
                res.paid = True
                res.gross_payout = amount
                res.trader_cash = amount * pr.split
                return acct.days
            pending = (amount, left)
            continue
        if pr.qualifying_min_profit is None or day[0] >= pr.qualifying_min_profit:
            qualifying += 1
        profit = acct.balance
        if not (
            acct.days >= pr.min_cycle_days
            and qualifying >= pr.min_qualifying_days
            and acct.consistency_ok(profit, acct.best_day)
        ):
            continue
        res.eligible = True
        available = requestable(pr, profit)
        if available < pr.min_amount or available <= 0:
            continue
        res.requested = True
        acct.balance -= available
        if pr.post_payout != "unchanged":
            acct.threshold, acct.locked = pr.post_payout_offset, True
        if pr.processing_days <= 0 or not trade_during_processing:
            res.paid = True
            res.gross_payout = available
            res.trader_cash = available * pr.split
            return acct.days
        pending = (available, pr.processing_days)
    return acct.days


def requestable(pr: PayoutRules, profit: float) -> float:
    """Largest first-payout request permitted at a given funded profit."""
    available = profit - pr.buffer
    if pr.max_pct is not None:
        available = min(available, pr.max_pct * profit)
    if pr.max_first is not None:
        available = min(available, pr.max_first)
    return available


def run_campaign(
    cp: CompiledPlan,
    src: PnlSource,
    rng: random.Random,
    close_only: bool,
    max_attempts: int,
    horizon: int,
    trade_during_processing: bool = False,
) -> CampaignResult:
    res = CampaignResult()
    nxt = src.draw(rng)
    while res.attempts < max_attempts and res.days < horizon and not res.paid:
        first = res.attempts == 0
        res.attempts += 1
        res.fees += (
            cp.fee if (first or cp.reset_fee is None) else min(cp.fee, cp.reset_fee)
        )
        if cp.has_eval:
            outcome, d, extra = run_evaluation(cp, nxt, close_only, horizon - res.days)
            res.days += d
            res.fees += extra
            if outcome != "passed":
                if outcome == "breached":
                    res.eval_breaches += 1
                elif outcome == "expired":
                    res.eval_expiries += 1
                continue
            res.evals_passed += 1
        # Activation is charged on passing, or at purchase for instant-funded plans.
        res.fees += cp.activation_fee
        d = run_funded(
            cp, nxt, close_only, horizon - res.days, res, trade_during_processing
        )
        res.days += d
        if res.paid:
            res.days_to_paid = res.days + cp.payout.processing_days
    return res


@dataclass
class Summary:
    plan_id: str
    source: str
    tags: List[str]
    sims: int
    p_pass_per_attempt: Optional[float]
    p_eligible: float
    p_requested: float
    p_paid: float  # paid-if-honoured x honour_rate
    p_forced_live: float
    se_paid: float
    mean_attempts: float
    median_days_to_paid: Optional[float]
    mean_fees: float
    mean_trader_cash: float
    mean_net: float
    net_p10: float
    net_p50: float
    net_p90: float
    roi: Optional[float]
    honour_rate: float


def s_forced(runs: Sequence[CampaignResult]) -> float:
    return sum(r.forced_transitions > 0 for r in runs) / max(1, len(runs))


def summarise(
    cp: CompiledPlan,
    src: PnlSource,
    results: Sequence[CampaignResult],
    honour: float,
    tags: List[str],
) -> Summary:
    n = len(results)
    attempts = sum(r.attempts for r in results)
    evals = sum(r.evals_passed + r.eval_breaches + r.eval_expiries for r in results)
    p_paid = sum(r.paid for r in results) / n * honour
    # Honour rate: expected fraction of compliant, processed requests the firm actually pays.
    nets = sorted(r.trader_cash * honour - r.fees for r in results)
    mean_fees = statistics.fmean(r.fees for r in results)
    mean_cash = statistics.fmean(r.trader_cash for r in results) * honour
    days = [r.days_to_paid for r in results if r.days_to_paid is not None]

    def q(p: float) -> float:
        return nets[min(n - 1, max(0, int(p * n)))]

    return Summary(
        plan_id=cp.plan.id,
        source=src.name,
        tags=tags,
        sims=n,
        p_pass_per_attempt=(
            (sum(r.evals_passed for r in results) / evals)
            if (cp.has_eval and evals)
            else None
        ),
        p_eligible=sum(r.eligible for r in results) / n,
        p_requested=sum(r.requested for r in results) / n,
        p_paid=p_paid,
        p_forced_live=sum(r.forced_transitions > 0 for r in results) / n,
        se_paid=math.sqrt(p_paid * (1 - p_paid) / n),
        mean_attempts=attempts / n,
        median_days_to_paid=statistics.median(days) if days else None,
        mean_fees=mean_fees,
        mean_trader_cash=mean_cash,
        mean_net=mean_cash - mean_fees,
        net_p10=q(0.10),
        net_p50=q(0.50),
        net_p90=q(0.90),
        roi=(mean_cash - mean_fees) / mean_fees if mean_fees > 0 else None,
        honour_rate=honour,
    )


# ---------------------------------------------------------------------------
# Rule-only comparisons (no P&L assumptions)
# ---------------------------------------------------------------------------


def min_funded_profit(pr: PayoutRules) -> float:
    """Smallest funded profit at which a first request is possible by rule."""
    need = pr.buffer + max(pr.min_amount, 0.01)
    if pr.max_pct:
        need = max(need, pr.min_amount / pr.max_pct)
    if pr.qualifying_min_profit:
        need = max(need, pr.min_qualifying_days * pr.qualifying_min_profit)
    return need


def rules_only_row(cp: CompiledPlan) -> Dict[str, Any]:
    """Mechanical facts implied by the rules alone."""
    ev = cp.evaluation
    pr = cp.payout
    min_eval_days = max(1, ev.min_days) if ev else 0
    min_funded_days = max(1, pr.min_cycle_days, pr.min_qualifying_days)
    first_outlay = cp.fee + cp.activation_fee
    cushion_ratio = None
    if ev and ev.target:
        cushion_ratio = ev.dd / ev.target
    return {
        "plan_id": cp.plan.id,
        "firm": cp.plan.firm,
        "plan": cp.plan.plan,
        "size": cp.plan.size,
        "min_cash_to_funded": round(first_outlay, 2),
        "billing": cp.billing,
        "reset_fee": cp.reset_fee,
        "min_trading_days_to_first_payout_request": min_eval_days + min_funded_days,
        "plus_processing_business_days": pr.processing_days,
        "eval_target": ev.target if ev else None,
        "eval_dd": ev.dd if ev else None,
        "eval_dd_type": ev.dd_type if ev else None,
        "eval_dd_over_target": round(cushion_ratio, 2) if cushion_ratio else None,
        "funded_dd": cp.funded.dd,
        "funded_dd_type": cp.funded.dd_type,
        "funded_dd_lock": cp.funded.dd_lock,
        "funded_dll": cp.funded.dll,
        "funded_consistency": cp.funded.consistency,
        "min_funded_profit_for_first_request": round(min_funded_profit(pr), 2),
        "trader_split_first": pr.split,
        "max_first_payout": pr.max_first,
        "unmodelled_rules": cp.plan.unmodelled,
        "eval_enforcement": ev.enforcement if ev else None,
        "funded_enforcement": cp.funded.enforcement,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _fmt(x: Optional[float], pct: bool = False, money: bool = False) -> str:
    if x is None:
        return "n/a"
    if pct:
        return f"{100 * x:5.1f}%"
    if money:
        return f"{x:9,.0f}"
    return f"{x:.2f}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        "--rules",
        type=Path,
        default=DEFAULT_RULES,
        help="plan rules JSON (default: plan_rules.json beside this file)",
    )
    ap.add_argument(
        "--plans",
        default="*",
        help="comma-separated glob(s) over plan ids, e.g. 'MFF-*-50K,TPT-*'",
    )
    ap.add_argument(
        "--rules-only", action="store_true", help="print rule-only comparisons and exit"
    )
    ap.add_argument(
        "--pnl-csv", type=Path, help="CSV of realised/simulated NET daily P&L in USD"
    )
    ap.add_argument("--pnl-column", default="net_pnl")
    ap.add_argument(
        "--block",
        type=int,
        default=5,
        help="bootstrap block length in trading days (CSV input)",
    )
    ap.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="multiply CSV P&L (e.g. contract-count change)",
    )
    ap.add_argument(
        "--scenarios",
        choices=["default", "none"],
        default="none",
        help="add the illustrative scenario set",
    )
    ap.add_argument(
        "--scenario-sd",
        type=float,
        default=400.0,
        help="daily P&L sd (USD) for illustrative scenarios",
    )
    ap.add_argument(
        "--scenario",
        action="append",
        default=[],
        metavar="NAME:MEAN:SD[:normal|t]",
        help="custom illustrative scenario (repeatable)",
    )
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument(
        "--max-attempts",
        type=int,
        default=3,
        help="evaluation purchases/resets allowed per campaign (budget)",
    )
    ap.add_argument(
        "--horizon", type=int, default=126, help="max trading days per campaign"
    )
    ap.add_argument(
        "--pricing",
        choices=["full", "displayed"],
        default="full",
        help="list price (default) or currently displayed promo price",
    )
    ap.add_argument(
        "--honour-rate",
        type=float,
        default=1.0,
        help="ASSUMPTION: share of compliant processed payouts actually paid",
    )
    ap.add_argument(
        "--trade-during-processing",
        action="store_true",
        help="keep trading after the first request (payout void if breached before paid)",
    )
    ap.add_argument(
        "--assume-close-only",
        action="store_true",
        help="allow intraday-rule plans without intraday data (OPTIMISTIC)",
    )
    ap.add_argument(
        "--strict",
        action="store_true",
        help="refuse plans with any model input that rests on an assumption or approximation (accepts VERIFIED, SOURCED, ADJUDICATED only)",
    )
    ap.add_argument(
        "--price",
        action="append",
        default=[],
        metavar="PLAN_GLOB=USD",
        help="override the purchase price, e.g. the price you see at checkout (repeatable)",
    )
    ap.add_argument("--json-out", type=Path, help="write all results as JSON")
    args = ap.parse_args(argv)

    meta, plans = load_plans(args.rules)
    globs = [g.strip() for g in args.plans.split(",") if g.strip()]
    plans = [p for p in plans if any(fnmatch.fnmatch(p.id, g) for g in globs)]
    if not plans:
        print("no plans match", args.plans, file=sys.stderr)
        return 2

    for spec in args.price:
        glob, _, usd = spec.partition("=")
        for p in plans:
            if fnmatch.fnmatch(p.id, glob):
                costs = p.raw.setdefault("costs", {})
                costs["eval_fee_full"] = costs["eval_fee_displayed"] = float(usd)
                conf = p.raw.setdefault("field_confidence", {})
                conf["costs.eval_fee_full"] = conf["costs.eval_fee_displayed"] = "HIGH"
                p.raw.setdefault("assumptions", []).append(
                    f"price overridden by user: {usd}"
                )

    compiled: List[CompiledPlan] = []
    refused: List[Tuple[str, str]] = []
    for p in plans:
        try:
            compiled.append(compile_plan(p, args.pricing, args.strict))
        except UnknownRule as e:
            refused.append((p.id, str(e)))

    print(
        f"Rules: {args.rules.name} (checked {meta.get('date_checked')}); pricing={args.pricing}"
    )
    print(
        f"{len(compiled)} plan(s) simulable, {len(refused)} refused for unknown rules.\n"
    )
    for pid, why in refused:
        print(f"REFUSED {pid}: UNKNOWN/UNVERIFIED -> {why}")
    if refused:
        print()

    out: Dict[str, Any] = {
        "date_checked": meta.get("date_checked"),
        "pricing": args.pricing,
        "refused": refused,
    }

    if args.rules_only:
        rows = [rules_only_row(cp) for cp in compiled]
        out["rules_only"] = rows
        hdr = f"{'plan':34} {'cash->funded':>12} {'bill':>8} {'min days':>8} {'+proc':>5} {'evalDD/tgt':>10} {'funded DD':>10} {'type':>17} {'1st req min':>11} {'split':>5}"
        print(hdr)
        for r in sorted(rows, key=lambda r: r["min_cash_to_funded"]):
            print(
                f"{r['plan_id']:34} {r['min_cash_to_funded']:12,.0f} {r['billing']:>8} "
                f"{r['min_trading_days_to_first_payout_request']:8d} {r['plus_processing_business_days']:5d} "
                f"{_fmt(r['eval_dd_over_target']):>10} {r['funded_dd']:10,.0f} {r['funded_dd_type']:>17} "
                f"{r['min_funded_profit_for_first_request']:11,.0f} {r['trader_split_first']:5.2f}"
            )
        if args.json_out:
            args.json_out.write_text(json.dumps(out, indent=2))
        return 0

    sources: List[PnlSource] = []
    if args.pnl_csv:
        sources.append(
            csv_source(args.pnl_csv, args.pnl_column, args.block, args.scale)
        )
    if args.scenarios == "default":
        sources.extend(default_scenarios(args.scenario_sd))
    for spec in args.scenario:
        parts = spec.split(":")
        if len(parts) not in (3, 4):
            print(f"bad --scenario {spec!r}", file=sys.stderr)
            return 2
        sources.append(
            parametric_source(
                parts[0],
                float(parts[1]),
                float(parts[2]),
                parts[3] if len(parts) == 4 else "normal",
            )
        )
    if not sources:
        print(
            "No P&L input. Pass --pnl-csv, --scenarios default, or --scenario. (Use --rules-only for rule comparisons.)"
        )
        return 2

    print(
        f"honour_rate={args.honour_rate} (ASSUMPTION), max_attempts={args.max_attempts}, horizon={args.horizon} trading days, sims={args.sims}"
    )
    print(
        "Columns: pass/att = evaluation pass rate per attempt; elig/req/paid = share of campaigns reaching first-payout"
    )
    print(
        "eligibility / request / PAID (paid = survived processing); net = trader cash x honour - all fees (USD).\n"
    )
    results: List[Summary] = []
    for src in sources:
        print(f"== {src.name}: {src.description}")
        hdr = f"{'plan':34} {'pass/att':>8} {'elig':>6} {'req':>6} {'paid':>6} {'±se':>5} {'days':>5} {'fees':>9} {'mean net':>9} {'p10':>9} {'p50':>9} {'p90':>9} {'ROI':>7}  tags"
        print(hdr)
        for cp in compiled:
            tags = list(src.tags)
            if cp.needs_intraday and not src.has_intraday:
                if not args.assume_close_only:
                    print(
                        f"{cp.plan.id:34} REFUSED: plan has intraday rules; CSV lacks intraday_low/high (see --assume-close-only)"
                    )
                    continue
                tags.append("OPTIMISTIC_NO_INTRADAY")
            if cp.plan.unmodelled:
                tags.append(f"UNMODELLED_RULES={len(cp.plan.unmodelled)}")
            if cp.plan.assumptions:
                tags.append(f"CONSERVATIVE_ASSUMPTIONS={len(cp.plan.assumptions)}")
            rng = random.Random(f"{args.seed}|{src.name}|{cp.plan.id}")
            close_only = args.assume_close_only and not src.has_intraday
            runs = [
                run_campaign(
                    cp,
                    src,
                    rng,
                    close_only,
                    args.max_attempts,
                    args.horizon,
                    args.trade_during_processing,
                )
                for _ in range(args.sims)
            ]
            if cp.funded.forced_transition_profit is not None:
                tags.append(f"FORCED_LIVE={100 * s_forced(runs):.1f}%")
            s = summarise(cp, src, runs, args.honour_rate, tags)
            results.append(s)
            print(
                f"{s.plan_id:34} {_fmt(s.p_pass_per_attempt, pct=True):>8} {_fmt(s.p_eligible, pct=True):>6} "
                f"{_fmt(s.p_requested, pct=True):>6} {_fmt(s.p_paid, pct=True):>6} {100 * s.se_paid:5.1f} "
                f"{(f'{s.median_days_to_paid:.0f}' if s.median_days_to_paid is not None else 'n/a'):>5} "
                f"{s.mean_fees:9,.0f} {s.mean_net:9,.0f} {s.net_p10:9,.0f} {s.net_p50:9,.0f} {s.net_p90:9,.0f} "
                f"{_fmt(s.roi, pct=True):>7}  {','.join(tags)}"
            )
        print()
    out["results"] = [s.__dict__ for s in results]
    out["unmodelled_rules"] = {cp.plan.id: cp.plan.unmodelled for cp in compiled}
    out["assumptions"] = {cp.plan.id: cp.plan.assumptions for cp in compiled}
    if args.json_out:
        args.json_out.write_text(json.dumps(out, indent=2))
    print(
        "SINGLE-ACCOUNT RESULTS ONLY: do not multiply by the number of copied accounts. Copies share"
    )
    print(
        "the same daily losses, and firm account caps, copier rules and payout limits apply."
    )
    print(
        "These are conditional simulations, not payout probabilities. Unmodelled rules and discretionary"
    )
    print(
        "payout reviews can only lower the paid rate. Replace illustrative scenarios with real net daily P&L."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
