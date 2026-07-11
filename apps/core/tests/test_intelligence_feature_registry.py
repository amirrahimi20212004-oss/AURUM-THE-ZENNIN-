"""Feature registry tests (DOC-18 §5) — idempotent registration and
mandatory-field validation. Requires a real Postgres with migrations
applied.
"""

from typing import Any

import pytest

from aurum_core.intelligence.feature_registry import (
    FeatureRegistrationError,
    get_feature_definition,
    list_feature_definitions,
    register_feature,
)

_BASE_KWARGS: dict[str, Any] = {
    "name": "Test Feature",
    "purpose": "Unit test only.",
    "description": "A test feature definition.",
    "inputs": ["candle.close"],
    "output_type": "decimal",
    "units": "price",
    "parameters": [],
    "config_owner": "intelligence",
    "epistemic_tier": "F",
}


def test_register_feature_is_idempotent_on_feature_id_and_version() -> None:
    first = register_feature(
        feature_id="test_feature_reg_1", version="v1", **_BASE_KWARGS
    )
    second = register_feature(
        feature_id="test_feature_reg_1", version="v1", **_BASE_KWARGS
    )
    assert first == second


def test_register_feature_new_version_creates_new_row() -> None:
    v1_id = register_feature(
        feature_id="test_feature_reg_2", version="v1", **_BASE_KWARGS
    )
    v2_id = register_feature(
        feature_id="test_feature_reg_2", version="v2", **_BASE_KWARGS
    )
    assert v1_id != v2_id


def test_get_feature_definition_round_trips_fields() -> None:
    register_feature(feature_id="test_feature_reg_3", version="v1", **_BASE_KWARGS)
    definition = get_feature_definition(feature_id="test_feature_reg_3", version="v1")
    assert definition["feature_id"] == "test_feature_reg_3"
    assert definition["output_type"] == "decimal"
    assert definition["epistemic_tier"] == "F"
    assert definition["research_status"] == "descriptive"


def test_get_feature_definition_raises_for_unknown() -> None:
    with pytest.raises(LookupError):
        get_feature_definition(feature_id="never-registered", version="v1")


def test_list_feature_definitions_includes_registered_entry() -> None:
    register_feature(feature_id="test_feature_reg_4", version="v1", **_BASE_KWARGS)
    all_definitions = list_feature_definitions()
    assert any(d["feature_id"] == "test_feature_reg_4" for d in all_definitions)


@pytest.mark.parametrize(
    "field,value",
    [
        ("research_status", "profitable"),
        ("epistemic_tier", "Z"),
        ("status", "shipped"),
        ("output_type", "float"),
    ],
)
def test_register_feature_rejects_invalid_enum_fields(field: str, value: str) -> None:
    kwargs = dict(_BASE_KWARGS)
    kwargs[field] = value
    with pytest.raises(FeatureRegistrationError):
        register_feature(feature_id="test_feature_reg_invalid", version="v1", **kwargs)


def test_register_feature_rejects_empty_description() -> None:
    kwargs = dict(_BASE_KWARGS)
    kwargs["description"] = "   "
    with pytest.raises(FeatureRegistrationError, match="description"):
        register_feature(
            feature_id="test_feature_reg_empty_desc", version="v1", **kwargs
        )
