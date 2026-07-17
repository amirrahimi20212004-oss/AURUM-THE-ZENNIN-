"""`RiskProfile` (`docs/09` §3/§4) — every deterministic risk
threshold, versioned via `registry.parameters`/`parameter_versions`
(ADR-0012), never a code literal duplicating what the registry holds.
A changed threshold is always a new profile `version`, never a mutation
(docs/02 P-06).
"""

from dataclasses import dataclass, replace
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.registry import (
    ensure_parameter,
    get_parameter_value,
    register_parameter_version,
)

RESEARCH_RISK_PROFILE_VERSION = "risk-v1-research-defaults"
"""Honestly-named, unvalidated research profile (`docs/09` §9) — mirrors
`intelligence.CURRENT_REGIME_CONFIG_VERSION`'s naming convention."""

# (parameter_id, display_alias, unit, value_str, description) — docs/09 §4.
_RSK_PARAMETERS: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "FP-0004",
        "RSK-01",
        "ratio",
        "0.0025",
        "Default per-trade risk fraction of riskable equity (PD-12).",
    ),
    (
        "FP-0005",
        "RSK-02",
        "ratio",
        "0.005",
        "Max per-trade risk fraction post-validation (PD-12); reserved, inert in v1.",
    ),
    (
        "FP-0006",
        "RSK-03",
        "ratio",
        "0.0075",
        "Daily loss limit as a fraction of daily_start_equity (PD-12).",
    ),
    (
        "FP-0007",
        "RSK-04",
        "ratio",
        "0.02",
        "Weekly loss limit as a fraction of weekly_start_equity (PD-12).",
    ),
    (
        "FP-0008",
        "RSK-05",
        "count",
        "2",
        "Max full-risk (<=-1R) losses per day before lockout (PD-12).",
    ),
    (
        "FP-0009",
        "RSK-06",
        "count",
        "1",
        "Max simultaneous open positions (PD-12).",
    ),
    (
        "FP-0010",
        "RSK-07",
        "ratio",
        "1.5",
        "Minimum planned reward:risk ratio (PD-12).",
    ),
    (
        "FP-0011",
        "RSK-08",
        "fraction_of_entry_price",
        "0.0005",
        "Minimum stop distance as a fraction of entry price (docs/09 RSK-08).",
    ),
    (
        "FP-0012",
        "RSK-09",
        "fraction_of_entry_price",
        "0.05",
        "Maximum stop distance as a fraction of entry price (docs/09 RSK-09).",
    ),
    (
        "FP-0013",
        "RSK-10",
        "ratio",
        "0.10",
        "Max entry-side cost as a fraction of stop distance (docs/09 RSK-10).",
    ),
    (
        "FP-0014",
        "RSK-11",
        "seconds",
        "300",
        "Max account-state snapshot age (docs/09 RSK-11).",
    ),
    (
        "FP-0015",
        "RSK-12",
        "seconds",
        "300",
        "Max cost-assumptions snapshot age (docs/09 RSK-12).",
    ),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskProfile:
    """`docs/09` §3."""

    version: str
    risk_per_trade_fraction: DecimalValue
    max_risk_per_trade_fraction_post_validation: DecimalValue
    daily_loss_limit_fraction: DecimalValue
    weekly_loss_limit_fraction: DecimalValue
    max_full_risk_losses_per_day: int
    max_simultaneous_positions: int
    min_reward_risk_ratio: DecimalValue
    min_stop_distance_fraction: DecimalValue
    max_stop_distance_fraction: DecimalValue
    max_entry_cost_fraction_of_planned_risk: DecimalValue
    max_account_state_age_seconds: int
    max_cost_data_age_seconds: int
    emergency_halt_active: bool = False

    def __post_init__(self) -> None:
        if not self.version.strip():
            raise ValueError("version must be a non-empty string")
        if self.max_full_risk_losses_per_day < 0:
            raise ValueError("max_full_risk_losses_per_day must be >= 0")
        if self.max_simultaneous_positions < 1:
            raise ValueError("max_simultaneous_positions must be >= 1")
        if self.max_account_state_age_seconds < 0:
            raise ValueError("max_account_state_age_seconds must be >= 0")
        if self.max_cost_data_age_seconds < 0:
            raise ValueError("max_cost_data_age_seconds must be >= 0")

    @property
    def max_total_open_risk_fraction(self) -> DecimalValue:
        """`docs/09` §4: derived, never independently registered."""
        value = self.risk_per_trade_fraction.to_decimal() * Decimal(
            self.max_simultaneous_positions
        )
        return DecimalValue.from_decimal(
            value, scale=self.risk_per_trade_fraction.scale
        )

    @property
    def max_risk_per_strategy_fraction(self) -> DecimalValue:
        return self.max_total_open_risk_fraction

    @property
    def max_risk_per_direction_fraction(self) -> DecimalValue:
        return self.max_total_open_risk_fraction

    @property
    def max_instrument_exposure_fraction(self) -> DecimalValue:
        return self.max_total_open_risk_fraction


def _ensure_rsk_parameters_registered() -> None:
    for parameter_id, display_alias, unit, value_str, description in _RSK_PARAMETERS:
        ensure_parameter(
            parameter_id=parameter_id,
            display_alias=display_alias,
            owner_module="risk",
            description=description,
            unit=unit,
        )
        register_parameter_version(
            parameter_id=parameter_id,
            version="v1",
            value=DecimalValue.from_str(value_str),
            description=description,
        )


def research_risk_profile(
    *, version: str = RESEARCH_RISK_PROFILE_VERSION, emergency_halt_active: bool = False
) -> RiskProfile:
    """`docs/09` §3/§4's reference v1 research profile — registers
    (idempotently) and reads back every RSK-xx value from `registry`,
    never a duplicated code literal."""
    _ensure_rsk_parameters_registered()

    def _value(parameter_id: str) -> DecimalValue:
        return get_parameter_value(parameter_id=parameter_id, version="v1")

    return RiskProfile(
        version=version,
        risk_per_trade_fraction=_value("FP-0004"),
        max_risk_per_trade_fraction_post_validation=_value("FP-0005"),
        daily_loss_limit_fraction=_value("FP-0006"),
        weekly_loss_limit_fraction=_value("FP-0007"),
        max_full_risk_losses_per_day=int(_value("FP-0008").to_decimal()),
        max_simultaneous_positions=int(_value("FP-0009").to_decimal()),
        min_reward_risk_ratio=_value("FP-0010"),
        min_stop_distance_fraction=_value("FP-0011"),
        max_stop_distance_fraction=_value("FP-0012"),
        max_entry_cost_fraction_of_planned_risk=_value("FP-0013"),
        max_account_state_age_seconds=int(_value("FP-0014").to_decimal()),
        max_cost_data_age_seconds=int(_value("FP-0015").to_decimal()),
        emergency_halt_active=emergency_halt_active,
    )


def with_assigned_capital_budget(
    profile: RiskProfile, *, risk_per_trade_fraction: DecimalValue
) -> RiskProfile:
    """`docs/09` §9a, `docs/42` §7 (Milestone 24, ADR-0026): substitutes
    the per-trade risk fraction with a portfolio-assigned capital budget
    (`aurum_core.portfolio.budgeting`, PIE-05) -- every other threshold
    and the sizing arithmetic itself (`risk.sizing`, `risk.evaluator`)
    are completely unchanged. `risk` does not import `portfolio`;
    `portfolio` calls this function with a value it already computed."""
    return replace(profile, risk_per_trade_fraction=risk_per_trade_fraction)
