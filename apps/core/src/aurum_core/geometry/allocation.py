"""Spreading a budget across capital-acquisition instruments.

**The honest answer to "how should this be diversified?" is usually "it
should not be."** ELCE is linear in the number of accounts, so an optimiser
maximising expected value alone puts the entire budget into the highest-ELCE
firm and stops. Any recommendation to split has to name the risk that
splitting removes, or it is decoration.

There is exactly one such risk here, and it is the reason this module
exists: **counterparty failure does not diversify inside a firm.** Ten
accounts at one firm share one balance sheet, one regulator, one set of
terms that can be rewritten on a Tuesday. Two firms that fail independently
turn a total loss into a partial one, and that is worth paying for - but
only up to the point where the second firm's ELCE deficit exceeds the
concentration risk it removes.

This module computes that trade-off explicitly instead of asserting a
diversification rule, and reports the concentration it settled on so the
choice is visible.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.geometry.models import (
    AllocationPlan,
    AllocationSlice,
    FirmELCE,
    GeometryError,
)


def allocate(
    priced: list[FirmELCE],
    *,
    budget: Decimal,
    max_share: Decimal = Decimal("0.60"),
    require_positive: bool = True,
) -> AllocationPlan:
    """Allocate `budget` across priced firms, capped at `max_share` each.

    `max_share` is the whole policy, and it is a judgement rather than an
    optimum: no amount of arithmetic here can price the probability that a
    specific private company stops paying, so the cap stands in for a
    number nobody has. Setting it to 1 reproduces the pure expected-value
    answer, which is full concentration.

    `require_positive` drops firms whose programme is negative before a
    single trade. Allocating to them would be buying a known loss for
    diversification, which is not a hedge.
    """
    if budget <= 0:
        raise GeometryError("budget must be positive")
    if not (0 < max_share <= 1):
        raise GeometryError("max_share must lie in (0, 1]")

    eligible = [p for p in priced if p.elce > 0] if require_positive else list(priced)
    if not eligible:
        return AllocationPlan(
            budget=budget,
            rationale=(
                "No firm priced positive at this trade profile. The correct "
                "allocation is zero: there is nothing here to diversify into."
            ),
        )

    ranked = sorted(eligible, key=lambda p: p.elce, reverse=True)
    slices: list[AllocationSlice] = []
    remaining = budget
    total_value = Decimal(0)

    for firm in ranked:
        if remaining <= 0:
            break
        unit_cost = firm.expected_fee
        if unit_cost <= 0:
            continue
        allowed = min(remaining, budget * max_share)
        accounts = int(allowed / unit_cost)
        if accounts < 1:
            continue
        outlay = unit_cost * accounts
        value = firm.elce * accounts
        slices.append(
            AllocationSlice(
                firm=firm.firm,
                account_size=firm.account_size,
                accounts=accounts,
                outlay=outlay,
                expected_value=value,
                share_of_outlay=Decimal(0),
            )
        )
        total_value += value
        remaining -= outlay

    spent = sum((s.outlay for s in slices), Decimal(0))
    if spent <= 0:
        return AllocationPlan(
            budget=budget,
            rationale=(
                "Budget is smaller than one attempt at any positive-ELCE firm. "
                "The binding constraint is the budget, not the allocation."
            ),
        )

    final = tuple(
        AllocationSlice(
            firm=s.firm,
            account_size=s.account_size,
            accounts=s.accounts,
            outlay=s.outlay,
            expected_value=s.expected_value,
            share_of_outlay=s.outlay / spent,
        )
        for s in slices
    )
    concentration = sum((s.share_of_outlay**2 for s in final), Decimal(0))

    # The counterfactual has to be the best firm the budget can actually
    # buy an attempt at. Comparing against one it cannot afford reports a
    # concentrated value of zero and a negative cost of diversifying,
    # which is not a trade-off - it is a budget constraint wearing one.
    affordable = [
        (p.elce * int(budget / p.expected_fee), p)
        for p in ranked
        if p.expected_fee > 0 and int(budget / p.expected_fee) >= 1
    ]
    if not affordable:
        rationale = (
            f"Budget {budget:.0f} does not cover one attempt at any "
            f"positive-ELCE firm; the constraint is the budget."
        )
    else:
        concentrated_value, best = max(affordable, key=lambda pair: pair[0])
        given_up = concentrated_value - total_value
        if given_up > 0:
            rationale = (
                f"Capped at {max_share} per firm. Full concentration on "
                f"{best.firm} would be worth {concentrated_value:.0f}; this "
                f"plan is worth {total_value:.0f}, so diversifying costs "
                f"{given_up:.0f} and buys independence from one counterparty."
            )
        else:
            rationale = (
                f"Capped at {max_share} per firm, but the cap does not bind at "
                f"this budget: the plan is worth {total_value:.0f}, the same as "
                f"concentrating on {best.firm}. Diversification is free here "
                f"only because the budget cannot buy enough accounts to reach "
                f"the cap."
            )

    return AllocationPlan(
        budget=budget,
        slices=final,
        expected_value=total_value,
        concentration=concentration,
        rationale=rationale,
    )
