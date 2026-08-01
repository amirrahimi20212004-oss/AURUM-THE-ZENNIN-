"""Deterministic identifier derivation (`docs/77` §3, ADR-0061) --
reused from `edge_intelligence.identifiers`, not reimplemented."""

from typing import Any

import pytest

from aurum_core.domain_models.identifiers import (
    derive_constraint_id,
    derive_domain_model_id,
    derive_equation_id,
    derive_evaluation_id,
    derive_variable_id,
)

_VARIABLE_ARGS = {"identifier": "x", "units": "units", "datatype": "continuous"}

_EQUATION_ARGS: dict[str, Any] = {
    "identifier": "eq",
    "expression": "z = x + y",
    "inputs": ("x", "y"),
    "outputs": ("z",),
}

_CONSTRAINT_ARGS = {"identifier": "c", "kind": "physical_bound", "expression": "z >= 0"}

_MODEL_ARGS: dict[str, Any] = {
    "identifier": "m",
    "name": "M",
    "variable_ids": ("x", "y"),
}

_EVALUATION_ARGS = {
    "domain_model_id": "dmm-1",
    "inputs_fingerprint": '[["x", "1"]]',
    "evaluated_at": "2026-01-01T00:00:00+00:00",
}


def test_derive_variable_id_is_deterministic() -> None:
    assert derive_variable_id(**_VARIABLE_ARGS) == derive_variable_id(**_VARIABLE_ARGS)


def test_derive_variable_id_has_expected_prefix() -> None:
    assert derive_variable_id(**_VARIABLE_ARGS).startswith("dmv-")


@pytest.mark.parametrize("field", list(_VARIABLE_ARGS))
def test_derive_variable_id_changes_with_every_component(field: str) -> None:
    baseline = derive_variable_id(**_VARIABLE_ARGS)
    changed = {**_VARIABLE_ARGS, field: _VARIABLE_ARGS[field] + "-x"}
    assert derive_variable_id(**changed) != baseline


def test_derive_equation_id_is_deterministic() -> None:
    assert derive_equation_id(**_EQUATION_ARGS) == derive_equation_id(**_EQUATION_ARGS)


def test_derive_equation_id_has_expected_prefix() -> None:
    assert derive_equation_id(**_EQUATION_ARGS).startswith("dmq-")


def test_derive_equation_id_changes_with_identifier() -> None:
    baseline = derive_equation_id(**_EQUATION_ARGS)
    changed = {**_EQUATION_ARGS, "identifier": "different"}
    assert derive_equation_id(**changed) != baseline


def test_derive_equation_id_changes_with_expression() -> None:
    baseline = derive_equation_id(**_EQUATION_ARGS)
    changed = {**_EQUATION_ARGS, "expression": "different"}
    assert derive_equation_id(**changed) != baseline


def test_derive_equation_id_changes_with_inputs() -> None:
    baseline = derive_equation_id(**_EQUATION_ARGS)
    changed = {**_EQUATION_ARGS, "inputs": ("a", "b")}
    assert derive_equation_id(**changed) != baseline


def test_derive_equation_id_changes_with_outputs() -> None:
    baseline = derive_equation_id(**_EQUATION_ARGS)
    changed = {**_EQUATION_ARGS, "outputs": ("w",)}
    assert derive_equation_id(**changed) != baseline


def test_derive_constraint_id_is_deterministic() -> None:
    assert derive_constraint_id(**_CONSTRAINT_ARGS) == derive_constraint_id(
        **_CONSTRAINT_ARGS
    )


def test_derive_constraint_id_has_expected_prefix() -> None:
    assert derive_constraint_id(**_CONSTRAINT_ARGS).startswith("dmc-")


@pytest.mark.parametrize("field", list(_CONSTRAINT_ARGS))
def test_derive_constraint_id_changes_with_every_component(field: str) -> None:
    baseline = derive_constraint_id(**_CONSTRAINT_ARGS)
    changed = {**_CONSTRAINT_ARGS, field: _CONSTRAINT_ARGS[field] + "-x"}
    assert derive_constraint_id(**changed) != baseline


