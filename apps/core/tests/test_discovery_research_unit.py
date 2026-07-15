"""`discovery.research_unit` tests. Requires a real Postgres with
migrations applied.
"""

from uuid import uuid4

import pytest

from aurum_core.discovery.research_unit import (
    ResearchUnit,
    ResearchUnitError,
    compute_research_unit_fingerprint,
    get_research_unit,
    list_research_units,
    register_research_unit,
)
from aurum_core.research.hypotheses import get_hypothesis


def _unit_id() -> str:
    return f"discovery-test-unit-{uuid4().hex[:12]}"


def _register(unit_id: str, **overrides: object) -> ResearchUnit:
    base: dict[str, object] = {
        "unit_id": unit_id,
        "title": "Entropy predicts continuation",
        "description": "High permutation entropy precedes trend continuation.",
        "creator": "test-suite",
        "hypothesis_type": "trend_continuation",
        "expected_behaviour": "Positive expectancy when entropy is high.",
        "required_features": ("permutation_entropy",),
        "target_instrument_class": "forex",
        "supported_timeframes": ("H1",),
        "expected_holding_horizon": "2-6 hours",
    }
    base.update(overrides)
    return register_research_unit(**base)  # type: ignore[arg-type]


def test_register_research_unit_returns_all_fifteen_fields() -> None:
    unit_id = _unit_id()
    unit = _register(unit_id)
    assert unit.unit_id == unit_id
    assert unit.title == "Entropy predicts continuation"
    assert unit.hypothesis_type == "trend_continuation"
    assert unit.target_instrument_class == "forex"
    assert unit.required_features == ("permutation_entropy",)
    assert unit.supported_timeframes == ("H1",)
    assert unit.required_market_regime is None
    assert unit.promotion_status == "draft"
    assert unit.evidence_grade is None
    assert unit.reproducibility_fingerprint


def test_register_research_unit_is_idempotent() -> None:
    unit_id = _unit_id()
    first = _register(unit_id)
    second = _register(unit_id, title="A different title entirely")
    assert first.title == second.title == "Entropy predicts continuation"


def test_register_research_unit_reuses_hypotheses_registration() -> None:
    """Task brief's "reuse, don't duplicate" -- `unit_id` doubles as the
    `hypothesis_id`."""
    unit_id = _unit_id()
    _register(unit_id)
    hypothesis = get_hypothesis(unit_id)
    assert hypothesis["statement"] == "Entropy predicts continuation"
    assert (
        hypothesis["mechanism_reasoning"]
        == "High permutation entropy precedes trend continuation."
    )
    assert hypothesis["registered_by"] == "test-suite"


def test_register_research_unit_rejects_unknown_hypothesis_type() -> None:
    with pytest.raises(ResearchUnitError, match="hypothesis_type"):
        _register(_unit_id(), hypothesis_type="astrology")


def test_register_research_unit_rejects_out_of_scope_instrument_class() -> None:
    with pytest.raises(ResearchUnitError, match="target_instrument_class"):
        _register(_unit_id(), target_instrument_class="crypto")


def test_register_research_unit_rejects_empty_required_features() -> None:
    with pytest.raises(ResearchUnitError, match="required_features"):
        _register(_unit_id(), required_features=())


def test_register_research_unit_rejects_empty_supported_timeframes() -> None:
    with pytest.raises(ResearchUnitError, match="supported_timeframes"):
        _register(_unit_id(), supported_timeframes=())


def test_register_research_unit_rejects_empty_title() -> None:
    with pytest.raises(ResearchUnitError, match="title"):
        _register(_unit_id(), title="  ")


def test_get_research_unit_raises_lookup_error_when_missing() -> None:
    with pytest.raises(LookupError):
        get_research_unit(_unit_id())


def test_list_research_units_filters_by_hypothesis_type() -> None:
    unit_id = _unit_id()
    _register(unit_id, hypothesis_type="mean_reversion")
    results = list_research_units(hypothesis_type="mean_reversion")
    assert any(u.unit_id == unit_id for u in results)


def test_list_research_units_filters_by_target_instrument_class() -> None:
    unit_id = _unit_id()
    _register(unit_id, target_instrument_class="indices")
    results = list_research_units(target_instrument_class="indices")
    assert any(u.unit_id == unit_id for u in results)


def test_reproducibility_fingerprint_is_stable_for_identical_scope() -> None:
    fingerprint_a = compute_research_unit_fingerprint(
        hypothesis_type="breakout",
        required_features=("swing_geometry",),
        target_instrument_class="metals",
        supported_timeframes=("H4",),
        required_market_regime=None,
        expected_holding_horizon="1 day",
    )
    fingerprint_b = compute_research_unit_fingerprint(
        hypothesis_type="breakout",
        required_features=("swing_geometry",),
        target_instrument_class="metals",
        supported_timeframes=("H4",),
        required_market_regime=None,
        expected_holding_horizon="1 day",
    )
    assert fingerprint_a == fingerprint_b


def test_reproducibility_fingerprint_differs_for_different_scope() -> None:
    fingerprint_a = compute_research_unit_fingerprint(
        hypothesis_type="breakout",
        required_features=("swing_geometry",),
        target_instrument_class="metals",
        supported_timeframes=("H4",),
        required_market_regime=None,
        expected_holding_horizon="1 day",
    )
    fingerprint_b = compute_research_unit_fingerprint(
        hypothesis_type="breakout",
        required_features=("swing_geometry",),
        target_instrument_class="forex",
        supported_timeframes=("H4",),
        required_market_regime=None,
        expected_holding_horizon="1 day",
    )
    assert fingerprint_a != fingerprint_b


def test_reproducibility_fingerprint_is_stored_on_registration() -> None:
    unit_id = _unit_id()
    unit = _register(unit_id)
    expected = compute_research_unit_fingerprint(
        hypothesis_type="trend_continuation",
        required_features=("permutation_entropy",),
        target_instrument_class="forex",
        supported_timeframes=("H1",),
        required_market_regime=None,
        expected_holding_horizon="2-6 hours",
    )
    assert unit.reproducibility_fingerprint == expected
