"""P800 phase 3: six prop firms, priced end to end on the thing that
matters -- probability of a FIRST PAYOUT inside 90 days.

**What every previous milestone priced, and what this one prices
instead.** P350, P400, P401 and P700 all priced the *challenge*: the
probability of clearing a profit target before a drawdown limit. That is
not what the question asks. Between passing an evaluation and receiving
money there is a second gate that no milestone here has ever modelled,
and it differs by an order of magnitude between firms:

* FTMO   - no profit threshold, but no Reward claim before the 14th day
           after the first trade.
* Topstep- 5 winning days of $150+ net, and a payout cap.
* Apex   - 5 qualifying days each above a minimum daily profit, AND the
           balance must exceed a Safety Net of drawdown + $100, which on
           a 50K account is +$2,100 before a single dollar is payable.
* MFFU   - $2,100 of realised profit as a buffer, then every 24 hours.
* FN     - a $250 minimum on the smaller accounts.

**A firm with an easy evaluation and a hard payout gate is slower to
first money than a firm with the reverse**, and ranking on pass
probability alone gets that exactly backwards. So this script carries the
gate as a first-class parameter and ranks on what comes out the other
end.

**The geometry differs more than the edge ever could.** FTMO's drawdown
is STATIC; all five futures firms TRAIL. P400 measured that trailing
roughly halves a pass probability - but P401 then found Topstep's trail
LOCKS at the starting balance, and the same is true at FundedNext and
(within $100) at MyFundedFutures and Tradeify. A locked trail and an
unlocked one are different instruments, and Apex runs the unlocked,
intraday variety. That difference is measured here rather than argued.

**Evidence grades are per firm and they are not flattering.** Two firms
serve documentation a machine can read end to end; two serve it only
through search snippets because direct retrieval returns HTTP 403; one
has a profit target that could not be located at all. Every rule below
carries where it came from, and a firm whose numbers are partial is
reported as partial rather than quietly ranked as though it were not.

**Dependency note.** `aurum_core.capital`, a leaf package. No network at
run time: every figure was retrieved once, on 2026-09-24, and is frozen
in this file with its source.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Literal, NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p800"

PATHS = 20000
REWARD = Decimal(2)
SEED = 20260924

# 90 calendar days from 2026-09-24 is 2026-12-23, which holds about 64
# trading days (90 x 5/7). Every firm gets the same budget.
TRADING_DAYS_IN_WINDOW = 64

Grade = Literal["PRIMARY_FULL", "PRIMARY_PARTIAL", "SNIPPET_ONLY", "UNVERIFIED"]


class PayoutGate(NamedTuple):
    """What stands between a funded account and the first money out.

    **This is the part the repository has never modelled.** It is not a
    detail: on a 50K account an Apex Safety Net of drawdown + $100 means
    +4.2% of the account must be earned before any payout at all, which
    is 70% of the evaluation target all over again.
    """

    min_trading_days: int
    """Trading days that must elapse or qualify before a claim."""

    profit_threshold_pct: Decimal
    """Profit, as a fraction of the account, required before any payout."""

    split: Decimal
    description: str
    grade: Grade


class Firm(NamedTuple):
    name: str
    product: str
    account_size: Decimal
    fee: Decimal
    fee_kind: Literal["ONE_TIME", "MONTHLY", "UNKNOWN"]
    fee_refunded: bool
    phases: tuple[AccountRules, ...]
    funded: AccountRules
    gate: PayoutGate
    instrument_class: str
    overnight_allowed: bool
    grade: Grade
    sources: tuple[str, ...]
    unmodelled: tuple[str, ...]


def _rules(
    name: str,
    *,
    size: str,
    target_pct: str,
    drawdown_pct: str,
    daily_pct: str | None,
    trailing: bool,
    eod: bool = False,
    locks: bool = False,
    min_days: int,
    split: str,
    consistency: str | None = None,
) -> AccountRules:
    return AccountRules(
        name=name,
        account_size=Decimal(size),
        fee=Decimal(0),
        profit_target_pct=Decimal(target_pct),
        max_drawdown_pct=Decimal(drawdown_pct),
        daily_drawdown_pct=Decimal(daily_pct) if daily_pct else None,
        trailing_drawdown=trailing,
        trailing_end_of_day=eod,
        trailing_locks_at_start=locks,
        consistency_cap=Decimal(consistency) if consistency else None,
        min_trading_days=min_days,
        max_days=None,
        profit_split=Decimal(split),
        evidence="VENDOR_PUBLISHED",
    )


def ftmo() -> Firm:
    """FTMO 100K 2-Step. The only STATIC drawdown in the field, and the
    only two-phase product. Verified in P401 from ftmo.com."""
    phase1 = _rules(
        "FTMO 100K Challenge",
        size="100000",
        target_pct="0.10",
        drawdown_pct="0.10",
        daily_pct="0.05",
        trailing=False,
        min_days=4,
        split="0.80",
    )
    phase2 = replace(
        phase1, name="FTMO 100K Verification", profit_target_pct=Decimal("0.05")
    )
    return Firm(
        name="FTMO",
        product="100K 2-Step",
        account_size=Decimal(100000),
        fee=Decimal(540),
        fee_kind="ONE_TIME",
        fee_refunded=True,
        phases=(phase1, phase2),
        funded=replace(phase1, name="FTMO 100K Account"),
        gate=PayoutGate(
            min_trading_days=10,
            profit_threshold_pct=Decimal("0.01"),
            split=Decimal("0.80"),
            description=(
                "no profit threshold published; a Reward claim cannot be "
                "made before the 14th calendar day after the first trade, "
                "which is 10 trading days. The 1% here is a STATED FLOOR "
                "of mine, not a rule: withdrawing a trivial sum is "
                "permitted and would not be worth the attempt"
            ),
            grade="PRIMARY_FULL",
        ),
        instrument_class="FOREX_CFD",
        overnight_allowed=True,
        grade="PRIMARY_FULL",
        sources=(
            "https://ftmo.com/en/trading-objectives/",
            "https://ftmo.com/en/faq/how-do-i-withdraw-my-profits/",
            "https://ftmo.com/en/faq/is-the-entry-fee-refunded/",
        ),
        unmodelled=(
            "fee AMOUNT is UNVERIFIED (price page 404s); 540 is P401's "
            "aggregator figure and P700 priced against the breakeven fee",
            "whether the 2-Step funded account carries a best-day rule",
            "CFD spreads and swaps",
        ),
    )


def topstep() -> Firm:
    """Topstep 100K Combine. Verified in P401 from help.topstep.com,
    including the two rules P400 modelled wrongly: the trail follows the
    END-OF-DAY balance and it LOCKS at the starting balance."""
    combine = _rules(
        "Topstep 100K Combine",
        size="100000",
        target_pct="0.06",
        drawdown_pct="0.03",
        daily_pct=None,
        trailing=True,
        eod=True,
        locks=True,
        min_days=2,
        split="0.90",
        consistency="0.55",
    )
    return Firm(
        name="Topstep",
        product="100K Combine",
        account_size=Decimal(100000),
        fee=Decimal(99),
        fee_kind="MONTHLY",
        fee_refunded=False,
        phases=(combine,),
        funded=replace(
            combine,
            name="Topstep 100K XFA",
            consistency_cap=Decimal("0.40"),
            min_trading_days=5,
        ),
        gate=PayoutGate(
            min_trading_days=5,
            profit_threshold_pct=Decimal("0.0075"),
            split=Decimal("0.90"),
            description=(
                "5 winning days of $150+ net P&L, non-consecutive. The "
                "0.75% threshold is 5 x $150 on a 100K account -- the "
                "arithmetic minimum those five days imply, not a "
                "published profit requirement"
            ),
            grade="PRIMARY_FULL",
        ),
        instrument_class="CME_FUTURES",
        overnight_allowed=False,
        grade="PRIMARY_FULL",
        sources=(
            "https://help.topstep.com/en/articles/8284204-what-is-the-maximum-loss-limit",
            "https://help.topstep.com/en/articles/8284233-topstep-payout-policy",
            "https://help.topstep.com/en/articles/8284208-consistency-at-topstep",
        ),
        unmodelled=(
            "monthly fee and activation fee are UNVERIFIED (aggregator)",
            "all positions flat by 3:10pm CT -- no overnight family fits",
            "scaling plan constrains contracts as the balance grows",
        ),
    )


def apex() -> Firm:
    """Apex 50K Intraday. The ONE unlocked, INTRADAY trail in the field,
    and the only 100% profit split.

    P401 recorded every Apex retrieval as HTTP 403 and graded the firm
    NONE. That is still true of direct retrieval; the figures below came
    through search snippets of apextraderfunding.com's own help centre on
    2026-09-24, which is one grade better than P401 had and still two
    grades below FTMO.
    """
    evaluation = _rules(
        "Apex 50K Evaluation",
        size="50000",
        target_pct="0.06",
        drawdown_pct="0.04",
        daily_pct=None,
        trailing=True,
        eod=False,
        locks=False,
        min_days=0,
        split="1.00",
    )
    return Firm(
        name="Apex",
        product="50K Intraday",
        account_size=Decimal(50000),
        fee=Decimal(85),
        fee_kind="MONTHLY",
        fee_refunded=False,
        phases=(evaluation,),
        funded=replace(evaluation, name="Apex 50K PA", min_trading_days=5),
        gate=PayoutGate(
            min_trading_days=5,
            profit_threshold_pct=Decimal("0.042"),
            split=Decimal("1.00"),
            description=(
                "Safety Net = drawdown + $100 = $2,100 on a 50K account, "
                "and only profit ABOVE it is payable; plus 5 qualifying "
                "days each above a minimum daily profit. This is 70% of "
                "the evaluation target again, after the evaluation"
            ),
            grade="SNIPPET_ONLY",
        ),
        instrument_class="CME_FUTURES",
        overnight_allowed=False,
        grade="SNIPPET_ONLY",
        sources=(
            "apextraderfunding.com/help-center/intraday-trailing-drawdown-accounts/"
            " (via search snippet; direct retrieval 403)",
        ),
        unmodelled=(
            "every direct retrieval returns HTTP 403, in P401 and again here",
            "the monthly price is heavily discounted in practice",
            "payout caps on the first payouts",
        ),
    )


def myfundedfutures() -> Firm:
    """MyFundedFutures Rapid 50K. One phase, two minimum days, no daily
    loss limit, and payouts every 24 hours once a buffer is built."""
    evaluation = _rules(
        "MFFU Rapid 50K Evaluation",
        size="50000",
        target_pct="0.06",
        drawdown_pct="0.04",
        daily_pct=None,
        trailing=True,
        eod=True,
        locks=True,
        min_days=2,
        split="0.90",
        consistency="0.50",
    )
    return Firm(
        name="MyFundedFutures",
        product="Rapid 50K",
        account_size=Decimal(50000),
        fee=Decimal(63),
        fee_kind="ONE_TIME",
        fee_refunded=False,
        phases=(evaluation,),
        funded=replace(
            evaluation,
            name="MFFU Rapid 50K Sim Funded",
            consistency_cap=None,
            trailing_end_of_day=False,
            min_trading_days=0,
        ),
        gate=PayoutGate(
            min_trading_days=1,
            profit_threshold_pct=Decimal("0.042"),
            split=Decimal("0.90"),
            description=(
                "$2,100 of realised profit must be built as a buffer; "
                "after that a payout may be requested every 24 hours, "
                "minimum $500"
            ),
            grade="PRIMARY_FULL",
        ),
        instrument_class="CME_FUTURES",
        overnight_allowed=False,
        grade="PRIMARY_FULL",
        sources=(
            "https://help.myfundedfutures.com/en/articles/"
            "13134709-rapid-plan-50k-a-comprehensive-look",
            "https://help.myfundedfutures.com/en/articles/8348565-max-eod-trailing",
        ),
        unmodelled=(
            "the price is 'as low as $63 depending on current promotions'; "
            "no 50K list price was quoted, so 63 is the FLOOR of a range",
            "the funded stage switches from EOD to INTRADAY trailing, "
            "which is modelled, but the $100 lock offset is not",
        ),
    )


def fundednext_rapid() -> Firm:
    """FundedNext Futures Rapid Pro 50K. The best barrier ratio located
    in the field: a 6% target against a 4% limit that locks at start."""
    evaluation = _rules(
        "FundedNext Rapid Pro 50K",
        size="50000",
        target_pct="0.06",
        drawdown_pct="0.04",
        daily_pct=None,
        trailing=True,
        eod=True,
        locks=True,
        min_days=1,
        split="0.90",
    )
    return Firm(
        name="FundedNext",
        product="Rapid Pro 50K",
        account_size=Decimal(50000),
        fee=Decimal("79.99"),
        fee_kind="ONE_TIME",
        fee_refunded=False,
        phases=(evaluation,),
        funded=replace(evaluation, name="FundedNext Rapid Pro 50K Funded"),
        gate=PayoutGate(
            min_trading_days=1,
            profit_threshold_pct=Decimal("0.005"),
            split=Decimal("0.90"),
            description=(
                "first withdrawal requires at least $250 on a 50K "
                "account, which is 0.5% -- by far the lowest payout "
                "threshold located anywhere in this field"
            ),
            grade="PRIMARY_FULL",
        ),
        instrument_class="CME_FUTURES",
        overnight_allowed=False,
        grade="PRIMARY_FULL",
        sources=("https://fundednext.com/general-rules/futures/trading-objectives",),
        unmodelled=(
            "minimum trading days were not located; 1 is assumed",
            "a consistency rule applies on Rapid Pro FUNDED accounts; "
            "its percentage was not located",
        ),
    )


def fundednext_flex() -> Firm:
    """FundedNext Futures Flex 50K. A lower target AND a tighter limit
    than Rapid Pro, which is a worse ratio, not a better deal."""
    evaluation = _rules(
        "FundedNext Flex 50K",
        size="50000",
        target_pct="0.05",
        drawdown_pct="0.03",
        daily_pct=None,
        trailing=True,
        eod=True,
        locks=True,
        min_days=1,
        split="0.90",
        consistency="0.40",
    )
    return Firm(
        name="FundedNext",
        product="Flex 50K",
        account_size=Decimal(50000),
        fee=Decimal("79.99"),
        fee_kind="ONE_TIME",
        fee_refunded=False,
        phases=(evaluation,),
        funded=replace(
            evaluation, name="FundedNext Flex 50K Funded", consistency_cap=None
        ),
        gate=PayoutGate(
            min_trading_days=1,
            profit_threshold_pct=Decimal("0.005"),
            split=Decimal("0.90"),
            description="first withdrawal at least $250 on a 50K account",
            grade="PRIMARY_FULL",
        ),
        instrument_class="CME_FUTURES",
        overnight_allowed=False,
        grade="PRIMARY_FULL",
        sources=("https://fundednext.com/general-rules/futures/trading-objectives",),
        unmodelled=("minimum trading days were not located; 1 is assumed",),
    )


def tradeify() -> Firm:
    """Tradeify Growth 50K. The one firm whose PROFIT TARGET could not be
    located from any source, primary or otherwise.

    The drawdown, the daily limit and the lock behaviour are quoted from
    help.tradeify.co through search snippets; direct retrieval returns
    HTTP 403. The 6% target below is an ASSUMPTION carried from the field
    convention, and every Tradeify figure downstream of it inherits that
    grade.
    """
    evaluation = _rules(
        "Tradeify Growth 50K",
        size="50000",
        target_pct="0.06",
        drawdown_pct="0.04",
        daily_pct=None,
        trailing=True,
        eod=True,
        locks=True,
        min_days=1,
        split="0.90",
    )
    return Firm(
        name="Tradeify",
        product="Growth 50K",
        account_size=Decimal(50000),
        fee=Decimal(80),
        fee_kind="UNKNOWN",
        fee_refunded=False,
        phases=(evaluation,),
        funded=replace(
            evaluation,
            name="Tradeify Growth 50K Funded",
            consistency_cap=Decimal("0.35"),
        ),
        gate=PayoutGate(
            min_trading_days=1,
            profit_threshold_pct=Decimal("0.042"),
            split=Decimal("0.90"),
            description=(
                "the drawdown locks once profit exceeds the drawdown by "
                "$100, or immediately on a payout request; the threshold "
                "here mirrors that $2,100 and is INFERRED, not published"
            ),
            grade="UNVERIFIED",
        ),
        instrument_class="CME_FUTURES",
        overnight_allowed=False,
        grade="UNVERIFIED",
        sources=(
            "help.tradeify.co/en/articles/10495897-rules-trailing-max-drawdowns "
            "and /10495915-growth-evaluation-accounts (via search snippet; "
            "direct retrieval 403)",
        ),
        unmodelled=(
            "THE PROFIT TARGET WAS NOT LOCATED. 6% is an assumption from "
            "the field convention and every figure below inherits it",
            "the daily loss limit is a SOFT breach -- it stops trading for "
            "the day without failing the account, which `simulate_challenge` "
            "cannot express, so it is modelled as absent",
            "the evaluation price was not retrieved",
        ),
    )


ALL_FIRMS = (
    ftmo,
    topstep,
    apex,
    myfundedfutures,
    fundednext_rapid,
    fundednext_flex,
    tradeify,
)

RISK_GRID = ("0.0025", "0.005", "0.0075", "0.01", "0.015")
TRADES_PER_DAY = 3


def profile(risk: str, edge_r: str = "0.00") -> TradeProfile:
    return TradeProfile(
        win_rate=(Decimal(1) + Decimal(edge_r)) / (Decimal(1) + REWARD),
        reward_risk=REWARD,
        risk_pct=Decimal(risk),
        trades_per_day=TRADES_PER_DAY,
    )


class FirmResult(NamedTuple):
    firm: str
    product: str
    grade: Grade
    barrier_ratio: float
    """`drawdown / (target + drawdown)` on the first phase. What a
    zero-edge trader would get against a STATIC limit of that size, and
    the reference every simulated figure is read against."""

    phases: int
    drawdown_style: str
    best_risk: str
    p_evaluation: float
    p_payout: float
    """P(first payout inside the window), the number the brief asks for."""

    median_days_total: int | None
    payout_value: float
    gate: str
    expired_share: float
    attempt_cost: float
    fees_expected: float
    """Expected total fee outlay: every attempt up to and including the
    one that pays out, with a refund credited where the firm gives one."""

    ev: float
    mean_days_per_attempt: float
    """Trading days one attempt occupies, pass or fail. What decides how
    many attempts the 90-day window holds, and it is the statistic the
    winners' median never shows."""

    attempts_that_fit: int
    p_payout_all_attempts: float


