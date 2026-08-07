"""`risk.DeterministicRiskEvaluator` (`docs/09`) — approvals, every one
of the 22 veto reason codes, and T-PROP-style invariants. Pure, no
database required (the evaluator itself never touches persistence).

Milestone 67 adds execution venue constraint evaluation coverage (`docs/09`
§11) at the bottom of this file — the same fixture builders above, plus
test-only `VenueConstraintCheck` fixtures (never a real venue's rules).
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.risk import reasons
from aurum_core.risk.account import (
    AccountState,
    CostAssumptions,
    InstrumentMetadata,
    OpenExposure,
    PortfolioState,
)
from aurum_core.risk.decisions import RiskApproval, RiskVeto
from aurum_core.risk.evaluator import DeterministicRiskEvaluator
from aurum_core.risk.profile import RiskProfile
from aurum_core.risk.types import CandidateLike
from aurum_core.risk.venue import VenueProfile

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


class _Candidate:
    strategy_id = "trend-pullback"
    strategy_version = "v1"
    direction = "long"
    entry_price = DecimalValue.from_str("1900.00")
    stop_price = DecimalValue.from_str("1895.00")
    target_price = DecimalValue.from_str("1910.00")

    @property
    def planned_r_multiple(self) -> Decimal:
        return Decimal("2")


def _profile(**overrides: object) -> RiskProfile:
    base: dict[str, object] = {
        "version": "test-v1",
        "risk_per_trade_fraction": DecimalValue.from_str("0.0025"),
        "max_risk_per_trade_fraction_post_validation": DecimalValue.from_str("0.005"),
        "daily_loss_limit_fraction": DecimalValue.from_str("0.0075"),
        "weekly_loss_limit_fraction": DecimalValue.from_str("0.02"),
        "max_full_risk_losses_per_day": 2,
        "max_simultaneous_positions": 1,
        "min_reward_risk_ratio": DecimalValue.from_str("1.5"),
        "min_stop_distance_fraction": DecimalValue.from_str("0.0005"),
        "max_stop_distance_fraction": DecimalValue.from_str("0.05"),
        "max_entry_cost_fraction_of_planned_risk": DecimalValue.from_str("0.10"),
        "max_account_state_age_seconds": 300,
        "max_cost_data_age_seconds": 300,
    }
    base.update(overrides)
    return RiskProfile(**base)  # type: ignore[arg-type]


def _instrument(**overrides: object) -> InstrumentMetadata:
    base: dict[str, object] = {
        "instrument": "XAU/USD",
        "contract_size": DecimalValue.from_str("100"),
        "tick_size": DecimalValue.from_str("0.01"),
        "min_size": DecimalValue.from_str("0.01"),
        "max_size": DecimalValue.from_str("50"),
        "size_increment": DecimalValue.from_str("0.01"),
        "margin_requirement_rate": DecimalValue.from_str("0.05"),
    }
    base.update(overrides)
    return InstrumentMetadata(**base)  # type: ignore[arg-type]


def _account(**overrides: object) -> AccountState:
    base: dict[str, object] = {
        "account_id": "acct-1",
        "account_currency": "USD",
        "account_balance": DecimalValue.from_str("100000.00"),
        "account_equity": DecimalValue.from_str("100000.00"),
        "unrealised_pnl": DecimalValue.from_str("0.00"),
        "realised_pnl_today": DecimalValue.from_str("0.00"),
        "daily_start_equity": DecimalValue.from_str("100000.00"),
        "used_margin": DecimalValue.from_str("0.00"),
        "leverage": DecimalValue.from_str("20"),
        "trading_state": "active",
        "as_of": _NOW,
    }
    base.update(overrides)
    return AccountState(**base)  # type: ignore[arg-type]


def _portfolio(**overrides: object) -> PortfolioState:
    base: dict[str, object] = {
        "as_of": _NOW,
        "open_positions": (),
        "weekly_start_equity": DecimalValue.from_str("100000.00"),
        "weekly_realised_pnl": DecimalValue.from_str("0.00"),
        "full_risk_losses_today": 0,
    }
    base.update(overrides)
    return PortfolioState(**base)  # type: ignore[arg-type]


def _cost(**overrides: object) -> CostAssumptions:
    base: dict[str, object] = {
        "spread": DecimalValue.from_str("0.02"),
        "slippage": DecimalValue.from_str("0.01"),
        "as_of": _NOW,
    }
    base.update(overrides)
    return CostAssumptions(**base)  # type: ignore[arg-type]


def _evaluator(**overrides: object) -> DeterministicRiskEvaluator:
    base: dict[str, object] = {
        "risk_profile": _profile(),
        "instrument_metadata": _instrument(),
        "account_state": _account(),
        "portfolio_state": _portfolio(),
        "cost_assumptions": _cost(),
    }
    base.update(overrides)
    return DeterministicRiskEvaluator(**base)  # type: ignore[arg-type]


def _veto_reasons(decision: object) -> tuple[str, ...]:
    assert isinstance(decision, RiskVeto)
    return decision.reason_codes


# --- Approval -----------------------------------------------------------


def test_approves_a_well_formed_candidate_with_exact_sizing() -> None:
    decision = _evaluator().evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskApproval)
    assert decision.approved_size.as_decimal_string() == "0.49"
    assert decision.cash_risk.as_decimal_string() == "250.00"
    assert decision.margin_requirement.as_decimal_string() == "4655.00"
    assert decision.risk_fraction == DecimalValue.from_str("0.0025")
    assert decision.stop_distance.as_decimal_string() == "5.00"
    assert decision.resulting_total_open_risk.as_decimal_string() == "250.00"


def test_approval_is_replay_safe_and_idempotent() -> None:
    evaluator = _evaluator()
    first = evaluator.evaluate(_Candidate(), evaluation_time=_NOW)
    second = evaluator.evaluate(_Candidate(), evaluation_time=_NOW)
    assert first == second


def test_approval_calculation_fingerprint_changes_with_account_balance() -> None:
    evaluator_a = _evaluator()
    evaluator_b = _evaluator(
        account_state=_account(
            account_balance=DecimalValue.from_str("50000.00"),
            account_equity=DecimalValue.from_str("50000.00"),
        )
    )
    a = evaluator_a.evaluate(_Candidate(), evaluation_time=_NOW)
    b = evaluator_b.evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(a, RiskApproval) and isinstance(b, RiskApproval)
    assert a.calculation_fingerprint != b.calculation_fingerprint


# --- Preconditions --------------------------------------------------------


def test_account_state_missing() -> None:
    decision = _evaluator(account_state=None).evaluate(
        _Candidate(), evaluation_time=_NOW
    )
    assert reasons.ACCOUNT_STATE_MISSING in _veto_reasons(decision)


def test_portfolio_state_missing_maps_to_account_state_missing() -> None:
    decision = _evaluator(portfolio_state=None).evaluate(
        _Candidate(), evaluation_time=_NOW
    )
    assert reasons.ACCOUNT_STATE_MISSING in _veto_reasons(decision)


def test_risk_profile_missing() -> None:
    decision = _evaluator(risk_profile=None).evaluate(
        _Candidate(), evaluation_time=_NOW
    )
    assert reasons.RISK_PROFILE_MISSING in _veto_reasons(decision)


def test_cost_assumptions_missing() -> None:
    decision = _evaluator(cost_assumptions=None).evaluate(
        _Candidate(), evaluation_time=_NOW
    )
    assert reasons.COST_DATA_MISSING in _veto_reasons(decision)


def test_account_state_stale() -> None:
    decision = _evaluator(
        account_state=_account(as_of=_NOW - timedelta(minutes=10))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.ACCOUNT_STATE_STALE in _veto_reasons(decision)


def test_data_stale_on_cost_assumptions() -> None:
    decision = _evaluator(
        cost_assumptions=_cost(as_of=_NOW - timedelta(minutes=10))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.DATA_STALE in _veto_reasons(decision)


def test_emergency_halt_short_circuits_every_other_check() -> None:
    decision = _evaluator(risk_profile=_profile(emergency_halt_active=True)).evaluate(
        _Candidate(), evaluation_time=_NOW
    )
    assert _veto_reasons(decision) == (reasons.EMERGENCY_HALT,)


def test_market_closed() -> None:
    decision = _evaluator(market_open=False).evaluate(
        _Candidate(), evaluation_time=_NOW
    )
    assert reasons.MARKET_CLOSED in _veto_reasons(decision)


# --- Structural validity (defence-in-depth) -------------------------------


def test_invalid_entry_price() -> None:
    class Bad(_Candidate):
        entry_price = DecimalValue.from_str("0")

    decision = _evaluator().evaluate(Bad(), evaluation_time=_NOW)
    assert reasons.INVALID_ENTRY in _veto_reasons(decision)


def test_invalid_stop_price() -> None:
    class Bad(_Candidate):
        stop_price = DecimalValue.from_str("-1")

    decision = _evaluator().evaluate(Bad(), evaluation_time=_NOW)
    assert reasons.INVALID_STOP in _veto_reasons(decision)


def test_invalid_target_price() -> None:
    class Bad(_Candidate):
        target_price = DecimalValue.from_str("0")

    decision = _evaluator().evaluate(Bad(), evaluation_time=_NOW)
    assert reasons.INVALID_TARGET in _veto_reasons(decision)


def test_invalid_geometry_reports_invalid_stop() -> None:
    class Bad(_Candidate):
        # target below entry for a "long" candidate -- structurally
        # impossible via SetupCandidate but reachable through the
        # CandidateLike Protocol directly (defence-in-depth).
        target_price = DecimalValue.from_str("1890.00")

    decision = _evaluator().evaluate(Bad(), evaluation_time=_NOW)
    assert reasons.INVALID_STOP in _veto_reasons(decision)


# --- Stop distance / reward:risk / cost -----------------------------------


def test_stop_distance_too_small_short_circuits_before_sizing() -> None:
    class Bad(_Candidate):
        stop_price = DecimalValue.from_str("1899.99")
        target_price = DecimalValue.from_str("1900.02")

    decision = _evaluator().evaluate(Bad(), evaluation_time=_NOW)
    assert reasons.STOP_DISTANCE_TOO_SMALL in _veto_reasons(decision)


def test_stop_distance_too_large() -> None:
    class Bad(_Candidate):
        stop_price = DecimalValue.from_str("1700.00")
        target_price = DecimalValue.from_str("2200.00")

    decision = _evaluator().evaluate(Bad(), evaluation_time=_NOW)
    assert reasons.STOP_DISTANCE_TOO_LARGE in _veto_reasons(decision)


def test_reward_risk_too_low() -> None:
    class Bad(_Candidate):
        target_price = DecimalValue.from_str("1901.00")

        @property
        def planned_r_multiple(self) -> Decimal:
            return Decimal("0.2")

    decision = _evaluator().evaluate(Bad(), evaluation_time=_NOW)
    assert reasons.REWARD_RISK_TOO_LOW in _veto_reasons(decision)


def test_spread_too_wide() -> None:
    decision = _evaluator(
        cost_assumptions=_cost(spread=DecimalValue.from_str("1.00"))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.SPREAD_TOO_WIDE in _veto_reasons(decision)


def test_cost_data_missing_when_flat_commission_exceeds_cash_risk() -> None:
    decision = _evaluator(
        cost_assumptions=_cost(commission_flat=DecimalValue.from_str("10000"))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.COST_DATA_MISSING in _veto_reasons(decision)


# --- Sizing / margin -------------------------------------------------------


def test_size_below_minimum() -> None:
    decision = _evaluator(
        account_state=_account(
            account_balance=DecimalValue.from_str("10.00"),
            account_equity=DecimalValue.from_str("10.00"),
            daily_start_equity=DecimalValue.from_str("10.00"),
        )
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.SIZE_BELOW_MINIMUM in _veto_reasons(decision)


def test_size_above_maximum() -> None:
    decision = _evaluator(
        account_state=_account(
            account_balance=DecimalValue.from_str("100000000.00"),
            account_equity=DecimalValue.from_str("100000000.00"),
            daily_start_equity=DecimalValue.from_str("100000000.00"),
        )
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.SIZE_ABOVE_MAXIMUM in _veto_reasons(decision)


def test_insufficient_margin() -> None:
    decision = _evaluator(
        account_state=_account(used_margin=DecimalValue.from_str("99999.00"))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.INSUFFICIENT_MARGIN in _veto_reasons(decision)


# --- Portfolio-level limits -------------------------------------------------


def test_position_limit() -> None:
    existing = OpenExposure(
        strategy_id="other-strategy",
        direction="short",
        instrument="XAU/USD",
        approved_cash_risk=DecimalValue.from_str("1.00"),
        opened_at=_NOW,
    )
    decision = _evaluator(
        portfolio_state=_portfolio(open_positions=(existing,))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.POSITION_LIMIT in _veto_reasons(decision)


def test_duplicate_exposure() -> None:
    existing = OpenExposure(
        strategy_id=_Candidate.strategy_id,
        direction="long",
        instrument="XAU/USD",
        approved_cash_risk=DecimalValue.from_str("1.00"),
        opened_at=_NOW,
    )
    decision = _evaluator(
        portfolio_state=_portfolio(open_positions=(existing,))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.DUPLICATE_EXPOSURE in _veto_reasons(decision)


def test_total_open_risk_limit_without_tripping_position_limit() -> None:
    existing = OpenExposure(
        strategy_id="other-strategy",
        direction="short",
        instrument="XAU/USD",
        approved_cash_risk=DecimalValue.from_str("800.00"),
        opened_at=_NOW,
    )
    decision = _evaluator(
        risk_profile=_profile(max_simultaneous_positions=4),
        portfolio_state=_portfolio(open_positions=(existing,)),
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    found = _veto_reasons(decision)
    assert reasons.TOTAL_OPEN_RISK_LIMIT in found
    assert reasons.POSITION_LIMIT not in found


def test_strategy_risk_limit_fires_for_same_strategy_opposite_direction() -> None:
    existing = OpenExposure(
        strategy_id=_Candidate.strategy_id,
        direction="short",
        instrument="XAU/USD",
        approved_cash_risk=DecimalValue.from_str("800.00"),
        opened_at=_NOW,
    )
    decision = _evaluator(
        risk_profile=_profile(max_simultaneous_positions=4),
        portfolio_state=_portfolio(open_positions=(existing,)),
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    found = _veto_reasons(decision)
    assert reasons.STRATEGY_RISK_LIMIT in found
    assert reasons.DIRECTIONAL_RISK_LIMIT not in found


def test_directional_risk_limit_fires_for_same_direction_different_strategy() -> None:
    existing = OpenExposure(
        strategy_id="other-strategy",
        direction="long",
        instrument="XAU/USD",
        approved_cash_risk=DecimalValue.from_str("800.00"),
        opened_at=_NOW,
    )
    decision = _evaluator(
        risk_profile=_profile(max_simultaneous_positions=4),
        portfolio_state=_portfolio(open_positions=(existing,)),
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    found = _veto_reasons(decision)
    assert reasons.DIRECTIONAL_RISK_LIMIT in found
    assert reasons.STRATEGY_RISK_LIMIT not in found


# --- Daily/weekly loss + loss-streak circuit breaker (all share DAILY_LOSS_LIMIT) --


def test_daily_loss_limit_from_realised_pnl_today() -> None:
    decision = _evaluator(
        account_state=_account(realised_pnl_today=DecimalValue.from_str("-800.00"))
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.DAILY_LOSS_LIMIT in _veto_reasons(decision)
    assert isinstance(decision, RiskVeto)
    assert decision.daily_loss_limit_detail == (reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY,)


def test_daily_loss_limit_from_weekly_realised_pnl() -> None:
    decision = _evaluator(
        portfolio_state=_portfolio(
            weekly_realised_pnl=DecimalValue.from_str("-2100.00")
        )
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.DAILY_LOSS_LIMIT in _veto_reasons(decision)
    assert isinstance(decision, RiskVeto)
    assert decision.daily_loss_limit_detail == (reasons.DAILY_LOSS_LIMIT_DETAIL_WEEKLY,)


def test_daily_loss_limit_from_full_risk_loss_streak() -> None:
    decision = _evaluator(
        portfolio_state=_portfolio(full_risk_losses_today=2)
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert reasons.DAILY_LOSS_LIMIT in _veto_reasons(decision)
    assert isinstance(decision, RiskVeto)
    assert decision.daily_loss_limit_detail == (
        reasons.DAILY_LOSS_LIMIT_DETAIL_LOSS_STREAK,
    )


def test_daily_loss_limit_detail_lists_every_sub_condition_that_fired_at_once() -> None:
    """Milestone 15 Part D: the top-level code alone cannot distinguish
    daily-vs-weekly-vs-streak, especially when more than one condition
    is breached simultaneously — `daily_loss_limit_detail` must name all
    of them, in the fixed daily/weekly/streak check order."""
    decision = _evaluator(
        account_state=_account(realised_pnl_today=DecimalValue.from_str("-800.00")),
        portfolio_state=_portfolio(
            weekly_realised_pnl=DecimalValue.from_str("-2100.00"),
            full_risk_losses_today=2,
        ),
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskVeto)
    assert decision.reason_codes.count(reasons.DAILY_LOSS_LIMIT) == 1
    assert decision.daily_loss_limit_detail == (
        reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY,
        reasons.DAILY_LOSS_LIMIT_DETAIL_WEEKLY,
        reasons.DAILY_LOSS_LIMIT_DETAIL_LOSS_STREAK,
    )


def test_daily_loss_limit_detail_is_none_when_daily_loss_limit_does_not_fire() -> None:
    decision = _evaluator(market_open=False).evaluate(
        _Candidate(), evaluation_time=_NOW
    )
    assert isinstance(decision, RiskVeto)
    assert reasons.DAILY_LOSS_LIMIT not in decision.reason_codes
    assert decision.daily_loss_limit_detail is None


# --- T-PROP-style invariants ------------------------------------------------


def test_never_approves_with_any_single_precondition_missing() -> None:
    """No combination of a missing optional input ever produces an
    approval -- fail-closed is total, not incidental."""
    for overrides in (
        {"account_state": None},
        {"portfolio_state": None},
        {"risk_profile": None},
        {"cost_assumptions": None},
        {"market_open": False},
    ):
        decision = _evaluator(**overrides).evaluate(_Candidate(), evaluation_time=_NOW)
        assert isinstance(decision, RiskVeto), overrides


def test_approved_worst_case_loss_never_exceeds_cash_risk_across_many_inputs() -> None:
    """Rounding/cost-awareness never lets the worst-case stop-out loss
    exceed the cash risk the profile actually approved (docs/09 §5:
    "rounding always favours the account")."""
    entry_stop_pairs = [
        (Decimal("1900.00"), Decimal("1895.00")),
        (Decimal("1900.00"), Decimal("1880.00")),
        (Decimal("1950.50"), Decimal("1945.25")),
        (Decimal("1000.00"), Decimal("990.00")),
    ]
    spreads = [Decimal("0.00"), Decimal("0.05"), Decimal("0.50")]
    balances = [Decimal("1000.00"), Decimal("25000.00"), Decimal("250000.00")]

    for entry, stop in entry_stop_pairs:
        for spread in spreads:
            for balance in balances:

                class Candidate(_Candidate):
                    entry_price = DecimalValue.from_decimal(entry, scale=2)
                    stop_price = DecimalValue.from_decimal(stop, scale=2)
                    target_price = DecimalValue.from_decimal(
                        entry + 2 * abs(entry - stop), scale=2
                    )

                evaluator = _evaluator(
                    account_state=_account(
                        account_balance=DecimalValue.from_decimal(balance, scale=2),
                        account_equity=DecimalValue.from_decimal(balance, scale=2),
                        daily_start_equity=DecimalValue.from_decimal(balance, scale=2),
                    ),
                    cost_assumptions=_cost(
                        spread=DecimalValue.from_decimal(spread, scale=2)
                    ),
                )
                decision = evaluator.evaluate(Candidate(), evaluation_time=_NOW)
                if not isinstance(decision, RiskApproval):
                    continue
                worst_case_loss = (
                    decision.approved_size.to_decimal()
                    * Decimal("100")
                    * (abs(entry - stop) + spread + 2 * Decimal("0.01"))
                )
                assert worst_case_loss <= decision.cash_risk.to_decimal(), (
                    entry,
                    stop,
                    spread,
                    balance,
                )


def test_reason_codes_are_always_drawn_from_the_closed_set() -> None:
    scenarios: list[dict[str, object]] = [
        {},
        {"account_state": None},
        {"risk_profile": _profile(emergency_halt_active=True)},
        {"market_open": False},
        {"cost_assumptions": _cost(spread=DecimalValue.from_str("1.00"))},
    ]
    for overrides in scenarios:
        decision = _evaluator(**overrides).evaluate(_Candidate(), evaluation_time=_NOW)
        if isinstance(decision, RiskVeto):
            assert set(decision.reason_codes) <= reasons.ALL_VETO_REASON_CODES


# --- Milestone 67: execution venue constraint evaluation (docs/09 §11) ----


class _NeverViolates:
    """Test-only fixture -- never a real venue's rule (docs/09 §11)."""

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
    """Test-only fixture -- never a real venue's rule (docs/09 §11)."""

    def __init__(self, code: str = "TEST_FIXTURE_VIOLATION") -> None:
        self._code = code

    def check(
        self,
        candidate: CandidateLike,
        *,
        account_state: AccountState,
        portfolio_state: PortfolioState,
        evaluation_time: datetime,
    ) -> str | None:
        return self._code


