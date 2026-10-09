"""Pricing a real firm's programme, with the terms P350 and P351 omitted.

P351 ended by saying that reading three firms' published terms was worth
more than any edge Aurum could plausibly find, and priced a representative
shape in the meantime. This module prices the terms themselves. Four of the
differences turn out to matter more than anything either earlier milestone
varied:

**1. The barrier ratio is far worse than assumed.** P350 and P351 both
modelled an 8% target against a 10% drawdown - a ratio of 0.556. The
futures programmes actually published run a 6% target against a 3% to 5%
trailing drawdown, which is 0.333 to 0.455. P351's own geometry sweep found
the programme went negative at 0.43, a value it treated as a pessimistic
corner. It is the middle of the real range.

**2. The fee is often a flow.** A monthly subscription is charged on the
calendar, so a slow attempt and a failed attempt both cost more than a fast
winning one - and it is the failures that run longest, because a drawdown
takes time to find a drifting balance. `FeeSchedule.cost_for` bills whole
months against the simulator's mean duration, not the median duration of
the winners.

**3. Payouts are capped, counted, and gated.** A funded account does not
pay out what the geometry produces; it pays out the smaller of that, a
fixed ceiling, and a fraction of balance - a limited number of times.

**4. Some fees come back.** A refunded evaluation fee makes the whole
programme a different instrument, and it is worth more per dollar than any
plausible difference in profit split.

**What this module still does not model**, and every `FirmRecord` is
required to declare: the minimum-winning-days payout gate, scaling plans
that change contract limits as balance grows, news and weekend
restrictions, and the daily-loss-limit variants that some firms sell as
optional add-ons. Each of these can only reduce the numbers below.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.capital import (
    AccountRules,
    ChallengeOutcome,
    EvidenceGrade,
    TradeProfile,
    simulate_challenge,
)
from aurum_core.geometry.models import FirmELCE, FirmRecord, GeometryError, Sourced

DEFAULT_PATHS = 5000
DEFAULT_SEED = 20260920
MAX_CYCLES = 24
"""Ceiling on payout cycles when a firm publishes no limit of its own.

