"""`risk.identity`'s Milestone 10 additions — content-addressed
references and the calculation fingerprint (`docs/09` Part E). Pure, no
database required.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.risk.account import AccountState, CostAssumptions, InstrumentMetadata
from aurum_core.risk.identity import (
    compute_account_state_ref,
    compute_cost_assumptions_ref,
    compute_instrument_metadata_ref,
    compute_risk_calculation_fingerprint,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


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


def _cost(**overrides: object) -> CostAssumptions:
    base: dict[str, object] = {
        "spread": DecimalValue.from_str("0.02"),
        "slippage": DecimalValue.from_str("0.01"),
        "as_of": _NOW,
    }
    base.update(overrides)
    return CostAssumptions(**base)  # type: ignore[arg-type]


def test_account_state_ref_is_deterministic() -> None:
    a = compute_account_state_ref(_account())
    b = compute_account_state_ref(_account())
    assert a == b


def test_account_state_ref_changes_with_any_field() -> None:
    base = compute_account_state_ref(_account())
    assert base != compute_account_state_ref(
        _account(account_balance=DecimalValue.from_str("100000.01"))
    )
    assert base != compute_account_state_ref(_account(trading_state="restricted"))
    assert base != compute_account_state_ref(_account(as_of=_NOW.replace(minute=1)))


def test_instrument_metadata_ref_is_deterministic_and_sensitive() -> None:
    base = compute_instrument_metadata_ref(_instrument())
    assert base == compute_instrument_metadata_ref(_instrument())
    assert base != compute_instrument_metadata_ref(
        _instrument(margin_requirement_rate=DecimalValue.from_str("0.10"))
    )


def test_cost_assumptions_ref_is_deterministic_and_sensitive() -> None:
    base = compute_cost_assumptions_ref(_cost())
    assert base == compute_cost_assumptions_ref(_cost())
    assert base != compute_cost_assumptions_ref(
        _cost(spread=DecimalValue.from_str("0.03"))
    )
    assert base != compute_cost_assumptions_ref(
        _cost(commission_flat=DecimalValue.from_str("1"))
    )


def test_calculation_fingerprint_is_deterministic_and_binds_every_input() -> None:
    kwargs = {
        "candidate_params_hash": "hash-a",
        "risk_profile_version": "v1",
        "account_state_ref": "acct-ref",
        "instrument_metadata_ref": "instr-ref",
        "cost_assumptions_ref": "cost-ref",
        "cash_risk": Decimal("250.00"),
        "approved_size": Decimal("0.49"),
    }
    first = compute_risk_calculation_fingerprint(**kwargs)  # type: ignore[arg-type]
    second = compute_risk_calculation_fingerprint(**kwargs)  # type: ignore[arg-type]
    assert first == second

    for changed_key, changed_value in (
        ("candidate_params_hash", "hash-b"),
        ("risk_profile_version", "v2"),
        ("account_state_ref", "other-ref"),
        ("instrument_metadata_ref", "other-ref"),
        ("cost_assumptions_ref", "other-ref"),
        ("cash_risk", Decimal("251.00")),
        ("approved_size", Decimal("0.50")),
    ):
        mutated = dict(kwargs)
        mutated[changed_key] = changed_value
        assert compute_risk_calculation_fingerprint(**mutated) != first  # type: ignore[arg-type]