class _RecordsInputs:
    """Test-only fixture proving the evaluator passes through the real
    account/portfolio state, not a stale or substitute copy."""

    def __init__(self) -> None:
        self.seen: list[tuple[AccountState, PortfolioState, datetime]] = []

    def check(
        self,
        candidate: CandidateLike,
        *,
        account_state: AccountState,
        portfolio_state: PortfolioState,
        evaluation_time: datetime,
    ) -> str | None:
        self.seen.append((account_state, portfolio_state, evaluation_time))
        return None


def test_no_venue_profile_is_identical_to_pre_milestone_67_behaviour() -> None:
    """The explicit invariant every one of this file's other 35+ tests
    already exercises implicitly by never passing `venue_profile` at
    all: omitting it must behave exactly as if this milestone's feature
    did not exist."""
    with_default = _evaluator()
    explicit_none = _evaluator(venue_profile=None)
    a = with_default.evaluate(_Candidate(), evaluation_time=_NOW)
    b = explicit_none.evaluate(_Candidate(), evaluation_time=_NOW)
    assert a == b
    assert isinstance(a, RiskApproval)
    assert a.venue_profile_id is None


def test_venue_profile_with_no_constraints_approves_and_records_profile_id() -> None:
    decision = _evaluator(
        venue_profile=VenueProfile(venue_profile_id="paper-v1")
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskApproval)
    assert decision.venue_profile_id == "paper-v1"


