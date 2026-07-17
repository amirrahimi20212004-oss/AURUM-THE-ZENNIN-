"""`PortfolioParameters` (`docs/42` §5) -- every threshold this module
uses is registered via `registry.parameters`/`parameter_versions`
(ADR-0012), continuing the FP-xx sequence RSK-xx (`risk.profile`)
already established -- never a code literal duplicating what the
registry holds. Mirrors `risk.profile`'s own `_RSK_PARAMETERS`/
`RiskProfile`/`research_risk_profile` block exactly.
"""

from dataclasses import dataclass

from aurum_contracts import DecimalValue

from aurum_core.registry import (
    ensure_parameter,
    get_parameter_value,
    register_parameter_version,
)

RESEARCH_PORTFOLIO_PARAMETERS_VERSION = "portfolio-v1-research-defaults"
"""Honestly-named, unvalidated research parameter set (`docs/42` §5) --
mirrors `risk.RESEARCH_RISK_PROFILE_VERSION`'s naming convention."""

# (parameter_id, display_alias, unit, value_str, description) -- docs/42 §5.
_PF_PARAMETERS: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "FP-0026",
        "PF-01",
        "ratio",
        "0.0025",
        "Total allocatable risk fraction distributed across eligible "
        "strategies by inverse-volatility weight; equal to RSK-01's own "
        "default so a single-strategy portfolio allocates identically "
        "to today (docs/42 §6).",
    ),
    (
        "FP-0027",
        "PF-02",
        "ratio",
        "0.6",
        "Max portfolio concentration (Herfindahl-Hirschman Index) "
        "ceiling; research default, unvalidated, deliberately breached "
        "today by construction under a realistic single-strategy "
        "universe (docs/42 §8) -- reported, never enforced (no "
        "portfolio veto exists this milestone).",
    ),
    (
        "FP-0028",
        "PF-03",
        "days",
        "90",
        "Rolling lookback window, in days, for the daily-bucketed "
        "per-strategy return series correlation is computed over.",
    ),
    (
        "FP-0029",
        "PF-04",
        "count",
        "30",
        "Minimum paired daily-bucket observations before a correlation "
        "coefficient is computed; below this, correlation is None, "
        "never a fabricated coefficient.",
    ),
    (
        "FP-0030",
        "PF-05",
        "count",
        "20",
        "Minimum trade observations before a portfolio health score is "
        "computed for a strategy; mirrors edge.MIN_SAMPLE_SIZE_FOR_EDGE_METRICS.",
    ),
    (
        "FP-0031",
        "PF-06",
        "count",
        "1000",
        "Default resample count for portfolio stress testing; matches "
        "research.robustness's own existing default.",
    ),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioParameters:
    """`docs/42` §5."""

    version: str
    total_allocatable_risk_fraction: DecimalValue
    max_portfolio_concentration_hhi: DecimalValue
    correlation_lookback_days: int
    min_observations_for_correlation: int
    health_score_min_observations: int
    stress_test_resample_count: int

    def __post_init__(self) -> None:
        if not self.version.strip():
            raise ValueError("version must be a non-empty string")
        if self.correlation_lookback_days < 1:
            raise ValueError("correlation_lookback_days must be >= 1")
        if self.min_observations_for_correlation < 2:
            raise ValueError("min_observations_for_correlation must be >= 2")
        if self.health_score_min_observations < 1:
            raise ValueError("health_score_min_observations must be >= 1")
        if self.stress_test_resample_count < 1:
            raise ValueError("stress_test_resample_count must be >= 1")


def _ensure_pf_parameters_registered() -> None:
    for parameter_id, display_alias, unit, value_str, description in _PF_PARAMETERS:
        ensure_parameter(
            parameter_id=parameter_id,
            display_alias=display_alias,
            owner_module="portfolio",
            description=description,
            unit=unit,
        )
        register_parameter_version(
            parameter_id=parameter_id,
            version="v1",
            value=DecimalValue.from_str(value_str),
            description=description,
        )


def research_portfolio_parameters(
    *, version: str = RESEARCH_PORTFOLIO_PARAMETERS_VERSION
) -> PortfolioParameters:
    """`docs/42` §5's reference v1 research parameter set -- registers
    (idempotently) and reads back every PF-xx value from `registry`,
    never a duplicated code literal."""
    _ensure_pf_parameters_registered()

    def _value(parameter_id: str) -> DecimalValue:
        return get_parameter_value(parameter_id=parameter_id, version="v1")

    return PortfolioParameters(
        version=version,
        total_allocatable_risk_fraction=_value("FP-0026"),
        max_portfolio_concentration_hhi=_value("FP-0027"),
        correlation_lookback_days=int(_value("FP-0028").to_decimal()),
        min_observations_for_correlation=int(_value("FP-0029").to_decimal()),
        health_score_min_observations=int(_value("FP-0030").to_decimal()),
        stress_test_resample_count=int(_value("FP-0031").to_decimal()),
    )
