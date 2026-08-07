"""`risk.venue` (Milestone 67, `docs/09` §11): `VenueProfile` construction
and the `VenueConstraintCheck` Protocol shape. Evaluator *integration*
(the actual veto/approval path) lives in `test_risk_evaluator.py`,
matching this codebase's existing convention (`risk.profile`/`risk.
account`/`risk.decisions` each get their own construction-only test file
plus shared integration coverage in `test_risk_evaluator.py`). Pure, no
database required.
"""

from datetime import UTC, datetime

import pytest

from aurum_core.risk.account import AccountState, PortfolioState
from aurum_core.risk.types import CandidateLike
from aurum_core.risk.venue import VenueProfile

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


class _NeverViolates:
    """Test-only fixture -- not a real venue's rule (docs/09 §11)."""

    def check(
        self,
        candidate: CandidateLike,
        *,
        account_state: AccountState,
        portfolio_state: PortfolioState,
        evaluation_time: datetime,
    ) -> str | None:
        return None


class _AlwaysViolates:
    """Test-only fixture -- not a real venue's rule (docs/09 §11)."""

    def check(
        self,
        candidate: CandidateLike,
        *,
        account_state: AccountState,
        portfolio_state: PortfolioState,
        evaluation_time: datetime,
    ) -> str | None:
        return "TEST_FIXTURE_VIOLATION"


def test_venue_profile_requires_nonempty_id() -> None:
    with pytest.raises(ValueError, match="venue_profile_id"):
        VenueProfile(venue_profile_id="")


def test_venue_profile_rejects_whitespace_only_id() -> None:
    with pytest.raises(ValueError, match="venue_profile_id"):
        VenueProfile(venue_profile_id="   ")


def test_venue_profile_default_constraints_is_empty_tuple() -> None:
    profile = VenueProfile(venue_profile_id="paper-v1")
    assert profile.constraints == ()


def test_venue_profile_accepts_multiple_constraints() -> None:
    profile = VenueProfile(
        venue_profile_id="funded-eval-v1",
        constraints=(_NeverViolates(), _AlwaysViolates()),
    )
    assert len(profile.constraints) == 2


def test_venue_profile_is_frozen() -> None:
    profile = VenueProfile(venue_profile_id="paper-v1")
    with pytest.raises(AttributeError):
        profile.venue_profile_id = "other"  # type: ignore[misc]


def test_constraint_check_shape_matches_candidate_like_signature() -> None:
    """A structural sanity check that the Protocol's own `check(...)`
    signature composes cleanly against real `AccountState`/
    `PortfolioState` construction, not just a mypy-only claim."""
    from aurum_contracts import DecimalValue

    account = AccountState(
        account_id="acct-1",
        account_currency="USD",
        account_balance=DecimalValue.from_str("100000.00"),
        account_equity=DecimalValue.from_str("100000.00"),
        unrealised_pnl=DecimalValue.from_str("0.00"),
        realised_pnl_today=DecimalValue.from_str("0.00"),
        daily_start_equity=DecimalValue.from_str("100000.00"),
        used_margin=DecimalValue.from_str("0.00"),
        leverage=DecimalValue.from_str("20"),
        trading_state="active",
        as_of=_NOW,
    )
    portfolio = PortfolioState(
        as_of=_NOW,
        open_positions=(),
        weekly_start_equity=DecimalValue.from_str("100000.00"),
        weekly_realised_pnl=DecimalValue.from_str("0.00"),
        full_risk_losses_today=0,
    )

    class Candidate:
        strategy_id = "trend-pullback"
        strategy_version = "v1"
        direction = "long"
        entry_price = DecimalValue.from_str("1900.00")
        stop_price = DecimalValue.from_str("1895.00")
        target_price = DecimalValue.from_str("1910.00")
        planned_r_multiple = None  # unused by these fixtures' own check()

    result = _AlwaysViolates().check(
        Candidate(),  # type: ignore[arg-type]
        account_state=account,
        portfolio_state=portfolio,
        evaluation_time=_NOW,
    )
    assert result == "TEST_FIXTURE_VIOLATION"
    assert (
        _NeverViolates().check(
            Candidate(),  # type: ignore[arg-type]
            account_state=account,
            portfolio_state=portfolio,
            evaluation_time=_NOW,
        )
        is None
    )