def test_venue_constraint_violation_vetoes_with_new_code_and_detail() -> None:
    decision = _evaluator(
        venue_profile=VenueProfile(
            venue_profile_id="funded-eval-v1",
            constraints=(_AlwaysViolates("TRAILING_DRAWDOWN_BREACH"),),
        )
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskVeto)
    assert decision.reason_codes == (reasons.VENUE_CONSTRAINT_VIOLATION,)
    assert decision.venue_constraint_violation_detail == ("TRAILING_DRAWDOWN_BREACH",)
    assert decision.venue_profile_id == "funded-eval-v1"


def test_multiple_venue_constraints_all_fire_and_are_recorded() -> None:
    decision = _evaluator(
        venue_profile=VenueProfile(
            venue_profile_id="funded-eval-v1",
            constraints=(
                _AlwaysViolates("CONSISTENCY_RULE_BREACH"),
                _NeverViolates(),
                _AlwaysViolates("SCALING_PLAN_VIOLATION"),
            ),
        )
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskVeto)
    assert decision.reason_codes == (reasons.VENUE_CONSTRAINT_VIOLATION,)
    assert decision.venue_constraint_violation_detail == (
        "CONSISTENCY_RULE_BREACH",
        "SCALING_PLAN_VIOLATION",
    )


def test_bad_signal_never_reaches_venue_constraint_stage() -> None:
    """Adversarial: a candidate that fails an RSK-01..12 check (here,
    reward:risk too low) must be reported via the *existing*,
    unchanged mechanism, never masked by a venue constraint that would
    also have objected -- proving strict stage ordering (docs/09 §11.2:
    "Signal Quality / Risk Evaluation" always run before "Execution
    Venue Constraint Evaluation")."""

    class BadRewardRisk(_Candidate):
        # planned_r_multiple is an independently-supplied CandidateLike
        # field (docs/09 §5.2 reads it directly), never derived by the
        # evaluator from entry/stop/target -- override it directly.
        @property
        def planned_r_multiple(self) -> Decimal:
            return Decimal("1.0")  # < RSK-07's 1.5 minimum

    decision = _evaluator(
        venue_profile=VenueProfile(
            venue_profile_id="funded-eval-v1",
            constraints=(_AlwaysViolates(),),
        )
    ).evaluate(BadRewardRisk(), evaluation_time=_NOW)
    assert isinstance(decision, RiskVeto)
    assert reasons.REWARD_RISK_TOO_LOW in decision.reason_codes
    assert reasons.VENUE_CONSTRAINT_VIOLATION not in decision.reason_codes
    assert decision.venue_constraint_violation_detail is None
    # venue_profile_id is also None here: the venue stage never ran at
    # all, so there is nothing to attribute the (non-)decision to.
    assert decision.venue_profile_id is None


