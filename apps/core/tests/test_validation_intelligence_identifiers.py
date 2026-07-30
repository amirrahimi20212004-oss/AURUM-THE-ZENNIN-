"""Deterministic identifier derivation (`docs/75` §3, ADR-0059) --
reused from `edge_intelligence.identifiers`, not reimplemented."""

import pytest

from aurum_core.validation_intelligence.identifiers import (
    derive_publication_id,
    derive_report_id,
    derive_validation_id,
    fingerprint_observations,
)

_VALIDATION_ARGS = {
    "hypothesis_id": "hyp-1",
    "in_sample_fingerprint": "a|b",
    "out_of_sample_fingerprint": "c|d",
}


def test_derive_validation_id_is_deterministic() -> None:
    assert derive_validation_id(**_VALIDATION_ARGS) == derive_validation_id(
        **_VALIDATION_ARGS
    )


def test_derive_validation_id_has_expected_prefix() -> None:
    assert derive_validation_id(**_VALIDATION_ARGS).startswith("val-")


@pytest.mark.parametrize("field", list(_VALIDATION_ARGS))
def test_derive_validation_id_changes_with_every_component(field: str) -> None:
    baseline = derive_validation_id(**_VALIDATION_ARGS)
    changed = {**_VALIDATION_ARGS, field: _VALIDATION_ARGS[field] + "-x"}
    assert derive_validation_id(**changed) != baseline


def test_derive_report_id_is_deterministic() -> None:
    assert derive_report_id(validation_id="val-1") == derive_report_id(
        validation_id="val-1"
    )


def test_derive_report_id_has_expected_prefix() -> None:
    assert derive_report_id(validation_id="val-1").startswith("vrp-")


def test_derive_report_id_changes_with_validation_id() -> None:
    assert derive_report_id(validation_id="val-1") != derive_report_id(
        validation_id="val-2"
    )


def test_derive_publication_id_is_deterministic() -> None:
    args = {"validation_id": "val-1", "canonical_edge_id": "edg-1"}
    assert derive_publication_id(**args) == derive_publication_id(**args)


def test_derive_publication_id_has_expected_prefix() -> None:
    assert derive_publication_id(
        validation_id="val-1", canonical_edge_id="edg-1"
    ).startswith("vpub-")


@pytest.mark.parametrize("field", ["validation_id", "canonical_edge_id"])
def test_derive_publication_id_changes_with_every_component(field: str) -> None:
    args = {"validation_id": "val-1", "canonical_edge_id": "edg-1"}
    baseline = derive_publication_id(**args)
    changed = {**args, field: args[field] + "-x"}
    assert derive_publication_id(**changed) != baseline


# --- fingerprint_observations -------------------------------------------------------


def test_fingerprint_is_deterministic() -> None:
    refs = ("a", "b", "c")
    assert fingerprint_observations(refs) == fingerprint_observations(refs)


def test_fingerprint_is_order_independent() -> None:
    """Two callers supplying the same set in different order fingerprint
    identically -- otherwise the same evidence set would derive two
    different validation ids depending on argument order."""
    assert fingerprint_observations(("a", "b", "c")) == fingerprint_observations(
        ("c", "a", "b")
    )


def test_fingerprint_of_empty_is_empty_string() -> None:
    assert fingerprint_observations(()) == ""


def test_fingerprint_distinguishes_different_sets() -> None:
    assert fingerprint_observations(("a", "b")) != fingerprint_observations(("a", "c"))


def test_fingerprint_distinguishes_different_sizes() -> None:
    assert fingerprint_observations(("a",)) != fingerprint_observations(("a", "a"))
