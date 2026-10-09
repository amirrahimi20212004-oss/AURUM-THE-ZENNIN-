"""Tests for the reality corrections P350's model was missing (P351).

P350 priced a prop-firm programme as a pure barrier problem against an
immortal counterparty. Both halves of that are wrong, and this file pins
the two repairs:

* a **consistency cap**, which gates a payout on *how* the profit was
  earned rather than how much, and which P350 omitted entirely;
* a **counterparty**, which may stop honouring payouts or refuse one on a
  technicality, and which P350 assumed away by construction.

The tests below deliberately assert *directions and exact identities*
rather than simulated point estimates. At 4,000 paths the standard error
on a pass probability near 0.5 is about 0.008, so any threshold tighter
than a couple of points would be testing the seed rather than the model.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.capital import (
    AccountRules,
    CapitalError,
    ELCEResult,
    TradeProfile,
    compute_elce,
    simulate_challenge,
    zero_edge_profile,
)

PATHS = 4000
"""Enough that a two-point difference is signal; small enough to stay fast."""


def _rules(
    *,
    target: str = "0.08",
    drawdown: str = "0.10",
    cap: str | None = None,
    survival: str = "1",
    denial: str = "0",
) -> AccountRules:
    return AccountRules(
        name=f"cap={cap} survival={survival} denial={denial}",
        account_size=Decimal(100000),
        fee=Decimal(500),
        profit_target_pct=Decimal(target),
        max_drawdown_pct=Decimal(drawdown),
        daily_drawdown_pct=None,
        trailing_drawdown=False,
        min_trading_days=5,
        max_days=2000,
        profit_split=Decimal("0.8"),
        consistency_cap=Decimal(cap) if cap is not None else None,
        firm_annual_survival=Decimal(survival),
        payout_denial_rate=Decimal(denial),
        evidence="ASSUMED",
    )


def _profile(risk: str, trades_per_day: int) -> TradeProfile:
    """A zero-edge profile at a chosen daily scale.

    Zero edge on purpose: it isolates the rule being tested from any drift,
    so a difference in pass probability can only be the rule.
    """
    return zero_edge_profile(Decimal(2), Decimal(risk), trades_per_day)


# --------------------------------------------------------------------------
# The consistency cap
# --------------------------------------------------------------------------


def test_a_consistency_cap_can_only_lower_the_pass_probability() -> None:
    """It is a gate, never a gift. Tightening it must be monotone."""
    profile = _profile("0.01", 3)
    uncapped = simulate_challenge(_rules(), profile, paths=PATHS)
    loose = simulate_challenge(_rules(cap="0.60"), profile, paths=PATHS)
    tight = simulate_challenge(_rules(cap="0.30"), profile, paths=PATHS)

    assert tight.pass_probability <= loose.pass_probability
    assert loose.pass_probability <= uncapped.pass_probability
    assert tight.pass_probability < uncapped.pass_probability


def test_a_blocked_path_keeps_trading_rather_than_leaving_the_partition() -> None:
    """`consistency_blocked` overlaps the outcomes, it does not extend them.

    A refused path is still trading, so it must still terminate as a pass,
    a failure or an expiry. If the four outcome counts stopped summing to
    `paths`, the tally would be silently double-counting.
    """
    outcome = simulate_challenge(_rules(cap="0.30"), _profile("0.01", 3), paths=PATHS)

    assert outcome.consistency_blocked > 0
    total = (
        outcome.passed + outcome.failed_total + outcome.failed_daily + outcome.expired
    )
    assert total == outcome.paths
    assert outcome.consistency_blocked <= outcome.paths


def test_a_blocked_path_can_still_go_on_to_fail() -> None:
    """The tally must include the rule's worst case, not just its mildest.

    Counting only the refused paths that then ran out of days would hide
    the ones the refusal forced to keep trading until the drawdown killed
    them — which is the expensive outcome, and the reason the tally counts
    every refusal regardless of what followed.
    """
    profile = _profile("0.01", 3)
    capped = simulate_challenge(_rules(cap="0.30"), profile, paths=PATHS)
    uncapped = simulate_challenge(_rules(), profile, paths=PATHS)

    # The cap cannot create passes, so every pass it removed became a
    # failure or an expiry — and more failures is the claim being pinned.
    assert capped.pass_probability < uncapped.pass_probability
    assert capped.failed_total + capped.expired > uncapped.failed_total + (
        uncapped.expired
    )
    assert capped.consistency_blocked > capped.expired


def test_the_cap_is_inert_when_a_single_day_cannot_move_the_target() -> None:
    """A day too small to concentrate profit cannot trip a concentration
    rule, whatever the cap says. This is the boundary the next test's
    gradient runs away from."""
    profile = _profile("0.0025", 3)
    uncapped = simulate_challenge(_rules(), profile, paths=PATHS)
    capped = simulate_challenge(_rules(cap="0.30"), profile, paths=PATHS)

    assert capped.consistency_blocked == 0
    assert capped.pass_probability == uncapped.pass_probability


def test_more_trades_per_day_makes_the_cap_cheaper_not_dearer() -> None:
    """**The measurement that corrected this module's own documentation.**

    Holding the daily risk budget fixed at 3%, a day built from many small
    bets lands near its mean, so profit spreads across days and the cap
    stops binding. An earlier draft asserted the reverse — that the cap
    punishes low trade frequency — and this is the check that would have
    caught it.
    """

    def cost_of_cap(risk: str, trades_per_day: int) -> Decimal:
        profile = _profile(risk, trades_per_day)
        uncapped = simulate_challenge(_rules(), profile, paths=PATHS)
        capped = simulate_challenge(_rules(cap="0.30"), profile, paths=PATHS)
        return uncapped.pass_probability - capped.pass_probability

    one_big = cost_of_cap("0.03", 1)  # 3% daily budget in one bet
    many_small = cost_of_cap("0.0025", 12)  # the same 3% in twelve

    assert one_big > many_small
    # Measured 0.157 against 0.052; assert a gap far wider than the ~0.01
    # sampling error on the difference of two 4,000-path estimates.
    assert one_big - many_small > Decimal("0.05")


def test_larger_risk_per_trade_makes_the_cap_dearer() -> None:
    """The half of the original claim that survived measurement: at a fixed
    trade count, betting bigger concentrates profit into fewer days."""

    def cost_of_cap(risk: str) -> Decimal:
        profile = _profile(risk, 3)
        uncapped = simulate_challenge(_rules(), profile, paths=PATHS)
        capped = simulate_challenge(_rules(cap="0.30"), profile, paths=PATHS)
        return uncapped.pass_probability - capped.pass_probability

    assert cost_of_cap("0.02") > cost_of_cap("0.005")


# --------------------------------------------------------------------------
# The counterparty
# --------------------------------------------------------------------------


def _elce(rules: AccountRules) -> ELCEResult:
    return compute_elce(
        rules,
        zero_edge_profile(Decimal(2), Decimal("0.005"), 3),
        payout_cycle_target_pct=Decimal("0.08"),
        second_phase=_rules(target="0.05"),
        funded_trailing=True,
        paths=PATHS,
    )


def test_counterparty_defaults_are_the_p350_assumption() -> None:
    """Default survival 1 and denial 0 reproduce P350 exactly — stated as a
    test so the default is recognised as a modelling choice rather than a
    neutral value."""
    assert _rules().firm_annual_survival == Decimal(1)
    assert _rules().payout_denial_rate == Decimal(0)

    stated = _elce(_rules(survival="1", denial="0"))
    defaulted = _elce(_rules())
    assert stated.elce == defaulted.elce


def test_payout_denial_scales_the_payout_stream_exactly() -> None:
    """Denial is a flat haircut on realised value, so halving the honoured
    rate must halve the expected payout value exactly — not approximately.
    An exact identity is available here, so nothing weaker is acceptable."""
    base = _elce(_rules())
    denied = _elce(_rules(denial="0.5"))

    ratio = denied.expected_payout_value / base.expected_payout_value
    assert abs(ratio - Decimal("0.5")) < Decimal("1e-20")
    # A haircut on the payout cannot change the odds of earning it.
    assert denied.pass_probability == base.pass_probability


def test_firm_failure_lowers_value_without_touching_the_odds() -> None:
    """Counterparty hazard is priced on the payout stream, never on the
    barrier problem: the trader's chance of passing is unchanged by who is
    holding the money."""
    base = _elce(_rules())
    risky = _elce(_rules(survival="0.5"))

    assert risky.elce < base.elce
    assert risky.pass_probability == base.pass_probability


def test_a_short_payout_horizon_blunts_firm_failure_risk() -> None:
    """**P351's correction to P350's own warning.**

    P350 flagged counterparty risk as the dominant threat. It is not: the
    payout horizon is weeks, most of the value is extracted in the first
    cycle or two, and a hazard quoted per *year* barely discounts it. Even
    a coin-flip chance the firm is gone within twelve months leaves the
    large majority of the programme's value intact.
    """
    base = _elce(_rules())
    risky = _elce(_rules(survival="0.5"))

    retained = risky.elce / base.elce
    assert retained > Decimal("0.75")


def test_firm_survival_is_monotone_in_value() -> None:
    """A worse counterparty is never worth more."""
    values = [_elce(_rules(survival=s)).elce for s in ("0.5", "0.7", "0.9", "1")]
    assert values == sorted(values)


# --------------------------------------------------------------------------
# The inputs are rules, so they are validated like rules
# --------------------------------------------------------------------------


@pytest.mark.parametrize("cap", ["0", "-0.1", "1.5"])
def test_an_impossible_consistency_cap_is_refused(cap: str) -> None:
    """A cap of zero blocks every payout and a cap above one can never
    bind; both mean the terms were transcribed wrongly."""
    with pytest.raises(CapitalError, match="consistency_cap"):
        _rules(cap=cap)


@pytest.mark.parametrize("survival", ["-0.1", "1.1"])
def test_an_impossible_firm_survival_is_refused(survival: str) -> None:
    with pytest.raises(CapitalError, match="firm_annual_survival"):
        _rules(survival=survival)


@pytest.mark.parametrize("denial", ["-0.1", "1.1"])
def test_an_impossible_denial_rate_is_refused(denial: str) -> None:
    with pytest.raises(CapitalError, match="payout_denial_rate"):
        _rules(denial=denial)


def test_a_replay_reproduces_the_capped_result_exactly() -> None:
    """Determinism is the platform rule, and the cap introduces per-path
    state (`best_day`), which is exactly the kind of thing that leaks
    between paths if it is not reset."""
    profile = _profile("0.01", 3)
    first = simulate_challenge(_rules(cap="0.30"), profile, paths=PATHS, seed=99)
    second = simulate_challenge(_rules(cap="0.30"), profile, paths=PATHS, seed=99)

    assert first.pass_probability == second.pass_probability
    assert first.consistency_blocked == second.consistency_blocked
