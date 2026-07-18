"""`research_registry.classification` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.research_registry.classification import (
    KNOWN_SOURCE_MODULES,
    validate_confidence,
)


def test_all_six_known_source_modules_registered() -> None:
    assert {
        "relationship_discovery",
        "hypothesis_engine",
        "validation_evidence_engine",
        "monte_carlo_scenario_engine",
        "behavioural_finance",
        "market_universe",
    } == KNOWN_SOURCE_MODULES


def test_known_source_modules_is_documentation_only_not_a_gate() -> None:
    assert "not_a_known_module" not in KNOWN_SOURCE_MODULES


@pytest.mark.parametrize("confidence", [Decimal("0"), Decimal("0.5"), Decimal("1")])
def test_validate_confidence_accepts_in_range_values(confidence: Decimal) -> None:
    validate_confidence(confidence)


@pytest.mark.parametrize(
    "confidence", [Decimal("-0.01"), Decimal("1.01"), Decimal("-1"), Decimal("2")]
)
def test_validate_confidence_rejects_out_of_range_values(confidence: Decimal) -> None:
    with pytest.raises(ValueError, match="confidence"):
        validate_confidence(confidence)
