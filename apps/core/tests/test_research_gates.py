"""`research.gates` — `docs/27` §4 `ValidationGates` validation (pure)
and `research_validation_gates`'s registry round-trip (requires a real
Postgres with migrations applied).
"""

import pytest
from aurum_contracts import DecimalValue

from aurum_core.research.gates import (
    RESEARCH_VALIDATION_GATES_VERSION,
    ValidationGates,
    research_validation_gates,
)


def _gates(**overrides: object) -> ValidationGates:
    base: dict[str, object] = {
        "version": "test-v1",
        "min_in_sample_trades": 100,
        "min_out_of_sample_trades": 40,
        "walk_forward_efficiency_floor": DecimalValue.from_str("0.5"),
        "min_walk_forward_windows": 3,
        "complexity_budget_trades_per_parameter": 30,
        "trial_budget_per_family": 20,
        "multiplicity_base_confidence_level": DecimalValue.from_str("0.95"),
        "robustness_drawdown_multiple": DecimalValue.from_str("2.0"),
        "robustness_min_perturbation_trials": 5,
        "holdout_min_trades": 20,
    }
    base.update(overrides)
    return ValidationGates(**base)  # type: ignore[arg-type]


def test_rejects_empty_version() -> None:
    with pytest.raises(ValueError, match="version"):
        _gates(version="")


@pytest.mark.parametrize(
    "field_name",
    [
        "min_in_sample_trades",
        "min_out_of_sample_trades",
        "min_walk_forward_windows",
        "complexity_budget_trades_per_parameter",
        "trial_budget_per_family",
        "robustness_min_perturbation_trials",
        "holdout_min_trades",
    ],
)
def test_rejects_negative_count_fields(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        _gates(**{field_name: -1})


def test_research_validation_gates_matches_docs_27_defaults() -> None:
    gates = research_validation_gates()
    assert gates.version == RESEARCH_VALIDATION_GATES_VERSION
    assert gates.min_in_sample_trades == 100
    assert gates.min_out_of_sample_trades == 40
    assert gates.walk_forward_efficiency_floor == DecimalValue.from_str("0.5")
    assert gates.min_walk_forward_windows == 3
    assert gates.complexity_budget_trades_per_parameter == 30
    assert gates.trial_budget_per_family == 20
    assert gates.multiplicity_base_confidence_level == DecimalValue.from_str("0.95")
    assert gates.robustness_drawdown_multiple == DecimalValue.from_str("2.0")
    assert gates.robustness_min_perturbation_trials == 5
    assert gates.holdout_min_trades == 20


def test_research_validation_gates_is_idempotent_to_construct() -> None:
    first = research_validation_gates()
    second = research_validation_gates()
    assert first == second
