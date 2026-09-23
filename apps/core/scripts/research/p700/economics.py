"""P700 phase 0: what does a funded-account payout actually cost, and how
probable is one inside 90 days?

**This milestone opens by correcting an error in P600, which is mine.**
P600 reported: "The FTMO 100K challenge fee, as verified in P401, is $0."
It read `ftmo_verified().phases[0].fee`, which is `Decimal(0)` because
P401 deliberately carries the fee in a separate `FeeSchedule` so that a
two-phase programme cannot be charged twice. The same P401 record states
the fee plainly:

    fees=FeeSchedule(kind="ONE_TIME", amount=Decimal(540),
                     refunded_on_pass=True)
    unmodelled=("fee is UNVERIFIED (price page not retrieved)", ...)

and P401's claim registry grades it `source=None`, note "price page not
retrieved; aggregator figure". So the fee is neither $0 nor verified. It
is an aggregator figure of about 540 units, **refunded with the first
Reward withdrawal**, and that refund condition IS verified: P401 quotes
`ftmo.com/en/faq/is-the-entry-fee-refunded/` directly, and the FAQ page
re-read on 2026-09-23 still distinguishes the 2-Step, where the fee comes
back with the first reward, from the 1-Step, where it does not.

**So this script never uses a point fee.** The amount could not be
retrieved from a primary page here either (both the pricelist and the fee
pages returned 404 through this environment, and the 2-Step page renders
its prices client-side). Instead it computes the **breakeven fee** - the
price at which the programme's expected value crosses zero - and reports
where the plausible range sits relative to it. A conclusion that holds
across the whole range does not need the number.

**The refund changes the arithmetic, not just the sign.** A refunded fee
is a deposit returned on a condition, so the expected fee outlay is

    attempts x fee  -  P(first reward is reached and honoured) x fee

and the second term is small precisely when the first is large: the same
low pass probability that forces many attempts also withholds the refund.
The refund is worth least exactly when it is needed most.

**The free parameter nobody has swept.** Passing is a barrier problem, and
the funded stage's barrier is not a firm rule - FTMO sets no profit target
on a funded account, only a 14-day wait before the first Reward claim. The
trader chooses how much to make before withdrawing. That choice moves
P(payout) more than any edge in this repository, and it is the one lever
P700's question - fastest payout - actually has. It is swept here.

**Dependency note.** `aurum_core.capital` and `aurum_core.geometry`, both
leaf packages, plus P401's registry. No network, no data files.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "apps" / "core" / "scripts" / "research"))

from p401.reality import ftmo_verified  # noqa: E402

from aurum_core.capital import (  # noqa: E402
    AccountRules,
    TradeProfile,
    compute_elce,
    simulate_challenge,
)

OUT = ROOT / "docs" / "evidence" / "p700"
PATHS = 20000
REWARD = Decimal(2)

# 90 calendar days is the question's window, not a rule: P401 verified that
# FTMO's challenge carries no time limit. Trading days are what the
# simulation steps in, and a 90-day calendar window holds about 64 of them
# (90 x 5/7). P600 read the window as 90 SIMULATION days, which is 126
# calendar days; both readings are carried so the two milestones can be
# compared without either being silently restated.
CALENDAR_WINDOW = 90
TRADING_DAYS_IN_WINDOW = 64
P600_WINDOW = 90

# "You can request a Reward claim on the 14th or any following day after
# the first placed trade" - P401, quoted from ftmo.com. 14 calendar days is
# 10 trading days, and no profit however large shortens it.
REWARD_WAIT_TRADING_DAYS = 10

# P401 grades both as ASSUMED, not measured. They are carried, and the
# result is also reported without them so their weight is visible.
FIRM_SURVIVAL_ANNUAL = Decimal("0.94")
PAYOUT_DENIAL_RATE = Decimal("0.10")

PROFIT_SPLIT = Decimal("0.80")
ACCOUNT_SIZE = Decimal(100000)

# The aggregator figure P401 recorded, and the range a fee could plausibly
# occupy. Used ONLY to locate the breakeven, never as an input.
AGGREGATOR_FEE = Decimal(540)
FEE_RANGE = (Decimal(155), Decimal(345), Decimal(540), Decimal(1080))


def profile(net_edge_r: str, risk: str = "0.005", tpd: int = 3) -> TradeProfile:
    """The same mapping P400, P401, P500 and P600 used, so every figure in
    this milestone is comparable with theirs without conversion."""
    return TradeProfile(
        win_rate=(Decimal(1) + Decimal(net_edge_r)) / (Decimal(1) + REWARD),
        reward_risk=REWARD,
        risk_pct=Decimal(risk),
        trades_per_day=tpd,
    )


class Chain(NamedTuple):
    """One full challenge -> verification -> first-reward path."""

    edge_r: str
    window_trading_days: int
    payout_target_pct: str
    p_phase1: float
    p_phase2: float
    p_funded_target: float
    days_phase1: int | None
    days_phase2: int | None
    days_funded: int | None
    days_total: int | None
    reward_reachable: bool
    """Whether the 14-day Reward wait fits inside what the window leaves."""

    mean_days_to_resolve_phase1: float
    """Mean trading days a phase-one attempt occupies, PASS OR FAIL.

    **The statistic that decides whether a second attempt fits.** The
    median-days-to-pass is the winners' clock; a programme that expects to
    fail and retry runs on this one, which includes the failures."""

    p_payout_gross: float
    """P(reach a first reward) before counterparty haircuts."""

    p_payout_net: float
    """After the ASSUMED firm-survival and denial haircuts."""

    payout_value: float
    expired_share: float


class Cell(NamedTuple):
    """One swept cell. A NamedTuple rather than a dict because reading a
    number back out of `dict[str, object]` needs a cast that hides exactly
    the kind of unit error this milestone exists to catch."""

    payout_target_pct: str
    risk_pct: str
    trades_per_day: int
    p_payout_net: float
    payout_value: float
    expired_share: float
    breakeven_fee: float
    ev_at_aggregator_fee: float
    days: int | None
    mean_days_to_resolve_phase1: float
    p_phase1: float
    median_days_phase1: int | None
    median_days_phase2: int | None
    median_days_funded: int | None


def run_chain(edge_r: str, payout_target: str, window: int) -> Chain:
    """`run_chain_profile` at the milestone's standard 0.5% x 3/day."""
    return run_chain_profile(profile(edge_r), payout_target, window, edge_r)


