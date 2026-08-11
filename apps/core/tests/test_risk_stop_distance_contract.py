"""Stop-distance arithmetic contract (claim A1).

The §20 RSK-08/RSK-09 conformance measurement rests entirely on two
lines of production code (`risk/evaluator.py`):

    distance          = compute_stop_distance(entry_price=..., stop_price=...)
    distance_fraction = distance / entry

This file pins that contract by exercising the **real** implementations —
`risk.sizing.stop_distance` and `risk.DeterministicRiskEvaluator` — never
a restatement of the formula. A test that recomputed the arithmetic
itself would pass even if production changed underneath it, which is
precisely the failure mode §20's evidence needs protection from.

The evaluator touches no persistence (its own module docstring: every
input is injected), so this file is pure — no database, no corpus.
Fixture builders mirror `test_risk_evaluator.py`'s established shape.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.risk import reasons
from aurum_core.risk.account import (
    AccountState,
    CostAssumptions,
    InstrumentMetadata,
    PortfolioState,
)
from aurum_core.risk.evaluator import DeterministicRiskEvaluator
from aurum_core.risk.profile import RiskProfile
from aurum_core.risk.sizing import stop_distance
from aurum_core.risk.types import CandidateLike

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)

# docs/09 RSK-08 / RSK-09, as the §20 measurement used them.
_RSK_08 = DecimalValue.from_str("0.0005")
_RSK_09 = DecimalValue.from_str("0.05")


class _Candidate:
    """Minimal `CandidateLike`. `planned_r_multiple` mirrors the real
    `SetupCandidate` property (`strategies/framework/outputs.py`):
    derived from prices, never separately supplied."""

    def __init__(self, *, direction: str, entry: str, stop: str, target: str) -> None:
        self.strategy_id = "trend_pullback"
        self.strategy_version = "0.1.0-research"
        self.direction = direction
        self.entry_price = DecimalValue.from_str(entry)
        self.stop_price = DecimalValue.from_str(stop)
        self.target_price = DecimalValue.from_str(target)

    @property
    def planned_r_multiple(self) -> Decimal:
        entry = self.entry_price.to_decimal()
        stop = self.stop_price.to_decimal()
        target = self.target_price.to_decimal()
        return abs(target - entry) / abs(entry - stop)


def _evaluator() -> DeterministicRiskEvaluator:
    return DeterministicRiskEvaluator(
        risk_profile=RiskProfile(
            version="stop-distance-contract-v1",
            risk_per_trade_fraction=DecimalValue.from_str("0.0025"),
            max_risk_per_trade_fraction_post_validation=DecimalValue.from_str("0.005"),
            daily_loss_limit_fraction=DecimalValue.from_str("0.0075"),
            weekly_loss_limit_fraction=DecimalValue.from_str("0.02"),
            max_full_risk_losses_per_day=2,
            max_simultaneous_positions=1,
            min_reward_risk_ratio=DecimalValue.from_str("1.5"),
            min_stop_distance_fraction=_RSK_08,
            max_stop_distance_fraction=_RSK_09,
            max_entry_cost_fraction_of_planned_risk=DecimalValue.from_str("0.10"),
            max_account_state_age_seconds=300,
            max_cost_data_age_seconds=300,
        ),
        instrument_metadata=InstrumentMetadata(
            instrument="XAU/USD",
            contract_size=DecimalValue.from_str("100"),
            tick_size=DecimalValue.from_str("0.01"),
            min_size=DecimalValue.from_str("0.01"),
            max_size=DecimalValue.from_str("50"),
            size_increment=DecimalValue.from_str("0.01"),
            margin_requirement_rate=DecimalValue.from_str("0.05"),
        ),
        account_state=AccountState(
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
        ),
        portfolio_state=PortfolioState(
            as_of=_NOW,
            open_positions=(),
            weekly_start_equity=DecimalValue.from_str("100000.00"),
            weekly_realised_pnl=DecimalValue.from_str("0.00"),
            full_risk_losses_today=0,
        ),
        cost_assumptions=CostAssumptions(
            spread=DecimalValue.from_str("0.02"),
            slippage=DecimalValue.from_str("0.01"),
            as_of=_NOW,
        ),
    )


def _codes(candidate: CandidateLike) -> tuple[str, ...]:
    """Reason codes from a real evaluation. Membership is asserted rather
    than approve/veto overall, so an unrelated veto can never make a
    stop-distance assertion pass or fail for the wrong reason."""
    decision = _evaluator().evaluate(candidate, evaluation_time=_NOW)
    return tuple(getattr(decision, "reason_codes", ()))


# --- numerator: risk.sizing.stop_distance ----------------------------------


def test_stop_distance_is_the_absolute_difference_long_and_short() -> None:
    """The production numerator, exercised directly, both directions."""
    assert stop_distance(
        entry_price=Decimal("1900.00"), stop_price=Decimal("1895.00")
    ) == Decimal("5.00")
    assert stop_distance(
        entry_price=Decimal("1900.00"), stop_price=Decimal("1905.00")
    ) == Decimal("5.00")


def test_stop_distance_is_symmetric_in_its_arguments() -> None:
    """Characterisation: fails the moment `abs()` is dropped.

    Symmetry is exactly the property `abs()` provides. Without it a short
    candidate (stop above entry) would yield a negative distance, which
    is below RSK-08 for every price and would veto every short — the
    §20 measurement's 220 shorts would all have failed.
    """
    a, b = Decimal("1900.00"), Decimal("1895.00")
    assert stop_distance(entry_price=a, stop_price=b) == stop_distance(
        entry_price=b, stop_price=a
    )
    assert stop_distance(entry_price=a, stop_price=b) > 0


# --- denominator + boundary semantics, via the real evaluator ---------------


def test_denominator_is_entry_price_not_stop_price() -> None:
    """Characterisation of the divisor, using a case where the two
    choices disagree.

    entry=2000, stop=1900, distance=100.
        100 / 2000 (entry) = 0.0500   -> exactly RSK-09, NOT greater, no veto
        100 / 1900 (stop)  = 0.0526   -> greater than RSK-09, veto

    So an evaluator dividing by `stop_price` flags STOP_DISTANCE_TOO_LARGE
    here and one dividing by `entry_price` does not. Asserting the absence
    of that code pins the denominator.
    """
    codes = _codes(
        _Candidate(direction="long", entry="2000.00", stop="1900.00", target="2150.00")
    )
    assert reasons.STOP_DISTANCE_TOO_LARGE not in codes, (
        "STOP_DISTANCE_TOO_LARGE fired at distance_fraction = 100/2000 = 0.0500. "
        "That is exactly RSK-09 and the comparison is strict (>), so this "
        "indicates the denominator is no longer entry_price (100/1900 = 0.0526 "
        "would veto) or that the boundary comparison became non-strict."
    )


def test_rsk09_boundary_is_strict_greater_than() -> None:
    """Exactly at the ceiling is conformant; a hair above is not."""
    at_ceiling = _codes(
        _Candidate(direction="long", entry="2000.00", stop="1900.00", target="2150.00")
    )
    assert reasons.STOP_DISTANCE_TOO_LARGE not in at_ceiling

    above_ceiling = _codes(
        _Candidate(direction="long", entry="2000.00", stop="1899.00", target="2160.00")
    )
    assert reasons.STOP_DISTANCE_TOO_LARGE in above_ceiling, (
        "distance_fraction = 101/2000 = 0.0505 exceeds RSK-09 (0.05) and must "
        "veto. If this passes, the ceiling check has been weakened."
    )


def test_rsk08_boundary_is_strict_less_than() -> None:
    """Exactly at the floor is conformant; a hair below is not.

    The §20 measurement's closest approach was 5.924 bp against this
    5.0 bp floor, so this boundary is the one its result sits nearest to.
    """
    at_floor = _codes(
        _Candidate(direction="long", entry="2000.00", stop="1999.00", target="2001.60")
    )
    assert reasons.STOP_DISTANCE_TOO_SMALL not in at_floor, (
        "distance_fraction = 1/2000 = 0.0005 is exactly RSK-08 and the "
        "comparison is strict (<), so it must not veto."
    )

    below_floor = _codes(
        _Candidate(direction="long", entry="2000.00", stop="1999.50", target="2000.80")
    )
    assert reasons.STOP_DISTANCE_TOO_SMALL in below_floor, (
        "distance_fraction = 0.5/2000 = 0.00025 is below RSK-08 (0.0005) and "
        "must veto. If this passes, the floor check has been weakened."
    )


def test_short_candidates_use_identical_arithmetic() -> None:
    """A short (stop above entry) with the same absolute distance must be
    classified identically to the long — the §20 population was 363 long
    and 220 short, and both were measured with one formula."""
    long_codes = _codes(
        _Candidate(direction="long", entry="2000.00", stop="1999.00", target="2001.60")
    )
    short_codes = _codes(
        _Candidate(direction="short", entry="2000.00", stop="2001.00", target="1998.40")
    )
    for code in (reasons.STOP_DISTANCE_TOO_SMALL, reasons.STOP_DISTANCE_TOO_LARGE):
        assert (code in long_codes) == (code in short_codes), (
            f"{code} differs between a long and a short candidate with "
            f"identical |entry - stop|. Stop-distance arithmetic must be "
            f"direction-independent."
        )