# A payout of $225 and a payout of $2,100 are both "a payout", and
# ranking firms on the probability of reaching their own minimum rewards
# whoever set the lowest one. Every firm is therefore ALSO priced at a
# common target, so the comparison is of geometry rather than of where
# each firm drew its threshold.
COMMON_PAYOUT_USD = Decimal(1000)


def normalised_threshold(firm: Firm, payout_usd: Decimal) -> Decimal:
    """The profit fraction needed to put `payout_usd` in the trader's hand.

    Never below the firm's own gate: at Apex the Safety Net binds long
    before a $1,000 payout does, and pretending otherwise would price a
    payout the firm would refuse.
    """
    needed = payout_usd / (firm.gate.split * firm.account_size)
    return max(needed, firm.gate.profit_threshold_pct)


# Trading days in a billing month, for the firms that charge one.
TRADING_DAYS_PER_MONTH = 21


def cost_of_attempt(firm: Firm, mean_days: float) -> float:
    """What one attempt costs, before any refund.

    A one-time evaluation is charged once. A subscription is charged on
    the CALENDAR, whole months at a time, so a firm whose evaluations run
    long costs more per attempt even at the same headline price -- and a
    model that charges a monthly firm one flat fee per attempt flatters
    it. Months are not prorated when a drawdown ends an attempt on day 32.
    """
    if firm.fee_kind == "MONTHLY":
        months = max(1, math.ceil(max(mean_days, 1.0) / TRADING_DAYS_PER_MONTH))
        return float(firm.fee) * months
    return float(firm.fee)


