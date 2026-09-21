"""Tests for primary-source verification and the drawdown rules it uncovered.

Two groups. The first pins the machinery that makes provenance structural
rather than decorative: a source must be on the firm's own domain and must
carry the quoted rule text, an unsourced claim cannot be silently upgraded,
and the gate refuses to price rather than substituting a guess.

The second pins the two published drawdown rules P400 modelled wrongly.
Both make an account strictly easier, and both were found only by reading
the firm's own page.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge
from aurum_core.geometry import (
    Claim,
    GeometryError,
    PrimarySource,
    VerificationReport,
    compare_to_disclosure,
    require_verified,
)

WHEN = date(2026, 9, 21)
PATHS = 8000


def _source(url: str = "https://help.topstep.com/en/articles/1") -> PrimarySource:
    return PrimarySource(url, WHEN, "the quoted rule text", "topstep.com")


def _report(*claims: Claim[object]) -> VerificationReport:
    return VerificationReport(
        firm="T",
        claims=claims,
        payout_evidence="NONE",
        payout_evidence_basis="none located",
    )


# --------------------------------------------------------------------------
# Provenance has to be structural or it is decoration
# --------------------------------------------------------------------------


def test_a_source_must_carry_the_quoted_rule_text() -> None:
    """A URL proves a page was visited. The quote is what lets a later
    reader check that the number in the model is the number on the page -
    the one failure P400 could not rule out."""
    with pytest.raises(GeometryError, match="quoted rule text"):
        PrimarySource("https://help.topstep.com/x", WHEN, "   ")


def test_a_third_party_restating_a_rule_is_not_a_primary_source() -> None:
    """The specific substitution this milestone exists to prevent."""
    with pytest.raises(GeometryError, match="not on the firm's own domain"):
        PrimarySource(
            "https://propdatalab.com/firms/topstep/", WHEN, "6% target", "topstep.com"
        )


@pytest.mark.parametrize("url", ["not-a-url", "", "ftp://x/y", "topstep.com/rules"])
def test_an_unusable_url_is_refused(url: str) -> None:
    with pytest.raises(GeometryError, match="not a usable source URL"):
        PrimarySource(url, WHEN, "quote")


def test_an_unsourced_claim_is_unverified_and_stays_that_way() -> None:
    """There is no middle grade to hide in. P400 had four and the middle
    two did the damage."""
    assert Claim("fee", Decimal(99)).status == "UNVERIFIED"
    assert not Claim("fee", Decimal(99)).verified
    assert Claim("fee", Decimal(99), _source()).status == "VERIFIED"


def test_the_gate_refuses_and_names_what_is_missing() -> None:
    """Refusing without naming the gap would just move the guesswork."""
    report = _report(
        Claim("target", Decimal("0.06"), _source()),
        Claim("fee", Decimal(99)),
        Claim("activation", Decimal(149)),
    )
    with pytest.raises(GeometryError) as caught:
        require_verified(report)
    message = str(caught.value)
    assert "fee" in message and "activation" in message
    assert "target" not in message


def test_a_fully_verified_report_passes_the_gate() -> None:
    require_verified(_report(Claim("target", Decimal("0.06"), _source())))


def test_verified_fraction_counts_what_was_actually_read() -> None:
    report = _report(
        Claim("a", 1, _source()),
        Claim("b", 2, _source()),
        Claim("c", 3),
        Claim("d", 4),
    )
    assert report.verified_fraction == Decimal("0.5")
    assert not report.priceable


# --------------------------------------------------------------------------
# Letting reality answer back
# --------------------------------------------------------------------------


def test_a_disclosure_inside_the_range_supports_no_conclusion_about_edge() -> None:
    """The careful reading. One disclosed rate cannot separate 'they size
    larger' from 'they have a small negative edge', so the honest finding
    is consistency, not proof."""
    check = compare_to_disclosure(
        "T", Decimal("0.168"), [Decimal("0.154"), Decimal("0.226")]
    )
    assert check.consistent
    assert "does not establish" in check.reading


def test_a_disclosure_below_the_whole_range_is_a_deficit() -> None:
    """If real participants do worse than a disciplined zero-edge trader at
    every modelled size, the barrier model is missing something real."""
    check = compare_to_disclosure(
        "T", Decimal("0.05"), [Decimal("0.154"), Decimal("0.226")]
    )
    assert not check.consistent
    assert "BELOW" in check.reading


def test_a_disclosure_above_the_whole_range_indicts_the_model() -> None:
    check = compare_to_disclosure(
        "T", Decimal("0.40"), [Decimal("0.154"), Decimal("0.226")]
    )
    assert not check.consistent
    assert "ABOVE" in check.reading


def test_comparing_against_nothing_is_refused() -> None:
    with pytest.raises(GeometryError, match="nothing modelled"):
        compare_to_disclosure("T", Decimal("0.1"), [])


# --------------------------------------------------------------------------
# The two rules reading the page actually found
# --------------------------------------------------------------------------


def _combine(**kw: object) -> AccountRules:
    base = AccountRules(
        name="combine",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.06"),
        max_drawdown_pct=Decimal("0.03"),
        daily_drawdown_pct=None,
        trailing_drawdown=True,
        min_trading_days=2,
        max_days=2000,
        profit_split=Decimal("0.90"),
        evidence="VENDOR_PUBLISHED",
    )
    return replace(base, **kw)  # type: ignore[arg-type]


def _zero() -> TradeProfile:
    return TradeProfile(
        win_rate=Decimal(1) / Decimal(3),
        reward_risk=Decimal(2),
        risk_pct=Decimal("0.005"),
        trades_per_day=3,
    )


def _passes(rules: AccountRules) -> Decimal:
    run = simulate_challenge(rules, _zero(), paths=PATHS)
    assert run.expired == 0, "day limit binding; this would measure time"
    return run.pass_probability


def test_end_of_day_trailing_is_more_forgiving_than_intraday() -> None:
    """An intraday spike given back before the close ratchets the floor
    under the intraday rule and does not under the published one."""
    assert _passes(_combine(trailing_end_of_day=True)) > _passes(_combine())


def test_locking_the_trail_at_the_start_is_more_forgiving_still() -> None:
    """The larger of the two corrections: once the floor reaches breakeven
    it stops, and the account finally has room above it."""
    eod = _combine(trailing_end_of_day=True)
    locked = _combine(trailing_end_of_day=True, trailing_locks_at_start=True)
    assert _passes(locked) > _passes(eod)


def test_the_corrections_are_ordered_and_material() -> None:
    """Both together are worth several points of pass probability, which is
    the difference between a programme that prices negative and one that
    does not."""
    wrong = _passes(_combine())
    right = _passes(_combine(trailing_end_of_day=True, trailing_locks_at_start=True))
    assert right - wrong > Decimal("0.04")


def test_a_locked_trail_still_cannot_beat_a_static_limit() -> None:
    """Sanity: locking at breakeven is more forgiving than trailing forever
    and still harsher than never trailing at all."""
    locked = _passes(_combine(trailing_end_of_day=True, trailing_locks_at_start=True))
    static = _passes(_combine(trailing_drawdown=False))
    assert locked < static


def test_the_new_rules_are_inert_when_nothing_trails() -> None:
    """A flag that changed a static account would be a silent bug."""
    static = _passes(_combine(trailing_drawdown=False))
    decorated = _passes(
        _combine(
            trailing_drawdown=False,
            trailing_end_of_day=True,
            trailing_locks_at_start=True,
        )
    )
    assert static == decorated
