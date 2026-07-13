"""Candidate parameter hashing (docs/02 P-05: "a risk-approval record
whose hash covers the candidate's exact parameters; any tampering
invalidates the FK relationship"). Pure functions, no I/O.

Milestone 10 adds content-addressed references for the account/
instrument/cost snapshots a `RiskApproval`/`RiskVeto` was computed
against (`docs/09` Part E) — the same "hash of exactly the inputs that
matter" pattern as `compute_candidate_params_hash`, applied to inputs
that have no other persisted identity (`docs/08` §5: these snapshots
are caller-supplied, never stored as their own table rows).
"""

from decimal import Decimal
from hashlib import sha256
from json import dumps

from aurum_core.risk.account import AccountState, CostAssumptions, InstrumentMetadata
from aurum_core.risk.types import CandidateLike


def compute_candidate_params_hash(candidate: CandidateLike) -> str:
    """Deterministic hash of exactly the parameters that define this
    candidate's risk — same candidate, same hash, every time; a changed
    entry/stop/target (however slight) produces a different hash, which
    is the entire point (P-05: tampering must be detectable)."""
    payload = {
        "strategy_id": candidate.strategy_id,
        "strategy_version": candidate.strategy_version,
        "direction": candidate.direction,
        "entry_price": candidate.entry_price.as_decimal_string(),
        "stop_price": candidate.stop_price.as_decimal_string(),
        "target_price": candidate.target_price.as_decimal_string(),
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _hash_payload(payload: dict[str, object]) -> str:
    return sha256(
        dumps(payload, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def compute_account_state_ref(account_state: AccountState) -> str:
    """`docs/08` §3 / `docs/09` Part E — content-addressed reference for
    an `AccountState` snapshot with no other persisted identity."""
    return _hash_payload(
        {
            "account_id": account_state.account_id,
            "account_currency": account_state.account_currency,
            "account_balance": account_state.account_balance.as_decimal_string(),
            "account_equity": account_state.account_equity.as_decimal_string(),
            "unrealised_pnl": account_state.unrealised_pnl.as_decimal_string(),
            "realised_pnl_today": account_state.realised_pnl_today.as_decimal_string(),
            "daily_start_equity": account_state.daily_start_equity.as_decimal_string(),
            "used_margin": account_state.used_margin.as_decimal_string(),
            "leverage": account_state.leverage.as_decimal_string(),
            "trading_state": account_state.trading_state,
            "as_of": account_state.as_of.isoformat(),
        }
    )


def compute_instrument_metadata_ref(instrument: InstrumentMetadata) -> str:
    """`docs/08` §4 / `docs/09` Part E."""
    return _hash_payload(
        {
            "instrument": instrument.instrument,
            "contract_size": instrument.contract_size.as_decimal_string(),
            "tick_size": instrument.tick_size.as_decimal_string(),
            "min_size": instrument.min_size.as_decimal_string(),
            "max_size": instrument.max_size.as_decimal_string(),
            "size_increment": instrument.size_increment.as_decimal_string(),
            "margin_requirement_rate": instrument.margin_requirement_rate.as_decimal_string(),
        }
    )


def compute_cost_assumptions_ref(cost_assumptions: CostAssumptions) -> str:
    """`docs/08` §6 / `docs/09` Part E."""
    return _hash_payload(
        {
            "spread": cost_assumptions.spread.as_decimal_string(),
            "slippage": cost_assumptions.slippage.as_decimal_string(),
            "commission_flat": (
                cost_assumptions.commission_flat.as_decimal_string()
                if cost_assumptions.commission_flat is not None
                else None
            ),
            "commission_rate": (
                cost_assumptions.commission_rate.as_decimal_string()
                if cost_assumptions.commission_rate is not None
                else None
            ),
            "as_of": cost_assumptions.as_of.isoformat(),
        }
    )


def compute_risk_calculation_fingerprint(
    *,
    candidate_params_hash: str,
    risk_profile_version: str,
    account_state_ref: str,
    instrument_metadata_ref: str,
    cost_assumptions_ref: str,
    cash_risk: Decimal,
    approved_size: Decimal,
) -> str:
    """`docs/09` Part E — binds an approval to *every* input its
    arithmetic actually depended on, not just the candidate. Reproducing
    this hash from a persisted `RiskApproval`'s own fields is the
    replay-safety/auditability check (`docs/09` §8)."""
    return _hash_payload(
        {
            "candidate_params_hash": candidate_params_hash,
            "risk_profile_version": risk_profile_version,
            "account_state_ref": account_state_ref,
            "instrument_metadata_ref": instrument_metadata_ref,
            "cost_assumptions_ref": cost_assumptions_ref,
            "cash_risk": str(cash_risk),
            "approved_size": str(approved_size),
        }
    )