Truncated for the same reason `capital.expected_payouts` truncates: an
untruncated series assumes the firm, the rules and the edge all persist
forever, which is the assumption that makes every prop-firm projection look
good.
"""


def _annual_to_period(annual: Decimal, days: int) -> Decimal:
    """Convert an annual survival probability to the horizon a cycle occupies."""
    if annual >= 1:
        return Decimal(1)
    if annual <= 0:
        return Decimal(0)
    return Decimal(str(float(annual) ** (days / 365.0)))


def _weakest(*grades: EvidenceGrade) -> EvidenceGrade:
    """The grade a conclusion built from all of these may claim."""
    order: dict[EvidenceGrade, int] = {
        "MEASURED": 3,
        "VENDOR_PUBLISHED": 2,
        "ASSUMED": 1,
        "UNKNOWN": 0,
    }
    return min(grades, key=lambda g: order[g])


def price_firm(
    record: FirmRecord,
    profile: TradeProfile,
    *,
    paths: int = DEFAULT_PATHS,
    seed: int = DEFAULT_SEED,
    max_cycles: int = MAX_CYCLES,
) -> FirmELCE:
    """Price one firm's whole programme end to end.

    The evaluation phases multiply, the funded stage repeats, and the fee
    accrues over the calendar every attempt consumes. Returns the value of
    the programme to a trader with the given profile, net of everything the
    record declares.
    """
    if not record.phases:
        raise GeometryError(f"{record.name}: no evaluation phases to price")

    combined = Decimal(1)
    attempt_days = Decimal(0)
    outcomes: list[ChallengeOutcome] = []
    for index, phase in enumerate(record.phases):
        if not isinstance(phase, AccountRules):
            raise GeometryError(f"{record.name}: phase {index} is not AccountRules")
        run = simulate_challenge(phase, profile, paths=paths, seed=seed + index)
        outcomes.append(run)
        combined *= run.pass_probability
        attempt_days += run.mean_days_to_resolve

    barrier = outcomes[0].zero_edge_barrier_ratio
    if combined <= 0:
        fee = record.fees.cost_for(attempt_days)
        return FirmELCE(
            firm=record.name,
            account_size=record.account_size,
            combined_pass=Decimal(0),
            zero_edge_barrier_ratio=barrier,
            expected_attempts=Decimal(0),
            expected_fee=fee,
            payout_size=Decimal(0),
            expected_payouts=Decimal(0),
            expected_payout_value=Decimal(0),
            elce=-fee,
            mean_days_per_attempt=attempt_days,
            evidence=record.evidence,
            unmodelled=record.unmodelled,
        )

    if not isinstance(record.funded, AccountRules):
        raise GeometryError(f"{record.name}: funded stage is not AccountRules")
    cycle = simulate_challenge(record.funded, profile, paths=paths, seed=seed + 101)

    # Fee. One attempt costs the calendar it occupies; reaching a funded
    # account costs 1/p attempts, and the fee is charged on every one of
    # them - including, crucially, the failures.
    attempts = Decimal(1) / combined
    per_attempt_fee = record.fees.cost_for(attempt_days)
    expected_fee = attempts * per_attempt_fee + record.fees.activation
    if record.fees.refunded_on_pass:
        # The refund arrives once, on the attempt that passes.
        expected_fee -= per_attempt_fee

    # Payout. What the geometry produces, then every cap the firm applies.
    # The gross comes from the funded stage's own target, which is the same
    # barrier the cycle simulation above just resolved - so the payout can
    # never be for a profit the simulation did not earn.
    gross = record.account_size * record.funded.profit_target_pct
    balance = record.account_size + gross
    payout_size = record.payouts.realisable(gross, balance)

    # Cycles. Survival per cycle, discounted for the firm being gone and
    # for a payout being refused, truncated by the firm's own limit.
    days_per_cycle = cycle.median_days_to_pass or 30
    survival = _annual_to_period(
        record.counterparty.annual_survival.value, days_per_cycle
    )
    honoured = Decimal(1) - record.counterparty.payout_denial_rate.value
    ceiling = max_cycles
    if record.payouts.max_payouts is not None:
        ceiling = min(ceiling, record.payouts.max_payouts)

    expected_cycles = Decimal(0)
    running = Decimal(1)
    for _index in range(ceiling):
        running *= cycle.pass_probability * survival
        expected_cycles += running

    value = expected_cycles * payout_size * honoured
    grade = _weakest(
        record.evidence,
        record.counterparty.weakest_grade,
    )

    return FirmELCE(
        firm=record.name,
        account_size=record.account_size,
        combined_pass=combined,
        zero_edge_barrier_ratio=barrier,
        expected_attempts=attempts,
        expected_fee=expected_fee,
        payout_size=payout_size,
        expected_payouts=expected_cycles,
        expected_payout_value=value,
        elce=value - expected_fee,
        mean_days_per_attempt=attempt_days,
        evidence=grade,
        unmodelled=record.unmodelled,
    )


def rank_firms(
    records: list[FirmRecord],
    profile: TradeProfile,
    *,
    paths: int = DEFAULT_PATHS,
    seed: int = DEFAULT_SEED,
) -> list[FirmELCE]:
    """Price every firm against the same trade profile and sort by ELCE.

    The shared profile is the point. A ranking where each firm is priced
    against the profile that suits it measures nothing, because the trader
    is one person who will pick one firm.
    """
    priced = [price_firm(r, profile, paths=paths, seed=seed) for r in records]
    return sorted(priced, key=lambda r: r.elce, reverse=True)


def minimum_viable_edge_for(
    record: FirmRecord,
    *,
    reward_risk: Decimal,
    risk_pct: Decimal,
    trades_per_day: int,
    cost_r: Decimal = Decimal(0),
    paths: int = 2000,
    seed: int = DEFAULT_SEED,
    steps: int = 20,
    low: Decimal = Decimal("-0.10"),
    high: Decimal = Decimal("0.40"),
) -> tuple[Decimal | None, list[tuple[Decimal, Decimal]]]:
    """The per-trade expectancy at which this firm's programme breaks even.

    Scanned rather than solved, so the resolution is visible instead of
    hidden in a solver tolerance. Returns `None` when the programme never
    turns positive in the searched range - which, against the real futures
    geometry, is an outcome that actually occurs and is the finding rather
    than a failure of the search.
    """
    if steps < 4:
        raise GeometryError("a scan needs at least four steps to show a shape")
    curve: list[tuple[Decimal, Decimal]] = []
    breakeven: Decimal | None = None
    previous: tuple[Decimal, Decimal] | None = None

    for step in range(steps + 1):
        expectancy = low + (high - low) * Decimal(step) / Decimal(steps)
        win_rate = (Decimal(1) + expectancy + cost_r) / (Decimal(1) + reward_risk)
        if not (0 <= win_rate <= 1):
            continue
        profile = TradeProfile(
            win_rate=win_rate,
            reward_risk=reward_risk,
            risk_pct=risk_pct,
            trades_per_day=trades_per_day,
            cost_r=cost_r,
        )
        priced = price_firm(record, profile, paths=paths, seed=seed)
        curve.append((expectancy, priced.elce))
        if (
            breakeven is None
            and previous is not None
            and previous[1] < 0 <= priced.elce
        ):
            span = priced.elce - previous[1]
            breakeven = (
                previous[0] + (expectancy - previous[0]) * (-previous[1] / span)
                if span != 0
                else expectancy
            )
        previous = (expectancy, priced.elce)

    return breakeven, curve


def assumed(value: Decimal, note: str) -> Sourced[Decimal]:
    """A disclosed modelling assumption, for inputs no source establishes."""
    return Sourced(value, "ASSUMED", note=note)
