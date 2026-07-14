"""`risk.DeterministicRiskEvaluator` (`docs/09`) — approvals, every one
of the 22 veto reason codes, and T-PROP-style invariants. Pure, no
database required (the evaluator itself never touches persistence).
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