def test_bad_account_state_never_reaches_venue_constraint_stage() -> None:
    """Same invariant, for a Risk Evaluation (not Signal Quality)
    failure: a daily-loss-limit breach must short-circuit before the
    venue stage too."""
    decision = _evaluator(
        account_state=_account(realised_pnl_today=DecimalValue.from_str("-1000.00")),
        venue_profile=VenueProfile(
            venue_profile_id="funded-eval-v1",
            constraints=(_AlwaysViolates(),),
        ),
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskVeto)
    assert reasons.DAILY_LOSS_LIMIT in decision.reason_codes
    assert reasons.VENUE_CONSTRAINT_VIOLATION not in decision.reason_codes


def test_venue_constraint_check_receives_the_real_account_and_portfolio_state() -> None:
    recorder = _RecordsInputs()
    account = _account(account_id="acct-recorder-check")
    portfolio = _portfolio(full_risk_losses_today=1)
    _evaluator(
        account_state=account,
        portfolio_state=portfolio,
        venue_profile=VenueProfile(venue_profile_id="v1", constraints=(recorder,)),
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert len(recorder.seen) == 1
    seen_account, seen_portfolio, seen_time = recorder.seen[0]
    assert seen_account == account
    assert seen_portfolio == portfolio
    assert seen_time == _NOW


def test_venue_evaluation_is_deterministic() -> None:
    evaluator = _evaluator(
        venue_profile=VenueProfile(
            venue_profile_id="funded-eval-v1",
            constraints=(_AlwaysViolates("TRAILING_DRAWDOWN_BREACH"),),
        )
    )
    first = evaluator.evaluate(_Candidate(), evaluation_time=_NOW)
    second = evaluator.evaluate(_Candidate(), evaluation_time=_NOW)
    assert first == second


def test_venue_constraint_violation_reason_code_is_in_closed_set() -> None:
    decision = _evaluator(
        venue_profile=VenueProfile(
            venue_profile_id="v1", constraints=(_AlwaysViolates(),)
        )
    ).evaluate(_Candidate(), evaluation_time=_NOW)
    assert isinstance(decision, RiskVeto)
    assert set(decision.reason_codes) <= reasons.ALL_VETO_REASON_CODES


def test_venue_profile_never_fires_across_a_grid_of_account_and_profile_inputs() -> (
    None
):
    """Profile-based regression sweep: a `VenueProfile` with only a
    never-violating check must never change the underlying risk decision
    across a grid of otherwise-varied account/profile inputs -- proving
    the additive stage really is inert when nothing objects, not merely
    for the one fixture scenario every other test above uses."""
    balances = [Decimal("1000.00"), Decimal("50000.00"), Decimal("250000.00")]
    risk_fractions = [
        DecimalValue.from_str("0.0025"),
        DecimalValue.from_str("0.01"),
    ]
    for balance in balances:
        for fraction in risk_fractions:
            plain = _evaluator(
                account_state=_account(
                    account_balance=DecimalValue.from_decimal(balance, scale=2),
                    account_equity=DecimalValue.from_decimal(balance, scale=2),
                    daily_start_equity=DecimalValue.from_decimal(balance, scale=2),
                ),
                risk_profile=_profile(risk_per_trade_fraction=fraction),
            )
            with_inert_venue = _evaluator(
                account_state=_account(
                    account_balance=DecimalValue.from_decimal(balance, scale=2),
                    account_equity=DecimalValue.from_decimal(balance, scale=2),
                    daily_start_equity=DecimalValue.from_decimal(balance, scale=2),
                ),
                risk_profile=_profile(risk_per_trade_fraction=fraction),
                venue_profile=VenueProfile(
                    venue_profile_id="inert-v1", constraints=(_NeverViolates(),)
                ),
            )
            a = plain.evaluate(_Candidate(), evaluation_time=_NOW)
            b = with_inert_venue.evaluate(_Candidate(), evaluation_time=_NOW)
            assert type(a) is type(b)
            if isinstance(a, RiskApproval):
                assert isinstance(b, RiskApproval)
                assert a.approved_size == b.approved_size
                assert a.cash_risk == b.cash_risk
            else:
                assert isinstance(b, RiskVeto)
                assert a.reason_codes == b.reason_codes
