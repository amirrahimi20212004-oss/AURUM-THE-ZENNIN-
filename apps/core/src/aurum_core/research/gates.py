"""`ValidationGates` (`docs/27` §4/§7) — every deterministic numeric
gate `research.validation`'s stage functions can consult, versioned via
`registry.parameters`/`parameter_versions` (ADR-0012), never a code
literal duplicating what the registry holds. Mirrors `risk.profile.RiskProfile`'s
identical pattern from Milestone 10.
"""

from dataclasses import dataclass

from aurum_contracts import DecimalValue

from aurum_core.registry import (
    ensure_parameter,
    get_parameter_value,
    register_parameter_version,
)

RESEARCH_VALIDATION_GATES_VERSION = "gates-v1-research-defaults"
"""Honestly-named, unvalidated research gate set (`docs/27` §9) —
mirrors `risk.RESEARCH_RISK_PROFILE_VERSION`'s naming convention."""

# (parameter_id, display_alias, unit, value_str, description) — docs/27 §4.
_VG_PARAMETERS: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "FP-0016",
        "VG-01",
        "count",
        "100",
        "Minimum closed in-sample trades before a verdict beyond insufficient_evidence (docs/15 §6).",
    ),
    (
        "FP-0017",
        "VG-02",
        "count",
        "40",
        "Minimum closed out-of-sample trades before a verdict beyond insufficient_evidence (docs/15 §6).",
    ),
    (
        "FP-0018",
        "VG-03",
        "ratio",
        "0.5",
        "Walk-forward efficiency floor: OOS-window avg_r / IS-window avg_r (docs/27 VG-03).",
    ),
    (
        "FP-0019",
        "VG-04",
        "count",
        "3",
        "Minimum walk-forward windows for a temporal-stability judgement (docs/27 VG-04).",
    ),
    (
        "FP-0020",
        "VG-05",
        "count",
        "30",
        "Complexity budget: minimum in-sample trades per free parameter (docs/15 §5.3).",
    ),
    (
        "FP-0021",
        "VG-06",
        "count",
        "20",
        "Trial budget per hypothesis family before a review is required (docs/27 VG-06).",
    ),
    (
        "FP-0022",
        "VG-07",
        "ratio",
        "0.95",
        "Base confidence level before Bonferroni multiplicity adjustment (docs/27 §5).",
    ),
    (
        "FP-0023",
        "VG-08",
        "ratio",
        "2.0",
        "Max Monte Carlo worst-case drawdown as a multiple of observed historical drawdown (docs/27 VG-08).",
    ),
    (
        "FP-0024",
        "VG-09",
        "count",
        "5",
        "Minimum parameter-perturbation trials for a plateau judgement (docs/27 VG-09).",
    ),
    (
        "FP-0025",
        "VG-10",
        "count",
        "20",
        "Minimum closed trades in the single permitted holdout read (docs/27 VG-10).",
    ),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationGates:
    """`docs/27` §4/§7."""

    version: str
    min_in_sample_trades: int
    min_out_of_sample_trades: int
    walk_forward_efficiency_floor: DecimalValue
    min_walk_forward_windows: int
    complexity_budget_trades_per_parameter: int
    trial_budget_per_family: int
    multiplicity_base_confidence_level: DecimalValue
    robustness_drawdown_multiple: DecimalValue
    robustness_min_perturbation_trials: int
    holdout_min_trades: int

    def __post_init__(self) -> None:
        if not self.version.strip():
            raise ValueError("version must be a non-empty string")
        for field_name, value in (
            ("min_in_sample_trades", self.min_in_sample_trades),
            ("min_out_of_sample_trades", self.min_out_of_sample_trades),
            ("min_walk_forward_windows", self.min_walk_forward_windows),
            (
                "complexity_budget_trades_per_parameter",
                self.complexity_budget_trades_per_parameter,
            ),
            ("trial_budget_per_family", self.trial_budget_per_family),
            (
                "robustness_min_perturbation_trials",
                self.robustness_min_perturbation_trials,
            ),
            ("holdout_min_trades", self.holdout_min_trades),
        ):
            if value < 0:
                raise ValueError(f"{field_name} must be >= 0")


def _ensure_vg_parameters_registered() -> None:
    for parameter_id, display_alias, unit, value_str, description in _VG_PARAMETERS:
        ensure_parameter(
            parameter_id=parameter_id,
            display_alias=display_alias,
            owner_module="research",
            description=description,
            unit=unit,
        )
        register_parameter_version(
            parameter_id=parameter_id,
            version="v1",
            value=DecimalValue.from_str(value_str),
            description=description,
        )


def research_validation_gates(
    *, version: str = RESEARCH_VALIDATION_GATES_VERSION
) -> ValidationGates:
    """`docs/27` §4's reference v1 research gate set — registers
    (idempotently) and reads back every VG-xx value from `registry`,
    never a duplicated code literal."""
    _ensure_vg_parameters_registered()

    def _value(parameter_id: str) -> DecimalValue:
        return get_parameter_value(parameter_id=parameter_id, version="v1")

    return ValidationGates(
        version=version,
        min_in_sample_trades=int(_value("FP-0016").to_decimal()),
        min_out_of_sample_trades=int(_value("FP-0017").to_decimal()),
        walk_forward_efficiency_floor=_value("FP-0018"),
        min_walk_forward_windows=int(_value("FP-0019").to_decimal()),
        complexity_budget_trades_per_parameter=int(_value("FP-0020").to_decimal()),
        trial_budget_per_family=int(_value("FP-0021").to_decimal()),
        multiplicity_base_confidence_level=_value("FP-0022"),
        robustness_drawdown_multiple=_value("FP-0023"),
        robustness_min_perturbation_trials=int(_value("FP-0024").to_decimal()),
        holdout_min_trades=int(_value("FP-0025").to_decimal()),
    )
