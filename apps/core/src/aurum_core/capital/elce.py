"""Expected Lifetime Capital Extraction, and the edge required to reach it.

ELCE is what a whole account programme is worth: every payout it will ever
produce, minus every fee it will ever consume, minus the cost of replacing
the accounts that die. It is deliberately a *lifetime* quantity, because a
single pass is not evidence of a programme — a zero-edge trader passes a
one-step challenge about half the time, and the thing that separates them
from an operator is what happens over the next twenty accounts.

**The structure of the answer, before any numbers.** A funded account
earns a payout only by repeating the same barrier problem it just solved,
against a drawdown limit that does not reset when the money is withdrawn.
So the payout stream is a geometric series in the survival probability, and
ELCE has the shape

    ELCE  =  attempts_per_funded_account
             x (payout_size x expected_payouts_per_funded_account)
             -  attempts_per_funded_account x fee

which is positive only when the expected payouts clear the *expected* fee
outlay — not the fee, the fee times the number of attempts each funded
account costs. At a 40% pass rate that multiplier is 2.5, and it is the
term most often left out.

**`breakeven_expectancy_r` is the number this module exists to produce.**
It searches for the per-trade expectancy at which ELCE crosses zero, which
converts an abstract question — *is our edge good enough?* — into a
threshold that can be compared against a measurement. Aurum's measured
edges are the subject of six milestones and the comparison is the point.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.capital.challenge import DEFAULT_PATHS, DEFAULT_SEED, simulate_challenge
from aurum_core.capital.models import (
    AccountRules,
    CapitalError,
    ChallengeOutcome,
    ELCEResult,
    TradeProfile,
)


def _annual_to_period(annual_survival: Decimal, days: int) -> Decimal:
    """Convert an annual survival probability into a per-period one.

    `s ** (days / 365)`, in float, returned as `Decimal` — the same
    disclosed boundary the rest of the package crosses for statistics that
    are not money.
    """
    if annual_survival >= 1:
        return Decimal(1)
    if annual_survival <= 0:
        return Decimal(0)
    return Decimal(str(float(annual_survival) ** (days / 365.0)))


def expected_payouts(survival_per_cycle: Decimal, max_cycles: int = 24) -> Decimal:
    """Expected number of payout cycles a funded account completes.

    A truncated geometric series: the account must survive each cycle to
    reach the next. Truncated rather than infinite because an untruncated
    series quietly assumes the firm, the rules and the edge all persist
    forever, which is the assumption that makes every prop-firm projection
    look good.
    """
    if not (0 <= survival_per_cycle <= 1):
        raise CapitalError(f"survival_per_cycle {survival_per_cycle} is outside [0, 1]")
    if max_cycles < 1:
        raise CapitalError("max_cycles must be at least 1")
    total = Decimal(0)
    running = Decimal(1)
    for _cycle in range(max_cycles):
        running *= survival_per_cycle
        total += running
    return total


def compute_elce(
    rules: AccountRules,
    profile: TradeProfile,
    *,
    payout_cycle_target_pct: Decimal,
    second_phase: AccountRules | None = None,
    funded_trailing: bool | None = None,
    max_cycles: int = 24,
    paths: int = DEFAULT_PATHS,
    seed: int = DEFAULT_SEED,
    assumptions: tuple[str, ...] = (),
) -> ELCEResult:
    """Price one account programme end to end.

    `payout_cycle_target_pct` is the profit a funded account must make
    before a payout is taken. The funded stage is modelled as the *same*
    barrier problem with that target and the firm's drawdown limit, which
    is what it is: passing the challenge does not change the geometry, only
    the stakes.

    **`second_phase` is not optional in spirit.** Most published programmes
    require two evaluations, and leaving the second out is the single
    largest error available here: at zero net edge the first phase alone
    passes 0.463 of the time and the pair passes 0.271. A model that prices
    one phase overstates the programme by a factor of 1.7 before anything
    else is considered. It is typed as optional only because single-phase
    programmes exist.

    `funded_trailing` overrides the drawdown style for the funded stage,
    because several firms run a flat limit during evaluation and a trailing
    one once funded. Measured, that switch costs 5 to 7 points of cycle
    survival.
    """
    challenge = simulate_challenge(rules, profile, paths=paths, seed=seed)
    combined = challenge.pass_probability
    if second_phase is not None:
        phase_two = simulate_challenge(
            second_phase, profile, paths=paths, seed=seed + 2
        )
        combined *= phase_two.pass_probability
    challenge = ChallengeOutcome(
        rules_name=challenge.rules_name,
        paths=challenge.paths,
        passed=challenge.passed,
        failed_total=challenge.failed_total,
        failed_daily=challenge.failed_daily,
        expired=challenge.expired,
        pass_probability=combined,
        consistency_blocked=challenge.consistency_blocked,
        median_days_to_pass=challenge.median_days_to_pass,
        mean_days_to_resolve=challenge.mean_days_to_resolve,
        expectancy_r=challenge.expectancy_r,
        zero_edge_barrier_ratio=challenge.zero_edge_barrier_ratio,
        seed=challenge.seed,
        notes=(
            challenge.notes
            + ("; combined across two phases" if second_phase else "; single phase")
        ),
    )
    if challenge.pass_probability <= 0:
        return ELCEResult(
            rules_name=rules.name,
            pass_probability=Decimal(0),
            expected_funded_payouts=Decimal(0),
            expected_payout_value=Decimal(0),
            expected_fee_cost=rules.fee,
            expected_attempts=Decimal(0),
            elce=-rules.fee,
            elce_per_fee=Decimal(-1),
            breakeven_expectancy_r=None,
            assumptions=assumptions,
        )

    funded_rules = AccountRules(
        name=f"{rules.name} (funded)",
        account_size=rules.account_size,
        fee=Decimal(0),
        profit_target_pct=payout_cycle_target_pct,
        max_drawdown_pct=rules.max_drawdown_pct,
        daily_drawdown_pct=rules.daily_drawdown_pct,
        trailing_drawdown=(
            rules.trailing_drawdown if funded_trailing is None else funded_trailing
        ),
        min_trading_days=rules.min_trading_days,
        max_days=rules.max_days,
        profit_split=rules.profit_split,
        evidence=rules.evidence,
        notes="funded stage: same geometry, different stakes",
    )
    cycle = simulate_challenge(funded_rules, profile, paths=paths, seed=seed + 1)

    payout_size = rules.account_size * payout_cycle_target_pct * rules.profit_split
    attempts_per_funded = Decimal(1) / challenge.pass_probability
    expected_fee = attempts_per_funded * rules.fee

    # Counterparty. Two independent haircuts, both of which P350 omitted:
    #   * the firm may stop honouring payouts before the cycles complete;
    #   * an earned payout may be refused on a rule technicality.
    # Firm survival compounds over the calendar the cycles occupy, so a
    # programme needing two years of cycles carries two years of hazard.
    # Applying it per cycle rather than once is the difference between
    # pricing a counterparty and assuming one away.
    days_per_cycle = cycle.median_days_to_pass or 30
    survival_per_cycle = _annual_to_period(rules.firm_annual_survival, days_per_cycle)
    honoured = Decimal(1) - rules.payout_denial_rate
    payouts = expected_payouts(
        cycle.pass_probability * survival_per_cycle, max_cycles=max_cycles
    )
    expected_value = payouts * payout_size * honoured
    elce = expected_value - expected_fee
    per_fee = elce / expected_fee if expected_fee > 0 else Decimal(0)

    return ELCEResult(
        rules_name=rules.name,
        pass_probability=challenge.pass_probability,
        expected_funded_payouts=payouts,
        expected_payout_value=expected_value,
        expected_fee_cost=expected_fee,
        expected_attempts=attempts_per_funded,
        elce=elce,
        elce_per_fee=per_fee,
        breakeven_expectancy_r=None,
        assumptions=assumptions,
    )


def minimum_viable_edge(
    rules: AccountRules,
    *,
    second_phase: AccountRules | None = None,
    funded_trailing: bool | None = None,
    reward_risk: Decimal,
    risk_pct: Decimal,
    trades_per_day: int,
    payout_cycle_target_pct: Decimal,
    cost_r: Decimal = Decimal(0),
    max_cycles: int = 24,
    paths: int = 4000,
    seed: int = DEFAULT_SEED,
    steps: int = 24,
    min_expectancy_r: Decimal = Decimal("-0.15"),
    max_expectancy_r: Decimal = Decimal("0.25"),
) -> tuple[Decimal | None, list[tuple[Decimal, Decimal]]]:
    """Search for the per-trade expectancy at which ELCE crosses zero.

    Returns the breakeven expectancy — `None` if the programme never turns
    positive within the searched range — together with the whole
    (expectancy, ELCE) curve, because the shape matters as much as the
    crossing: a programme that needs 0.05 R is a different proposition from
    one that needs 0.30 R, and only the curve shows which it is.

    **The range starts negative on purpose.** A payout is many times the
    fee, so the programme can be positive-expectancy for a trader who is
    mildly *unprofitable* per trade, and a scan that began at zero would
    miss the crossing entirely and report the wrong constraint.

    The search is a linear scan, not an optimiser. There is nothing to
    optimise: the function is monotone in expectancy, and a scan makes the
    resolution explicit rather than hiding it inside a solver's tolerance.
    """
    if steps < 4:
        raise CapitalError("a scan needs at least four steps to show a shape")

    curve: list[tuple[Decimal, Decimal]] = []
    breakeven: Decimal | None = None
    previous: tuple[Decimal, Decimal] | None = None

    for step in range(steps + 1):
        expectancy = min_expectancy_r + (
            (max_expectancy_r - min_expectancy_r) * Decimal(step) / Decimal(steps)
        )
        # Solve win_rate from the target expectancy at fixed reward:risk.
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
        result = compute_elce(
            rules,
            profile,
            payout_cycle_target_pct=payout_cycle_target_pct,
            second_phase=second_phase,
            funded_trailing=funded_trailing,
            max_cycles=max_cycles,
            paths=paths,
            seed=seed,
        )
        curve.append((expectancy, result.elce))
        if (
            breakeven is None
            and previous is not None
            and previous[1] < 0 <= result.elce
        ):
            # Linear interpolation between the bracketing scan points.
            span = result.elce - previous[1]
            if span != 0:
                fraction = -previous[1] / span
                breakeven = previous[0] + (expectancy - previous[0]) * fraction
            else:
                breakeven = expectancy
        previous = (expectancy, result.elce)

    return breakeven, curve
