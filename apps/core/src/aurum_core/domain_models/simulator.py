"""The Simulator (`docs/77` §11, ADR-0061) -- produces expected outputs
from a `DomainModel` under a named, caller-supplied scenario.

**Pure deterministic simulation. No stochastic behaviour.** `simulate`
is a thin, distinctly-named wrapper over `executor.execute` -- the same
deterministic forward evaluation, never a second implementation of
equation resolution. The distinction this module exists to make is
purely one of *framing*, not computation: `executor.execute` answers
"given these observed facts, what does the model compute," and
`simulate` answers "given this hypothetical/assumed scenario, what does
the model expect" -- the same question asked of a scenario's assumed
values rather than measured ones. Composition here mirrors
`research_intelligence.regime_discovery.classify_window`'s identical
"thin, named wrapper" precedent over `analytics.regime
.classify_market_state`.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.domain_models.executor import DomainModelEvaluation, execute
from aurum_core.domain_models.model import DomainModel


@dataclass(frozen=True, slots=True, kw_only=True)
class SimulationResult:
    """One named scenario's own evaluation. Sorts by `scenario_name`
    alone (`__lt__` defined explicitly, not `order=True`) --
    `DomainModelEvaluation` declares no ordering of its own (module
    note: an evaluation is not a thing this package ever needs to sort
    relative to another), so a generated `order=True` comparing the
    full `(scenario_name, evaluation)` tuple would raise `TypeError`
    the moment two scenarios ever tied on name."""

    scenario_name: str
    evaluation: DomainModelEvaluation

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, SimulationResult):
            return NotImplemented
        return self.scenario_name < other.scenario_name


def simulate(
    model: DomainModel,
    scenario: Mapping[str, Decimal],
    *,
    scenario_name: str,
    evaluated_at: datetime,
) -> SimulationResult:
    """`docs/77` §11. `scenario` is exactly the shape `executor.execute`
    itself takes as `inputs` -- a named assumption set, not a different
    input shape."""
    evaluation = execute(model, scenario, evaluated_at=evaluated_at)
    return SimulationResult(scenario_name=scenario_name, evaluation=evaluation)


def simulate_scenarios(
    model: DomainModel,
    scenarios: Mapping[str, Mapping[str, Decimal]],
    *,
    evaluated_at: datetime,
) -> tuple[SimulationResult, ...]:
    """`docs/77` §11. Every named scenario, evaluated independently and
    sorted by name -- so the result never depends on the order
    `scenarios` was supplied in, and one scenario's own inputs never
    leak into another's."""
    return tuple(
        sorted(
            simulate(model, inputs, scenario_name=name, evaluated_at=evaluated_at)
            for name, inputs in scenarios.items()
        )
    )
