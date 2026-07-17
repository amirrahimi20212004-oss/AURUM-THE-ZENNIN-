"""portfolio -- the Portfolio Intelligence Engine foundation (Milestone
24, ADR-0026). Owns schema `portfolio`. See README.md for full status.

**This is not a broker execution engine, not an AI module, and not
machine learning.** It never places an order, never executes anything,
and never optimises via anything other than closed-form arithmetic
(inverse-volatility weighting, Herfindahl concentration, exact-Decimal
Pearson correlation, seeded reuse of `research.robustness`). It never
vetoes, blocks, or resizes a trade -- there is no portfolio-level veto
this milestone (PIE-11 excluded, blocked on B-15). There is no
aggregate VaR/Expected Shortfall (PIE-07, same blocker) and no
continuous worker or scheduler.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.portfolio.allocation import (
    ALLOCATION_COMPUTED_EVENT_KIND,
    AllocationResult,
    NoEligibleStrategiesError,
    compute_and_record_allocation,
)
from aurum_core.portfolio.budgeting import (
    AllocationWeights,
    apply_correlation_adjustment,
    assign_capital_budgets,
    compute_inverse_volatility_weights,
)
from aurum_core.portfolio.concentration import (
    ConcentrationReport,
    compute_concentration,
)
from aurum_core.portfolio.correlation import (
    compute_strategy_correlation,
    record_correlation_snapshot,
)
from aurum_core.portfolio.exposure import ExposureBreakdown, compute_exposure
from aurum_core.portfolio.health import (
    HEALTH_REPORT_EVENT_KIND,
    PortfolioHealthReport,
    compute_portfolio_health,
)
from aurum_core.portfolio.parameters import (
    RESEARCH_PORTFOLIO_PARAMETERS_VERSION,
    PortfolioParameters,
    research_portfolio_parameters,
)
from aurum_core.portfolio.performance import (
    StrategyPerformance,
    aggregate_strategy_performance,
    compute_r_multiple_volatility,
)
from aurum_core.portfolio.registry import (
    PortfolioRegistrationError,
    StrategyRegistration,
    get_registration,
    list_registered_strategies,
    register_strategy,
    retire_strategy,
)
from aurum_core.portfolio.state import PortfolioSnapshot, get_portfolio_snapshot
from aurum_core.portfolio.stress import StressTestReport, run_portfolio_stress_test
from aurum_core.portfolio.triggers import (
    ALL_ALLOCATION_TRIGGERS,
    DYNAMIC_TRIGGER_FIRED_EVENT_KIND,
    AllocationTrigger,
    InvalidAllocationTriggerError,
    TriggerFiring,
    fire_trigger,
)

__all__ = [
    "ALLOCATION_COMPUTED_EVENT_KIND",
    "ALL_ALLOCATION_TRIGGERS",
    "DYNAMIC_TRIGGER_FIRED_EVENT_KIND",
    "HEALTH_REPORT_EVENT_KIND",
    "RESEARCH_PORTFOLIO_PARAMETERS_VERSION",
    "AllocationResult",
    "AllocationTrigger",
    "AllocationWeights",
    "ConcentrationReport",
    "ExposureBreakdown",
    "InvalidAllocationTriggerError",
    "NoEligibleStrategiesError",
    "PortfolioHealthReport",
    "PortfolioParameters",
    "PortfolioRegistrationError",
    "PortfolioSnapshot",
    "StrategyPerformance",
    "StrategyRegistration",
    "StressTestReport",
    "TriggerFiring",
    "aggregate_strategy_performance",
    "apply_correlation_adjustment",
    "assign_capital_budgets",
    "compute_and_record_allocation",
    "compute_concentration",
    "compute_exposure",
    "compute_inverse_volatility_weights",
    "compute_portfolio_health",
    "compute_r_multiple_volatility",
    "compute_strategy_correlation",
    "fire_trigger",
    "get_portfolio_snapshot",
    "get_registration",
    "list_registered_strategies",
    "record_correlation_snapshot",
    "register_strategy",
    "research_portfolio_parameters",
    "retire_strategy",
    "run_portfolio_stress_test",
]
