"""Tests for capital geometry: provenance, programme pricing, allocation.

Three groups. The first pins the epistemic machinery - a package whose
whole claim is that it grades its inputs honestly has to be tested on the
grading, not only on the arithmetic. The second pins the four programme
terms `capital` never modelled, each of which only ever reduces the answer.
The third pins the findings P400 produced, including the one that corrects
a claim `capital` had documented.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge
from aurum_core.geometry import (
    CounterpartyScore,
    EdgeRecord,
    FeeSchedule,
    FirmRecord,
    GeometryError,
    PayoutPolicy,
    ResearchActivity,
    Sourced,
    allocate,
    price_firm,
    rank_by_efficiency,
    rank_by_survival,
    rank_firms,
)

PATHS = 2000


def _rules(
    name: str,
    target: str,
    drawdown: str,
    *,
    trailing: bool = False,
    cap: str | None = None,
    days: int | None = None,
) -> AccountRules:
    return AccountRules(
        name=name,
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal(target),
        max_drawdown_pct=Decimal(drawdown),
        daily_drawdown_pct=None,
        trailing_drawdown=trailing,
        min_trading_days=0,
        max_days=days,
        profit_split=Decimal("0.9"),
        consistency_cap=Decimal(cap) if cap else None,
        evidence="ASSUMED",
    )


def _counterparty() -> CounterpartyScore:
    return CounterpartyScore(
        firm="T",
        annual_survival=Sourced(Decimal(1), "ASSUMED"),
        payout_denial_rate=Sourced(Decimal(0), "ASSUMED"),
        years_operating=Sourced(5, "ASSUMED"),
    )


def _firm(
    *,
    phases: tuple[AccountRules, ...] | None = None,
    fees: FeeSchedule | None = None,
    payouts: PayoutPolicy | None = None,
) -> FirmRecord:
    return FirmRecord(
        name="T",
        instrument="futures",
        account_size=Decimal(100000),
        phases=phases or (_rules("p1", "0.08", "0.10"),),
        funded=_rules("funded", "0.05", "0.10"),
        fees=fees or FeeSchedule(kind="ONE_TIME", amount=Decimal(500)),
        payouts=payouts or PayoutPolicy(split=Decimal("0.9")),
        counterparty=_counterparty(),
        evidence="ASSUMED",
    )


def _profile(risk: str = "0.005", trades: int = 3) -> TradeProfile:
    return TradeProfile(
        win_rate=Decimal(1) / Decimal(3),
        reward_risk=Decimal(2),
        risk_pct=Decimal(risk),
        trades_per_day=trades,
    )


# --------------------------------------------------------------------------
# Provenance
# --------------------------------------------------------------------------


@pytest.mark.parametrize("grade", ["MEASURED", "VENDOR_PUBLISHED"])
def test_a_grade_that_asserts_provenance_needs_a_source(grade: str) -> None:
    """The whole package rests on this. A number claiming to have been read
    somewhere must say where, or the grade is decoration."""
    with pytest.raises(GeometryError, match="source is required"):
        Sourced(Decimal(1), grade)  # type: ignore[arg-type]


def test_an_assumption_needs_no_source_but_is_not_trusted() -> None:
    """A disclosed assumption is legitimate; it just cannot carry a
    conclusion by itself."""
    assumed = Sourced(Decimal("0.9"), "ASSUMED", note="stated modelling choice")
    assert not assumed.trusted
    assert Sourced(Decimal(1), "VENDOR_PUBLISHED", source="https://x").trusted


def test_a_counterparty_score_reports_its_weakest_input() -> None:
    """Reporting the best grade is how an unverified model passes for a
    verified one."""
    score = CounterpartyScore(
        firm="T",
        annual_survival=Sourced(Decimal("0.9"), "VENDOR_PUBLISHED", source="https://x"),
        payout_denial_rate=Sourced(Decimal("0.1"), "ASSUMED"),
        years_operating=Sourced(None, "UNKNOWN"),
    )
    assert score.weakest_grade == "UNKNOWN"


def test_a_priced_firm_cannot_claim_a_better_grade_than_its_inputs() -> None:
    record = _firm()
    priced = price_firm(record, _profile(), paths=PATHS)
    assert priced.evidence == "ASSUMED"


# --------------------------------------------------------------------------
# The four terms capital never modelled
# --------------------------------------------------------------------------


def test_a_monthly_fee_bills_whole_months() -> None:
    """A subscription is not prorated when the drawdown ends an attempt on
    day 32, and pretending otherwise understates every slow strategy."""
    monthly = FeeSchedule(kind="MONTHLY", amount=Decimal(99))
    assert monthly.cost_for(Decimal(1)) == Decimal(99)
    assert monthly.cost_for(Decimal(21)) == Decimal(99)
    assert monthly.cost_for(Decimal(22)) == Decimal(198)
    # A one-time fee ignores duration entirely - the distinction being tested.
    once = FeeSchedule(kind="ONE_TIME", amount=Decimal(99))
    assert once.cost_for(Decimal(200)) == Decimal(99)


def test_a_monthly_fee_costs_more_than_a_one_time_fee_for_slow_attempts() -> None:
    slow = Decimal(63)  # three months
    assert FeeSchedule(kind="MONTHLY", amount=Decimal(99)).cost_for(slow) == Decimal(
        297
    )


def test_the_tightest_payout_cap_is_the_one_that_binds() -> None:
    """Three ceilings apply at once and the model must take the smallest."""
    policy = PayoutPolicy(
        split=Decimal("0.9"),
        per_payout_cap=Decimal(2500),
        balance_fraction_cap=Decimal("0.5"),
    )
    # Geometry produces 2,700; the absolute cap binds first.
    assert policy.realisable(Decimal(3000), Decimal(103000)) == Decimal(2500)
    # A tiny balance makes the fractional cap bind instead.
    assert policy.realisable(Decimal(3000), Decimal(1000)) == Decimal(500)


def test_a_payout_cap_can_only_reduce_the_programme() -> None:
    uncapped = price_firm(_firm(), _profile(), paths=PATHS)
    capped = price_firm(
        _firm(payouts=PayoutPolicy(split=Decimal("0.9"), per_payout_cap=Decimal(100))),
        _profile(),
        paths=PATHS,
    )
    assert capped.elce < uncapped.elce


def test_limiting_the_payout_count_can_only_reduce_the_programme() -> None:
    unlimited = price_firm(_firm(), _profile(), paths=PATHS)
    limited = price_firm(
        _firm(payouts=PayoutPolicy(split=Decimal("0.9"), max_payouts=1)),
        _profile(),
        paths=PATHS,
    )
    assert limited.expected_payouts < unlimited.expected_payouts


def test_a_refunded_fee_returns_exactly_one_attempt() -> None:
    """The refund arrives once, on the attempt that passes - not on every
    attempt, which would make a failed programme profitable."""
    fees = FeeSchedule(kind="ONE_TIME", amount=Decimal(500))
    plain = price_firm(_firm(fees=fees), _profile(), paths=PATHS)
    refunded = price_firm(
        _firm(fees=replace(fees, refunded_on_pass=True)), _profile(), paths=PATHS
    )
    assert plain.expected_fee - refunded.expected_fee == Decimal(500)


def test_two_phases_multiply_and_the_product_is_below_either() -> None:
    one = price_firm(_firm(), _profile(), paths=PATHS)
    two = price_firm(
        _firm(phases=(_rules("p1", "0.08", "0.10"), _rules("p2", "0.05", "0.10"))),
        _profile(),
        paths=PATHS,
    )
    assert two.combined_pass < one.combined_pass


# --------------------------------------------------------------------------
# P400's findings
# --------------------------------------------------------------------------


def test_sizing_down_reverses_under_a_trailing_drawdown() -> None:
    """**The finding that corrected `capital`'s own documentation.**

    `capital` measured, against a flat drawdown, that smaller bets raise
    the zero-edge pass probability toward the barrier ratio. A trailing
    limit ratchets once per new high and the number of new highs grows with
    the number of trades, so the same advice should reverse. It does.
    """
    # The day limit is lifted. At the simulator's 120-day default the
    # small-risk rows run out of days instead of failing, and the expiries
    # masquerade as the effect - the same confound P351 hit, and which the
    # first draft of this test hit again.
    combine = _rules("combine", "0.06", "0.03", trailing=True, days=2000)
    flat = replace(combine, trailing_drawdown=False)

    def passes(rules: AccountRules, risk: str) -> Decimal:
        run = simulate_challenge(rules, _profile(risk), paths=4000)
        assert run.expired == 0, "day limit is binding; this measures time, not size"
        return run.pass_probability

    # Flat: smaller is better, converging up toward the 0.333 barrier ratio.
    assert passes(flat, "0.0025") > passes(flat, "0.01")
    # Trailing: smaller is worse, and by a wide margin.
    assert passes(combine, "0.0025") < passes(combine, "0.005")
    assert passes(combine, "0.005") - passes(combine, "0.0025") > Decimal("0.03")


def test_the_real_futures_barrier_is_far_harsher_than_p350_assumed() -> None:
    """P350 and P351 both modelled 8% against 10%, a ratio of 0.556. The
    futures programmes actually published run 6% against 3%."""
    assumed_ratio = _rules("p350", "0.08", "0.10").barrier_ratio
    real_ratio = _rules("topstep", "0.06", "0.03").barrier_ratio
    assert assumed_ratio > Decimal("0.55")
    assert real_ratio < Decimal("0.34")


def test_ranking_uses_one_profile_for_every_firm() -> None:
    """A ranking where each firm is priced against the profile that suits it
    measures nothing: the trader is one person who will pick one firm."""
    generous = _firm()
    harsh = FirmRecord(
        name="H",
        instrument="futures",
        account_size=Decimal(100000),
        phases=(_rules("h1", "0.06", "0.03", trailing=True),),
        funded=_rules("hf", "0.03", "0.03", trailing=True),
        fees=FeeSchedule(kind="ONE_TIME", amount=Decimal(500)),
        payouts=PayoutPolicy(split=Decimal("0.9")),
        counterparty=_counterparty(),
        evidence="ASSUMED",
    )
    ranked = rank_firms([harsh, generous], _profile(), paths=PATHS)
    assert [r.firm for r in ranked] == ["T", "H"]
    assert ranked[0].elce >= ranked[1].elce


# --------------------------------------------------------------------------
# Allocation
# --------------------------------------------------------------------------


def test_an_uncapped_allocation_concentrates() -> None:
    """Expected value is linear in accounts, so without a cap the optimiser
    must put everything on the best firm. A model that diversified anyway
    would be smuggling in a preference."""
    priced = rank_firms([_firm()], _profile(), paths=PATHS)
    plan = allocate(priced, budget=Decimal(10000), max_share=Decimal(1))
    assert len(plan.slices) == 1
    assert plan.concentration == Decimal(1)


def test_allocating_to_nothing_is_a_legitimate_answer() -> None:
    """When no firm is positive the correct allocation is zero. Spreading a
    known loss across counterparties is not a hedge."""
    doomed = _firm(
        payouts=PayoutPolicy(split=Decimal("0.9"), per_payout_cap=Decimal(1))
    )
    priced = rank_firms([doomed], _profile(), paths=PATHS)
    plan = allocate(priced, budget=Decimal(10000))
    assert plan.slices == ()
    assert "zero" in plan.rationale


def test_a_budget_too_small_for_one_attempt_says_so() -> None:
    priced = rank_firms([_firm()], _profile(), paths=PATHS)
    plan = allocate(priced, budget=Decimal(1))
    assert "budget" in plan.rationale.lower()


# --------------------------------------------------------------------------
# Survival and velocity
# --------------------------------------------------------------------------


def _edge(name: str, years: int | None, quality: str, decay: str) -> EdgeRecord:
    return EdgeRecord(
        name=name,
        family="f",
        first_documented=Sourced(None, "UNKNOWN"),
        years_post_publication=Sourced(years, "ASSUMED"),
        markets=Sourced("x", "ASSUMED"),
        evidence_quality=quality,  # type: ignore[arg-type]
        decay_risk=decay,  # type: ignore[arg-type]
        implementation_complexity="LOW",
        aurum_can_test=False,
    )


def test_survival_ranking_is_lexicographic_not_weighted() -> None:
    """A weighted score would let strong evidence offset weak survival,
    which is exactly the substitution this module refuses."""
    ranked = rank_by_survival(
        [
            _edge("young but well evidenced", 2, "MEASURED", "LOW"),
            _edge("old and poorly evidenced", 30, "UNKNOWN", "HIGH"),
        ]
    )
    assert ranked[0].name == "old and poorly evidenced"


def test_an_unsurvived_effect_ranks_last() -> None:
    ranked = rank_by_survival(
        [
            _edge("never survived", None, "MEASURED", "UNKNOWN"),
            _edge("ten", 10, "ASSUMED", "LOW"),
        ]
    )
    assert ranked[-1].name == "never survived"


def test_research_efficiency_rewards_falsification_over_volume() -> None:
    """A short study that destroyed a belief outranks a long one that
    confirmed the status quo - the ordering P400 exists to surface."""
    long_study = ResearchActivity(
        name="long",
        milestone="M",
        cost_days=Decimal(28),
        decisions_changed=0,
        assumptions_falsified=1,
        edges_validated=0,
        reusable_capability=True,
    )
    short_study = ResearchActivity(
        name="short",
        milestone="P",
        cost_days=Decimal(1),
        decisions_changed=3,
        assumptions_falsified=4,
        edges_validated=0,
        reusable_capability=True,
    )
    assert [a.name for a in rank_by_efficiency([long_study, short_study])] == [
        "short",
        "long",
    ]


def test_a_zero_cost_activity_is_refused() -> None:
    activity = ResearchActivity(
        name="free lunch",
        milestone="M",
        cost_days=Decimal(0),
        decisions_changed=1,
        assumptions_falsified=0,
        edges_validated=0,
        reusable_capability=False,
    )
    with pytest.raises(GeometryError, match="cost_days"):
        _ = activity.research_efficiency