def run_chain_profile(
    prof: TradeProfile,
    payout_target: str,
    window: int,
    edge_r: str | None = None,
) -> Chain:
    """Simulate the whole path under one window and one payout target.

    Each stage inherits what the previous stage's MEDIAN winner left of the
    window. The median is the right statistic here rather than the mean
    because a path that fails consumes no further budget - it is out.
    """
    record = ftmo_verified()
    edge_r = edge_r if edge_r is not None else str(prof.expectancy_r)
    first, second = record.phases

    a = simulate_challenge(replace(first, max_days=window), prof, paths=PATHS)
    used1 = a.median_days_to_pass
    if used1 is None or used1 >= window:
        return Chain(
            edge_r,
            window,
            payout_target,
            a.passed / PATHS,
            0.0,
            0.0,
            used1,
            None,
            None,
            None,
            False,
            0.0,
            0.0,
            0.0,
            a.expired / PATHS,
        )

    left2 = window - used1
    b = simulate_challenge(replace(second, max_days=left2), prof, paths=PATHS)
    used2 = b.median_days_to_pass
    if used2 is None or used1 + used2 >= window:
        return Chain(
            edge_r,
            window,
            payout_target,
            a.passed / PATHS,
            b.passed / PATHS,
            0.0,
            used1,
            used2,
            None,
            None,
            False,
            float(a.mean_days_to_resolve),
            0.0,
            0.0,
            0.0,
            max(a.expired, b.expired) / PATHS,
        )

    left3 = window - used1 - used2
    funded = AccountRules(
        name=f"FTMO 100K Account (payout target {payout_target})",
        account_size=ACCOUNT_SIZE,
        fee=Decimal(0),
        profit_target_pct=Decimal(payout_target),
        max_drawdown_pct=first.max_drawdown_pct,
        daily_drawdown_pct=first.daily_drawdown_pct,
        trailing_drawdown=False,
        # The funded account carries no minimum-day rule; the binding
        # constraint is the 14-day Reward wait, applied below.
        min_trading_days=0,
        max_days=left3,
        profit_split=PROFIT_SPLIT,
        evidence="VENDOR_PUBLISHED",
    )
    c = simulate_challenge(funded, prof, paths=PATHS)
    used3 = c.median_days_to_pass

    # Reaching the profit is necessary and not sufficient: the Reward claim
    # cannot be made before the 14th day after the first trade. A path that
    # hits its target on day 3 waits; a path with fewer than 10 trading days
    # left in the window cannot be paid inside the window at all.
    reachable = left3 >= REWARD_WAIT_TRADING_DAYS
    effective_days = max(used3 or 0, REWARD_WAIT_TRADING_DAYS) if reachable else None

    gross = (
        (a.passed / PATHS) * (b.passed / PATHS) * (c.passed / PATHS)
        if reachable
        else 0.0
    )
    survival_window = float(FIRM_SURVIVAL_ANNUAL) ** (window / 252.0)
    net = gross * survival_window * float(Decimal(1) - PAYOUT_DENIAL_RATE)
    value = float(ACCOUNT_SIZE * Decimal(payout_target) * PROFIT_SPLIT)

    total = used1 + used2 + effective_days if effective_days is not None else None
    return Chain(
        edge_r=edge_r,
        window_trading_days=window,
        payout_target_pct=payout_target,
        p_phase1=a.passed / PATHS,
        p_phase2=b.passed / PATHS,
        p_funded_target=c.passed / PATHS,
        days_phase1=used1,
        days_phase2=used2,
        days_funded=effective_days,
        days_total=total,
        reward_reachable=reachable,
        mean_days_to_resolve_phase1=float(a.mean_days_to_resolve),
        p_payout_gross=gross,
        p_payout_net=net,
        payout_value=value,
        expired_share=max(a.expired, b.expired, c.expired) / PATHS,
    )