def assess(
    firm: Firm,
    window: int = TRADING_DAYS_IN_WINDOW,
    payout_usd: Decimal | None = None,
    budget: float = 500.0,
) -> FirmResult:
    """Simulate evaluation -> funded -> first payout, under one budget.

    Each stage inherits what the previous stage's median WINNER left of
    the window, because a path that fails consumes no further budget.
    """
    best: FirmResult | None = None
    for risk in RISK_GRID:
        prof = profile(risk)
        remaining = window
        p_chain = 1.0
        used_total = 0
        p_eval = 0.0
        worst_expired = 0.0
        mean_first = 0.0
        ok = True

        for phase in firm.phases:
            outcome = simulate_challenge(
                replace(phase, max_days=remaining), prof, paths=PATHS, seed=SEED
            )
            p_phase = outcome.passed / PATHS
            p_chain *= p_phase
            if firm.phases.index(phase) == 0:
                p_eval = p_phase
                mean_first = float(outcome.mean_days_to_resolve)
            worst_expired = max(worst_expired, outcome.expired / PATHS)
            used = outcome.median_days_to_pass
            if used is None or used >= remaining:
                ok = False
                break
            remaining -= used
            used_total += used

        if not ok:
            continue

        # The payout gate: a profit threshold AND a minimum number of
        # trading days, both of which must fit in what is left.
        threshold = (
            firm.gate.profit_threshold_pct
            if payout_usd is None
            else normalised_threshold(firm, payout_usd)
        )
        gate_rules = replace(
            firm.funded,
            profit_target_pct=threshold,
            min_trading_days=firm.gate.min_trading_days,
            max_days=remaining,
        )
        gate_outcome = simulate_challenge(gate_rules, prof, paths=PATHS, seed=SEED + 1)
        p_chain *= gate_outcome.passed / PATHS
        gate_days = gate_outcome.median_days_to_pass
        total = used_total + gate_days if gate_days is not None else None
        worst_expired = max(worst_expired, gate_outcome.expired / PATHS)

        value = float(firm.account_size * threshold * firm.gate.split)
        # How many attempts are actually affordable. TWO budgets bind, not
        # one: the calendar and the wallet.
        #
        # **The first version of this ranked on the calendar alone, and it
        # was wrong in a way worth recording.** With no fee charged, the
        # sweep chose the LARGEST risk in the grid, because dying in four
        # days lets you start again twenty-four times, and twenty-four
        # near-coin-flips reach 0.95. Charging the fee kills that: at 80
        # a go, those twenty-four attempts cost 1,920 to win 1,000.
        # Probability bought with someone else's money is not a strategy;
        # it is an unpriced call on the fee.
        attempt_cost = cost_of_attempt(firm, mean_first)
        by_calendar = int(window // max(mean_first, 1.0)) if total is not None else 0
        by_wallet = int(budget / attempt_cost) if attempt_cost > 0 else by_calendar
        fits = max(0, min(by_calendar, by_wallet))
        p_none = (1.0 - p_chain) ** fits

        # Expected fees: attempt k is paid only if attempts 1..k-1 all
        # failed, so the series is geometric and truncated at `fits`.
        fees = sum(attempt_cost * (1.0 - p_chain) ** k for k in range(fits))
        refund = attempt_cost * (1.0 - p_none) if firm.fee_refunded else 0.0
        expected_value = (1.0 - p_none) * value - fees + refund

        candidate = FirmResult(
            firm=firm.name,
            product=firm.product,
            grade=firm.grade,
            barrier_ratio=float(firm.phases[0].barrier_ratio),
            phases=len(firm.phases),
            drawdown_style=(
                "static"
                if not firm.phases[0].trailing_drawdown
                else (
                    ("EOD" if firm.phases[0].trailing_end_of_day else "intraday")
                    + (
                        " trail, locks"
                        if firm.phases[0].trailing_locks_at_start
                        else " trail, UNLOCKED"
                    )
                )
            ),
            best_risk=risk,
            p_evaluation=p_eval,
            p_payout=p_chain,
            median_days_total=total,
            payout_value=value,
            gate=firm.gate.description,
            expired_share=worst_expired,
            attempt_cost=round(attempt_cost, 2),
            fees_expected=round(fees, 2),
            ev=round(expected_value, 2),
            mean_days_per_attempt=round(mean_first, 2),
            attempts_that_fit=fits,
            p_payout_all_attempts=1.0 - p_none,
        )
        if best is None or candidate.p_payout_all_attempts > best.p_payout_all_attempts:
            best = candidate

    if best is None:
        record = firm.phases[0]
        return FirmResult(
            firm.name,
            firm.product,
            firm.grade,
            float(record.barrier_ratio),
            len(firm.phases),
            "n/a",
            "",
            0.0,
            0.0,
            None,
            0.0,
            firm.gate.description,
            1.0,
        )
    return best


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    firms = [fn() for fn in ALL_FIRMS]

    print("=" * 92)
    print("P800 PHASE 3 - SIX FIRMS, PRICED TO FIRST PAYOUT")
    print("=" * 92)
    print("  Every figure retrieved 2026-09-24 and frozen in the script.")
    print("  Evidence grade is per firm and is NOT a ranking input - it is")
    print("  what stops a well-documented firm being beaten by a firm whose")
    print("  numbers nobody could check.")
    print()
    print(
        f"{'firm':<17}{'product':<16}{'grade':<17}{'target':>8}{'drawdown':>10}"
        f"{'ratio':>8}{'style':>24}"
    )
    print("-" * 92)
    for firm in firms:
        first = firm.phases[0]
        style = (
            "static"
            if not first.trailing_drawdown
            else ("EOD" if first.trailing_end_of_day else "intraday")
            + (" trail, locks" if first.trailing_locks_at_start else " trail, UNLOCKED")
        )
        print(
            f"{firm.name:<17}{firm.product:<16}{firm.grade:<17}"
            f"{float(first.profit_target_pct):>8.1%}"
            f"{float(first.max_drawdown_pct):>10.1%}"
            f"{float(first.barrier_ratio):>8.3f}{style:>24}"
        )

    print()
    print("=" * 92)
    print("THE GATE NOBODY HAS MODELLED")
    print("=" * 92)
    for firm in firms:
        print(
            f"  {firm.name} {firm.product}: "
            f"{float(firm.gate.profit_threshold_pct):.2%} profit and "
            f"{firm.gate.min_trading_days} trading days [{firm.gate.grade}]"
        )
        print(f"      {firm.gate.description}")

    print()
    print("=" * 92)
    print("SIMULATED, ZERO EDGE, BEST SIZING IN THE GRID, 64 TRADING DAYS")
    print("=" * 92)
    print(
        f"{'firm / product':<32}{'risk':>8}{'P(eval)':>9}{'P(PAYOUT)':>11}"
        f"{'days':>7}{'payout':>10}{'expired':>9}{'grade':<17}"
    )
    print("-" * 92)
    results = [assess(f) for f in firms]
    for row in sorted(results, key=lambda r: -r.p_payout):
        label = f"{row.firm} {row.product}"
        print(
            f"{label[:31]:<32}{row.best_risk:>8}{row.p_evaluation:>9.4f}"
            f"{row.p_payout:>11.4f}{row.median_days_total!s:>7}"
            f"{row.payout_value:>10,.0f}{row.expired_share:>9.3f}  {row.grade:<15}"
        )

    print()
    print("=" * 92)
    print(
        f"THE SAME FIRMS, A COMMON ${COMMON_PAYOUT_USD:,.0f} PAYOUT, A REAL FEE BUDGET"
    )
    print("=" * 92)
    print("  Above, each firm was priced at ITS OWN minimum threshold, which")
    print("  rewards whoever set the lowest one: a FundedNext first payout is")
    print("  $225 and an Apex one is $2,100. Here every firm is asked for the")
    print("  SAME money in hand, never below its own gate.")
    print()
    print("  AND EVERY ATTEMPT IS CHARGED. An earlier version of this table")
    print("  counted only the calendar, and it chose the largest bet in the")
    print("  grid at every firm -- because dying in four days lets you start")
    print("  again two dozen times, and two dozen near-coin-flips reach 0.95.")
    print("  Those attempts cost more than the payout they chase. Below, the")
    print("  sweep may spend a fixed budget and no more.")
    print()
    budgets = (250.0, 500.0, 1000.0, 2000.0)
    frontier: list[dict[str, object]] = []
    for budget in budgets:
        print(f"  --- fee budget ${budget:,.0f} " + "-" * 62)
        print(
            f"{'firm / product':<30}{'risk':>7}{'cost':>8}{'att':>5}"
            f"{'P(one)':>8}{'P(any)':>8}{'fees':>8}{'EV':>8}{'grade':<16}"
        )
        rows = [assess(f, payout_usd=COMMON_PAYOUT_USD, budget=budget) for f in firms]
        for row in sorted(rows, key=lambda r: -r.p_payout_all_attempts):
            label = f"{row.firm} {row.product}"
            print(
                f"{label[:29]:<30}{row.best_risk:>7}{row.attempt_cost:>8,.0f}"
                f"{row.attempts_that_fit:>5}{row.p_payout:>8.4f}"
                f"{row.p_payout_all_attempts:>8.4f}{row.fees_expected:>8,.0f}"
                f"{row.ev:>8,.0f}  {row.grade:<14}"
            )
            frontier.append({"budget": budget, **row._asdict()})
        print()

    common = [assess(f, payout_usd=COMMON_PAYOUT_USD, budget=500.0) for f in firms]
    best = max(common, key=lambda r: r.p_payout_all_attempts)
    verified = [r for r in common if r.grade == "PRIMARY_FULL"]
    best_verified = max(verified, key=lambda r: r.p_payout_all_attempts)
    best_ev = max(common, key=lambda r: r.ev)
    ftmo_row = next(r for r in common if r.firm == "FTMO")
    print("=" * 92)
    print("RANKING AT A $500 FEE BUDGET AND A $1,000 PAYOUT")
    print("=" * 92)
    print(
        f"  Highest P(payout):        {best.firm} {best.product} "
        f"at {best.p_payout_all_attempts:.4f} over {best.attempts_that_fit} "
        f"attempts, EV {best.ev:+,.0f}"
    )
    print(
        f"  Highest FULLY VERIFIED:   {best_verified.firm} "
        f"{best_verified.product} at {best_verified.p_payout_all_attempts:.4f}"
    )
    print(
        f"  Highest EV:               {best_ev.firm} {best_ev.product} "
        f"at {best_ev.ev:+,.0f}, P(payout) {best_ev.p_payout_all_attempts:.4f}"
    )
    print(
        f"  FTMO, which P700 chose:   {ftmo_row.p_payout_all_attempts:.4f} "
        f"over {ftmo_row.attempts_that_fit} attempts, EV {ftmo_row.ev:+,.0f}"
    )
    print(
        f"  Best verified minus FTMO: "
        f"{best_verified.p_payout_all_attempts - ftmo_row.p_payout_all_attempts:+.4f}"
    )
    print()
    print("  WHAT DRIVES THE GAP, AND IT IS NOT THE EVALUATION'S DIFFICULTY.")
    print("  A futures evaluation is ONE phase at about a seventh of FTMO's")
    print("  price, and it resolves in days rather than weeks. Both budgets")
    print("  therefore hold several attempts instead of one or two, and")
    print("  probability compounds across attempts while a better single-shot")
    print("  pass probability does not.")
    print()
    print("  READ THE EV COLUMN BEFORE ACTING ON THE P COLUMN. They do not")
    print("  rank the same way, and which one to follow is a question about")
    print("  what the money is for, not a question this simulation answers.")

    payload = {
        "retrieved": "2026-09-24",
        "window_trading_days": TRADING_DAYS_IN_WINDOW,
        "paths": PATHS,
        "seed": SEED,
        "risk_grid": list(RISK_GRID),
        "trades_per_day": TRADES_PER_DAY,
        "firms": [
            {
                "name": f.name,
                "product": f.product,
                "grade": f.grade,
                "account_size": float(f.account_size),
                "phases": len(f.phases),
                "target_pct": float(f.phases[0].profit_target_pct),
                "drawdown_pct": float(f.phases[0].max_drawdown_pct),
                "barrier_ratio": float(f.phases[0].barrier_ratio),
                "trailing": f.phases[0].trailing_drawdown,
                "trailing_end_of_day": f.phases[0].trailing_end_of_day,
                "trailing_locks_at_start": f.phases[0].trailing_locks_at_start,
                "daily_drawdown_pct": (
                    float(f.phases[0].daily_drawdown_pct)
                    if f.phases[0].daily_drawdown_pct
                    else None
                ),
                "min_trading_days": f.phases[0].min_trading_days,
                "consistency_cap": (
                    float(f.phases[0].consistency_cap)
                    if f.phases[0].consistency_cap
                    else None
                ),
                "fee": float(f.fee),
                "fee_kind": f.fee_kind,
                "fee_refunded": f.fee_refunded,
                "instrument_class": f.instrument_class,
                "overnight_allowed": f.overnight_allowed,
                "gate": {
                    "min_trading_days": f.gate.min_trading_days,
                    "profit_threshold_pct": float(f.gate.profit_threshold_pct),
                    "split": float(f.gate.split),
                    "description": f.gate.description,
                    "grade": f.gate.grade,
                },
                "sources": list(f.sources),
                "unmodelled": list(f.unmodelled),
            }
            for f in firms
        ],
        "results_own_threshold": [r._asdict() for r in results],
        "common_payout_usd": float(COMMON_PAYOUT_USD),
        "results_common_payout_500_budget": [r._asdict() for r in common],
        "budget_frontier": frontier,
        "best_ev": best_ev._asdict(),
        "best_overall": best._asdict(),
        "best_fully_verified": best_verified._asdict(),
        "ftmo_reference": ftmo_row._asdict(),
    }
    path = OUT / "firms.json"
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