def test_derive_domain_model_id_is_deterministic() -> None:
    assert derive_domain_model_id(**_MODEL_ARGS) == derive_domain_model_id(
        **_MODEL_ARGS
    )


def test_derive_domain_model_id_has_expected_prefix() -> None:
    assert derive_domain_model_id(**_MODEL_ARGS).startswith("dmm-")


def test_derive_domain_model_id_changes_with_identifier() -> None:
    baseline = derive_domain_model_id(**_MODEL_ARGS)
    changed = {**_MODEL_ARGS, "identifier": "different"}
    assert derive_domain_model_id(**changed) != baseline


def test_derive_domain_model_id_changes_with_name() -> None:
    baseline = derive_domain_model_id(**_MODEL_ARGS)
    changed = {**_MODEL_ARGS, "name": "different"}
    assert derive_domain_model_id(**changed) != baseline


def test_derive_domain_model_id_changes_with_variable_ids() -> None:
    baseline = derive_domain_model_id(**_MODEL_ARGS)
    changed = {**_MODEL_ARGS, "variable_ids": ("a", "b", "c")}
    assert derive_domain_model_id(**changed) != baseline


def test_derive_evaluation_id_is_deterministic() -> None:
    assert derive_evaluation_id(**_EVALUATION_ARGS) == derive_evaluation_id(
        **_EVALUATION_ARGS
    )


def test_derive_evaluation_id_has_expected_prefix() -> None:
    assert derive_evaluation_id(**_EVALUATION_ARGS).startswith("dme-")


@pytest.mark.parametrize("field", list(_EVALUATION_ARGS))
def test_derive_evaluation_id_changes_with_every_component(field: str) -> None:
    baseline = derive_evaluation_id(**_EVALUATION_ARGS)
    changed = {**_EVALUATION_ARGS, field: _EVALUATION_ARGS[field] + "-x"}
    assert derive_evaluation_id(**changed) != baseline


# --- cross-function distinctness -----------------------------------------------------


def test_different_id_kinds_never_collide_on_identical_field_values() -> None:
    variable_id = derive_variable_id(identifier="x", units="x", datatype="x")
    constraint_id = derive_constraint_id(identifier="x", kind="x", expression="x")
    assert variable_id != constraint_id
    assert variable_id[:4] != constraint_id[:4]


def test_all_five_prefixes_are_distinct() -> None:
    prefixes = {
        derive_variable_id(**_VARIABLE_ARGS)[:3],
        derive_equation_id(**_EQUATION_ARGS)[:3],
        derive_constraint_id(**_CONSTRAINT_ARGS)[:3],
        derive_domain_model_id(**_MODEL_ARGS)[:3],
        derive_evaluation_id(**_EVALUATION_ARGS)[:3],
    }
    assert len(prefixes) == 5


def test_derive_variable_id_with_empty_string_components_is_still_deterministic() -> (
    None
):
    args = {"identifier": "", "units": "", "datatype": ""}
    assert derive_variable_id(**args) == derive_variable_id(**args)


def test_derive_equation_id_is_deterministic_with_many_inputs() -> None:
    args = {**_EQUATION_ARGS, "inputs": ("a", "b", "c", "d", "e")}
    assert derive_equation_id(**args) == derive_equation_id(**args)


def test_derive_domain_model_id_with_no_variables_is_still_deterministic() -> None:
    args = {**_MODEL_ARGS, "variable_ids": ()}
    assert derive_domain_model_id(**args) == derive_domain_model_id(**args)


def test_all_derived_ids_are_strings() -> None:
    assert isinstance(derive_variable_id(**_VARIABLE_ARGS), str)
    assert isinstance(derive_equation_id(**_EQUATION_ARGS), str)
    assert isinstance(derive_constraint_id(**_CONSTRAINT_ARGS), str)
    assert isinstance(derive_domain_model_id(**_MODEL_ARGS), str)
    assert isinstance(derive_evaluation_id(**_EVALUATION_ARGS), str)