def breakeven_fee(chain: Chain) -> float:
    """The fee at which one attempt's expected value crosses zero.

    One attempt costs `fee` and returns, with probability `p`, a payout of
    `value` AND the fee back. So

        EV = p x (value + fee) - fee = p x value - (1 - p) x fee

    and EV = 0 at `fee = p x value / (1 - p)`. The refund is what puts the
    `(1 - p)` in the denominator: without it the breakeven is `p x value`,
    which is smaller by a factor of `1 / (1 - p)`.
    """
    p = chain.p_payout_net
    if p <= 0:
        return 0.0
    if p >= 1:
        return float("inf")
    return p * chain.payout_value / (1.0 - p)


def attempt_ev(chain: Chain, fee: Decimal) -> float:
    """Expected value of one attempt at a given fee, refund included."""
    p = chain.p_payout_net
    return p * chain.payout_value - (1.0 - p) * float(fee)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    print("=" * 78)
    print("P700 PHASE 0 - CORRECTING P600'S FEE CLAIM")
    print("=" * 78)
    record = ftmo_verified()
    print(f"  P600 reported, from phases[0].fee:      ${record.phases[0].fee:,.0f}")
    print(f"  P401's actual FeeSchedule amount:       {record.fees.amount:,.0f}")
    print(f"  refunded on pass:                       {record.fees.refunded_on_pass}")
    print("  P401's own grade for the amount:        UNVERIFIED (source=None)")
    print("  P401's unmodelled list says so:")
    for item in record.unmodelled:
        print(f"      - {item}")
    print()
    print("  phases[0].fee is zero BY DESIGN, so a two-phase programme is")
    print("  not charged twice. Reading it as the fee was P600's error, and")
    print("  the sentence it produced - 'the capital barrier the prop-firm")
    print("  thesis was built around does not exist' - is withdrawn.")
    result["fee_correction"] = {
        "p600_claimed_usd": float(record.phases[0].fee),
        "p401_fee_schedule_amount": float(record.fees.amount),
        "p401_grade": "UNVERIFIED (source=None, aggregator figure)",
        "refunded_on_pass": record.fees.refunded_on_pass,
        "refund_source": "https://ftmo.com/en/faq/is-the-entry-fee-refunded/",
        "refund_reverified": "2026-09-23, ftmo.com/en/faq/why-is-there-a-fee/",
        "amount_retrievable_here": False,
        "why": (
            "pricelist and challenge-fee pages returned HTTP 404 through "
            "this environment; the 2-Step page renders prices client-side"
        ),
        "withdrawn_claim": (
            "P600: 'the capital barrier the prop-firm thesis was built "
            "around does not exist at that counterparty'"
        ),
    }

    print()
    print("=" * 78)
    print("THE FULL PAYOUT CHAIN, 90 CALENDAR DAYS (64 TRADING DAYS)")
    print("=" * 78)
    print("  Every stage inherits what the previous stage's median winner")
    print("  left. The 14-day Reward wait (10 trading days) is applied on")
    print("  top of reaching the profit, because no profit shortens it.")
    print()
    header = (
        f"{'edge R':<8}{'payout':<8}{'P(ph1)':>8}{'P(ph2)':>8}{'P(fund)':>9}"
        f"{'days':>10}{'P(payout)':>11}{'value':>10}"
    )
    print(header)
    print("-" * 78)

    chains: list[Chain] = []
    for edge in ("0.00", "0.02"):
        for target in ("0.01", "0.02", "0.03", "0.05"):
            chain = run_chain(edge, target, TRADING_DAYS_IN_WINDOW)
            chains.append(chain)
            days = (
                f"{chain.days_phase1}+{chain.days_phase2}+{chain.days_funded}"
                if chain.days_total is not None
                else "does not fit"
            )
            print(
                f"{edge:<8}{target:<8}{chain.p_phase1:>8.4f}"
                f"{chain.p_phase2:>8.4f}{chain.p_funded_target:>9.4f}"
                f"{days:>10}{chain.p_payout_net:>11.4f}"
                f"{chain.payout_value:>10,.0f}"
            )
        print()

    result["chains"] = [c._asdict() for c in chains]

    print("=" * 78)
    print("THE FEE THAT WOULD MAKE ONE ATTEMPT BREAK EVEN")
    print("=" * 78)
    print("  A refunded fee is returned only on the path that pays out, so")
    print("  EV = p x value - (1 - p) x fee, and breakeven is p x value /")
    print("  (1 - p). The refund is worth least when p is smallest.")
    print()
    print(
        f"{'edge R':<8}{'payout':<8}{'P(payout)':>11}{'breakeven fee':>15}"
        f"{'EV @ 540':>11}{'EV @ 1080':>11}"
    )
    print("-" * 78)
    fees_table: list[dict[str, object]] = []
    for chain in chains:
        be = breakeven_fee(chain)
        row = {
            "edge_r": chain.edge_r,
            "payout_target_pct": chain.payout_target_pct,
            "p_payout_net": round(chain.p_payout_net, 5),
            "breakeven_fee": round(be, 2),
            "ev_by_fee": {str(f): round(attempt_ev(chain, f), 2) for f in FEE_RANGE},
        }
        fees_table.append(row)
        print(
            f"{chain.edge_r:<8}{chain.payout_target_pct:<8}"
            f"{chain.p_payout_net:>11.4f}{be:>15,.0f}"
            f"{attempt_ev(chain, Decimal(540)):>11,.0f}"
            f"{attempt_ev(chain, Decimal(1080)):>11,.0f}"
        )
    result["fee_sensitivity"] = fees_table

    plausible_max = float(max(FEE_RANGE))
    worst = min(fees_table, key=lambda r: float(str(r["breakeven_fee"])))
    best = max(fees_table, key=lambda r: float(str(r["breakeven_fee"])))
    print()
    worst_be = float(str(worst["breakeven_fee"]))
    best_be = float(str(best["breakeven_fee"]))
    print(f"  lowest breakeven fee across the grid:  {worst_be:,.0f}")
    print(f"  highest breakeven fee across the grid: {best_be:,.0f}")
    print(f"  top of the plausible fee range:        {plausible_max:,.0f}")
    decided = worst_be > plausible_max
    print()
    if decided:
        print("  EVERY cell breaks even above the top of the plausible range.")
        print("  The unverified fee amount therefore does not change any")
        print("  decision in this milestone, and pinning it is not worth a")
        print("  further retrieval attempt.")
    else:
        print("  At least one cell turns negative inside the plausible range,")
        print("  so the fee amount is decision-relevant and the failure to")
        print("  verify it is a real gap.")
    result["fee_verdict"] = {
        "min_breakeven_fee": worst["breakeven_fee"],
        "max_breakeven_fee": best["breakeven_fee"],
        "plausible_fee_ceiling": plausible_max,
        "fee_amount_changes_a_decision": not decided,
        "aggregator_fee": float(AGGREGATOR_FEE),
    }

    print()
    print("=" * 78)
    print("WHAT THE PAYOUT TARGET IS WORTH, AND WHAT THE EDGE IS WORTH")
    print("=" * 78)
    by_key = {(c.edge_r, c.payout_target_pct): c for c in chains}
    print("  Holding edge at zero, moving the payout target:")
    base = by_key[("0.00", "0.05")]
    for target in ("0.01", "0.02", "0.03", "0.05"):
        c = by_key[("0.00", target)]
        print(
            f"      target {target}:  P(payout) {c.p_payout_net:.4f}   "
            f"value {c.payout_value:>7,.0f}   "
            f"EV {c.p_payout_net * c.payout_value:>8,.0f}"
        )
    print()
    print("  Holding the payout target, adding the documented 2%/yr edge:")
    for target in ("0.01", "0.02", "0.03", "0.05"):
        z = by_key[("0.00", target)]
        e = by_key[("0.02", target)]
        print(
            f"      target {target}:  {z.p_payout_net:.4f} -> "
            f"{e.p_payout_net:.4f}   ({e.p_payout_net - z.p_payout_net:+.4f})"
        )
    print()
    lever_target = max(
        by_key[("0.00", t)].p_payout_net for t in ("0.01", "0.02", "0.03", "0.05")
    ) - min(by_key[("0.00", t)].p_payout_net for t in ("0.01", "0.02", "0.03", "0.05"))
    lever_edge = max(
        by_key[("0.02", t)].p_payout_net - by_key[("0.00", t)].p_payout_net
        for t in ("0.01", "0.02", "0.03", "0.05")
    )
    print(f"  payout-target lever, on P(payout):  {lever_target:+.4f}")
    print(f"  edge lever, on P(payout):           {lever_edge:+.4f}")
    print(
        f"  ratio:                              {lever_target / lever_edge:.1f}x"
        if lever_edge
        else "  edge lever is zero"
    )
    result["levers"] = {
        "payout_target_range_on_p": round(lever_target, 5),
        "documented_edge_max_gain_on_p": round(lever_edge, 5),
        "ratio": round(lever_target / lever_edge, 2) if lever_edge else None,
        "base_case": base._asdict(),
    }

    print()
    print("=" * 78)
    print("SIZING AND FREQUENCY - THE LEVERS THAT NEED NO EDGE")
    print("=" * 78)
    print("  FTMO's drawdown is STATIC (P401, verified), and against a static")
    print("  limit P400 measured that smaller bets raise the pass probability")
    print("  because they overshoot the barriers less. The countervailing")
    print("  force is the clock: smaller bets need more trades, and the 90-day")
    print("  window is finite. So there is an interior optimum, and it is a")
    print("  lever that costs nothing and requires no edge to pull.")
    print()
    print(
        f"{'risk/trade':<12}{'trades/day':<12}{'P(ph1)':>9}{'median d1':>11}"
        f"{'expired1':>10}{'P(payout)':>11}"
    )
    print("-" * 78)
    sizing: list[Cell] = []
    for risk in ("0.0025", "0.005", "0.01", "0.02"):
        for tpd in (1, 3, 6):
            chain = run_chain_profile(
                profile("0.00", risk=risk, tpd=tpd),
                "0.01",
                TRADING_DAYS_IN_WINDOW,
            )
            sizing.append(
                Cell(
                    payout_target_pct="0.01",
                    risk_pct=risk,
                    trades_per_day=tpd,
                    p_payout_net=round(chain.p_payout_net, 5),
                    payout_value=chain.payout_value,
                    expired_share=round(chain.expired_share, 4),
                    breakeven_fee=round(breakeven_fee(chain), 2),
                    ev_at_aggregator_fee=round(attempt_ev(chain, AGGREGATOR_FEE), 2),
                    days=chain.days_total,
                    mean_days_to_resolve_phase1=round(
                        chain.mean_days_to_resolve_phase1, 2
                    ),
                    p_phase1=round(chain.p_phase1, 4),
                    median_days_phase1=chain.days_phase1,
                    median_days_phase2=chain.days_phase2,
                    median_days_funded=chain.days_funded,
                )
            )
            print(
                f"{risk:<12}{tpd:<12}{chain.p_phase1:>9.4f}"
                f"{chain.days_phase1!s:>11}{chain.expired_share:>10.3f}"
                f"{chain.p_payout_net:>11.4f}"
            )
    best_size = max(sizing, key=lambda r: r.p_payout_net)
    worst_size = min(sizing, key=lambda r: r.p_payout_net)
    span = best_size.p_payout_net - worst_size.p_payout_net
    print()
    print(
        f"  best cell:  risk {best_size.risk_pct} x "
        f"{best_size.trades_per_day}/day -> "
        f"P(payout) {best_size.p_payout_net:.4f}"
    )
    print(
        f"  worst cell: risk {worst_size.risk_pct} x "
        f"{worst_size.trades_per_day}/day -> "
        f"P(payout) {worst_size.p_payout_net:.4f}"
    )
    print(f"  sizing lever, on P(payout):         {span:+.4f}")
    print(f"  edge lever, on P(payout):           {lever_edge:+.4f}")
    print()
    print("  READ THE EXPIRED COLUMN BEFORE THE OTHERS. A large expired share")
    print("  means that cell is measuring the 64-day window, not the sizing -")
    print("  the confound `simulate_challenge` documents and that three prior")
    print("  milestones each mistook for a finding.")
    result["sizing_sweep"] = {
        "cells": [c._asdict() for c in sizing],
        "best": best_size._asdict(),
        "worst": worst_size._asdict(),
        "span_on_p_payout": round(span, 5),
        "edge_lever_for_comparison": round(lever_edge, 5),
        "warning": (
            "cells with a large expired share are measuring the window, not the sizing"
        ),
    }

    print()
    print("=" * 78)
    print("THE JOINT OPTIMUM - SIZING AND PAYOUT TARGET TOGETHER")
    print("=" * 78)
    print("  The two levers interact: a larger payout target needs a larger")
    print("  move, which changes which bet size reaches it inside the window.")
    print("  Optimising them separately finds neither optimum, so the grid")
    print("  is swept jointly and ranked by EV at the aggregator fee.")
    print()
    print(
        f"{'target':<9}{'risk':<9}{'t/day':<7}{'P(payout)':>11}{'value':>9}"
        f"{'expired':>9}{'breakeven':>11}{'EV@540':>9}"
    )
    print("-" * 78)
    joint: list[Cell] = []
    for target in ("0.01", "0.02", "0.03", "0.05"):
        cells = []
        for risk in ("0.005", "0.01", "0.02"):
            for tpd in (1, 3, 6):
                chain = run_chain_profile(
                    profile("0.00", risk=risk, tpd=tpd),
                    target,
                    TRADING_DAYS_IN_WINDOW,
                )
                cells.append((risk, tpd, chain))
        risk, tpd, chain = max(cells, key=lambda c: attempt_ev(c[2], AGGREGATOR_FEE))
        be = breakeven_fee(chain)
        joint.append(
            Cell(
                payout_target_pct=target,
                risk_pct=risk,
                trades_per_day=tpd,
                p_payout_net=round(chain.p_payout_net, 5),
                payout_value=chain.payout_value,
                expired_share=round(chain.expired_share, 4),
                breakeven_fee=round(be, 2),
                ev_at_aggregator_fee=round(attempt_ev(chain, AGGREGATOR_FEE), 2),
                days=chain.days_total,
                mean_days_to_resolve_phase1=round(chain.mean_days_to_resolve_phase1, 2),
                p_phase1=round(chain.p_phase1, 4),
                median_days_phase1=chain.days_phase1,
                median_days_phase2=chain.days_phase2,
                median_days_funded=chain.days_funded,
            )
        )
        print(
            f"{target:<9}{risk:<9}{tpd:<7}{chain.p_payout_net:>11.4f}"
            f"{chain.payout_value:>9,.0f}{chain.expired_share:>9.3f}"
            f"{be:>11,.0f}{attempt_ev(chain, AGGREGATOR_FEE):>9,.0f}"
        )
    best_joint = max(joint, key=lambda r: r.ev_at_aggregator_fee)
    print()
    print("  BEST CELL AVAILABLE WITH NO EDGE AT ALL:")
    print(f"      payout target   {best_joint.payout_target_pct}")
    print(f"      risk per trade  {best_joint.risk_pct}")
    print(f"      trades per day  {best_joint.trades_per_day}")
    print(f"      P(payout, 90d)  {best_joint.p_payout_net:.4f}")
    print(f"      breakeven fee   {best_joint.breakeven_fee:,.0f}")
    print(f"      EV at fee 540   {best_joint.ev_at_aggregator_fee:,.0f}")
    print()
    if best_joint.breakeven_fee > float(AGGREGATOR_FEE):
        print("  The best geometry available WITHOUT ANY EDGE breaks even above")
        print("  the aggregator fee. A zero-edge attempt is not a donation; it")
        print("  is a near-fair bet, and the fee refund is why.")
    else:
        print("  Even the best geometry available is negative at the")
        print("  aggregator fee. No sizing choice rescues a zero-edge attempt.")
    result["joint_optimum"] = {
        "grid": [c._asdict() for c in joint],
        "best": best_joint._asdict(),
        "zero_edge_breaks_even": best_joint.breakeven_fee > float(AGGREGATOR_FEE),
    }

    print()
    print("=" * 78)
    print("BEYOND 90 DAYS - WHAT THE FUNDED ACCOUNT IS WORTH IF IT SURVIVES")
    print("=" * 78)
    print("  The 90-day question asks only about the FIRST payout. A funded")
    print("  account that reaches one keeps trading and can pay out again, so")
    print("  pricing an attempt on one payout understates it. `compute_elce`")
    print("  prices the whole stream, with the same ASSUMED counterparty")
    print("  haircuts, and with the day limit LIFTED so the answer is about")
    print("  the programme rather than about the 90-day window.")
    print()
    record = ftmo_verified()
    first, second = record.phases
    lifetime: list[dict[str, object]] = []
    print(
        f"{'edge R':<9}{'risk':<9}{'P(both)':>10}{'payouts':>10}"
        f"{'value':>12}{'fee cost':>11}{'ELCE':>12}"
    )
    print("-" * 78)
    for edge in ("0.00", "0.02"):
        for risk in ("0.005", "0.01"):
            prof = profile(edge, risk=risk, tpd=3)
            res = compute_elce(
                replace(
                    first,
                    fee=AGGREGATOR_FEE,
                    firm_annual_survival=FIRM_SURVIVAL_ANNUAL,
                    payout_denial_rate=PAYOUT_DENIAL_RATE,
                    max_days=None,
                ),
                prof,
                payout_cycle_target_pct=Decimal("0.03"),
                second_phase=replace(second, max_days=None),
                paths=PATHS,
                assumptions=(
                    "fee is the UNVERIFIED aggregator figure",
                    "firm survival and denial rate are P401 ASSUMED values",
                    "the refund is NOT credited here; compute_elce has no "
                    "refund term, so every ELCE below is a LOWER bound",
                ),
            )
            # compute_elce charges the fee on every attempt and never
            # refunds. Credit the refund explicitly: it arrives once, on the
            # attempt that reaches a first reward.
            refund = float(AGGREGATOR_FEE) * float(res.pass_probability)
            lifetime.append(
                {
                    "edge_r": edge,
                    "risk_pct": risk,
                    "pass_probability": float(round(res.pass_probability, 5)),
                    "expected_payouts": float(round(res.expected_funded_payouts, 3)),
                    "expected_payout_value": float(round(res.expected_payout_value, 2)),
                    "expected_fee_cost": float(round(res.expected_fee_cost, 2)),
                    "elce_no_refund": float(round(res.elce, 2)),
                    "refund_credit": round(refund, 2),
                    "elce_with_refund": float(round(res.elce, 2)) + round(refund, 2),
                }
            )
            print(
                f"{edge:<9}{risk:<9}{float(res.pass_probability):>10.4f}"
                f"{float(res.expected_funded_payouts):>10.2f}"
                f"{float(res.expected_payout_value):>12,.0f}"
                f"{float(res.expected_fee_cost):>11,.0f}"
                f"{float(res.elce) + refund:>12,.0f}"
            )
    print()
    print("  These are LOWER bounds on the refund side and UPPER bounds on")
    print("  the counterparty side: the survival and denial figures are P401")
    print("  ASSUMED values, not measurements, and no funded account has ever")
    print("  been opened from this repository.")
    result["lifetime_elce"] = lifetime

    print()
    print("=" * 78)
    print("THE ONE INPUT THAT DECIDES IT - ROUND-TRIP COST")
    print("=" * 78)
    print("  Everything above ran at cost_r = 0, which is not what a trader")
    print("  faces. P350 put the minimum viable edge at -0.027 R and P400")
    print("  recomputed FTMO's at -0.0287 R, so at zero gross edge the whole")
    print("  programme turns on whether the round-trip cost clears 0.027 R.")
    print("  It has never been measured: P600's value-of-information table")
    print("  named it one of only two uncertainties that change an action.")
    print()
    print(
        f"{'cost_r':<9}{'net edge':<11}{'P(ph1)':>9}{'P(payout)':>11}"
        f"{'breakeven fee':>15}{'EV@540':>9}"
    )
    print("-" * 78)
    costs: list[dict[str, object]] = []
    for cost in ("0.000", "0.010", "0.027", "0.050", "0.090"):
        prof = TradeProfile(
            win_rate=Decimal(1) / (Decimal(1) + REWARD),
            reward_risk=REWARD,
            risk_pct=Decimal("0.01"),
            trades_per_day=3,
            cost_r=Decimal(cost),
        )
        chain = run_chain_profile(prof, "0.05", TRADING_DAYS_IN_WINDOW)
        be = breakeven_fee(chain)
        ev = attempt_ev(chain, AGGREGATOR_FEE)
        costs.append(
            {
                "cost_r": cost,
                "net_expectancy_r": float(prof.expectancy_r),
                "p_phase1": round(chain.p_phase1, 4),
                "p_payout_net": round(chain.p_payout_net, 5),
                "breakeven_fee": round(be, 2),
                "ev_at_aggregator_fee": round(ev, 2),
                "expired_share": round(chain.expired_share, 4),
            }
        )
        print(
            f"{cost:<9}{float(prof.expectancy_r):<11.4f}{chain.p_phase1:>9.4f}"
            f"{chain.p_payout_net:>11.4f}{be:>15,.0f}{ev:>9,.0f}"
        )
    crossing = next(
        (c for c in costs if float(str(c["ev_at_aggregator_fee"])) < 0), None
    )
    print()
    if crossing is not None:
        print(f"  EV turns negative between cost_r 0 and {crossing['cost_r']}.")
    print()
    print("  COST_R IS NOT A FREE PARAMETER - IT IS A CONSEQUENCE OF THE STOP.")
    print("  Risk per trade fixes the dollars at risk; the stop distance fixes")
    print("  the position size that puts those dollars at risk; and the cost")
    print("  is the spread times that position. Both scale identically, so")
    print()
    print("      cost_r  =  round-trip cost in price  /  stop distance in price")
    print()
    print("  which makes the MVE a statement about the STOP, not the account.")
    print("  On EUR/USD, at the stated round-trip costs:")
    print()
    print(
        f"{'round trip':<14}{'min stop for 0.027 R':>24}"
        f"{'  cost_r at a 20-pip stop':>26}"
    )
    print("-" * 78)
    stops: list[dict[str, object]] = []
    for pips in (0.3, 0.6, 0.9, 1.5):
        min_stop = pips / 0.027
        at_twenty = pips / 20.0
        stops.append(
            {
                "round_trip_pips": pips,
                "min_stop_pips_for_mve": round(min_stop, 1),
                "cost_r_at_20_pip_stop": round(at_twenty, 4),
            }
        )
        print(f"{pips:<14.1f}{min_stop:>24.1f}{at_twenty:>26.4f}")
    print()
    print("  So the deployable instruction is a stop distance, and it is")
    print("  UNVERIFIED because FTMO's actual round-trip cost on a funded")
    print("  account has never been measured from this repository. The")
    print("  pip figures above are the stated range for raw-spread forex,")
    print("  NOT a measurement, and they span a factor of five.")
    result["cost_sensitivity"] = {
        "cells": costs,
        "mve_p350": -0.027,
        "mve_p400_ftmo": -0.0287,
        "identity": "cost_r = round-trip cost in price / stop distance in price",
        "stop_implications": stops,
        "grade": "UNKNOWN - no measured cost from any venue",
        "p600_voi": (
            "P600 listed 'what is the true cost per trade at a real broker' "
            "as one of two uncertainties that change an action; this is that "
            "uncertainty, quantified"
        ),
    }

    print()
    print("=" * 78)
    print("RETRIES - WHAT THE WINDOW HAS ROOM FOR")
    print("=" * 78)
    print("  The joint optimum resolves faster than the profile every prior")
    print("  milestone used, which leaves the window with room for a SECOND")
    print("  attempt if the first fails. Since the fee is refunded only on")
    print("  the attempt that pays out, a retry costs a full fee - so this")
    print("  is a real decision, not free upside.")
    print()
    print("  Days a phase-one attempt occupies, pass or fail (the mean, not")
    print(
        f"  the winners' median):  "
        f"{best_joint.mean_days_to_resolve_phase1:.1f} trading days"
    )
    median_path = best_joint.days or 0
    print(f"  Days a WINNING path occupies, all three stages: {median_path}")
    print(f"  Window budget:                                  {TRADING_DAYS_IN_WINDOW}")
    print()
    print("  ATTEMPTS THAT FIT. A failed attempt is re-entered the next day,")
    print("  and the retry needs a full winning path in what remains.")
    retries: list[dict[str, object]] = []
    spent = 0.0
    p_none = 1.0
    attempt = 0
    while True:
        attempt += 1
        remaining = TRADING_DAYS_IN_WINDOW - spent
        if remaining < median_path:
            print(
                f"      attempt {attempt}: {remaining:.1f} days left, a "
                f"winning path needs {median_path} - DOES NOT FIT"
            )
            break
        p_none *= 1.0 - best_joint.p_payout_net
        retries.append(
            {
                "attempt": attempt,
                "days_remaining_at_start": round(remaining, 1),
                "cumulative_p_at_least_one": round(1.0 - p_none, 5),
                "cumulative_fee_at_540": attempt * 540,
            }
        )
        print(
            f"      attempt {attempt}: {remaining:.1f} days left, "
            f"P(at least one payout so far) {1 - p_none:.4f}, "
            f"fees paid {attempt * 540:,}"
        )
        spent += best_joint.mean_days_to_resolve_phase1
    print()
    print(f"  P(payout in 90 days), ONE attempt:  {best_joint.p_payout_net:.4f}")
    print(f"  P(payout in 90 days), {len(retries)} attempts: {1 - p_none:.4f}")
    print()
    print("  TWO ASSUMPTIONS, BOTH STATED. Attempts are treated as")
    print("  INDEPENDENT, which they are not if the trader's cost or")
    print("  discipline is the thing failing them - the correlation runs")
    print("  against the retry. And a failed attempt is charged the MEAN")
    print("  phase-one resolve time, which understates the attempts that")
    print("  fail in phase two or in the funded stage. Both push the true")
    print("  figure BELOW the one above, so read it as a ceiling.")
    print()
    ev_multi = (1 - p_none) * best_joint.payout_value - sum(
        (1 - best_joint.p_payout_net) ** i * float(AGGREGATOR_FEE)
        for i in range(len(retries))
    )
    print(f"  EV of the multi-attempt programme at a 540 fee: {ev_multi:,.0f}")
    print("  (each retry's fee is paid only if the previous attempt failed,")
    print("   and the final fee comes back with the payout that arrives)")
    result["retries"] = {
        "attempts_that_fit": len(retries),
        "schedule": retries,
        "p_payout_one_attempt": best_joint.p_payout_net,
        "p_payout_all_attempts": round(1.0 - p_none, 5),
        "ev_multi_attempt_at_aggregator_fee": round(ev_multi, 2),
        "assumptions": (
            "attempts independent (optimistic if the trader is the cause "
            "of failure); a failure charged the MEAN phase-one resolve "
            "time (optimistic for failures later in the chain)",
        ),
    }

    path = OUT / "economics.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
