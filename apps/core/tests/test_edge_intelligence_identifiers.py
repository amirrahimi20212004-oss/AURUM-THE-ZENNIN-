"""Deterministic identifier derivation (`docs/73` §3, ADR-0057) --
Milestone 55's Determinism section prohibits UUID4 outright, so these
tests pin that every id is a reproducible content address."""

import pytest

from aurum_core.edge_intelligence.identifiers import (
    derive_assessment_id,
    derive_edge_id,
    derive_identifier,
    derive_measurement_id,
    derive_node_id,
    derive_recommendation_id,
)

_DERIVERS = [
    (
        derive_edge_id,
        {"edge_type": "orb", "hypothesis_reference": "h", "regime_context": "r"},
        "edg",
    ),
    (
        derive_measurement_id,
        {"edge_id": "e", "window_start": "a", "window_end": "b"},
        "msr",
    ),
    (derive_assessment_id, {"edge_id": "e", "measurement_id": "m"}, "hea"),
    (derive_recommendation_id, {"edge_id": "e", "assessment_id": "a"}, "rec"),
    (derive_node_id, {"node_type": "edge", "reference": "e"}, "nod"),
]


@pytest.mark.parametrize(("deriver", "kwargs", "prefix"), _DERIVERS)
def test_deriver_is_deterministic(
    deriver: object, kwargs: dict[str, str], prefix: str
) -> None:
    assert deriver(**kwargs) == deriver(**kwargs)  # type: ignore[operator]
    assert prefix


@pytest.mark.parametrize(("deriver", "kwargs", "prefix"), _DERIVERS)
def test_deriver_uses_its_prefix(
    deriver: object, kwargs: dict[str, str], prefix: str
) -> None:
    assert deriver(**kwargs).startswith(f"{prefix}-")  # type: ignore[operator]


@pytest.mark.parametrize(("deriver", "kwargs", "prefix"), _DERIVERS)
def test_deriver_has_stable_length(
    deriver: object, kwargs: dict[str, str], prefix: str
) -> None:
    assert len(deriver(**kwargs)) == len(prefix) + 1 + 32  # type: ignore[operator]


@pytest.mark.parametrize(("deriver", "kwargs", "prefix"), _DERIVERS)
def test_deriver_is_lowercase_hex_after_prefix(
    deriver: object, kwargs: dict[str, str], prefix: str
) -> None:
    digest = deriver(**kwargs).removeprefix(f"{prefix}-")  # type: ignore[operator]
    assert all(c in "0123456789abcdef" for c in digest)


@pytest.mark.parametrize(("deriver", "kwargs", "prefix"), _DERIVERS)
def test_deriver_changes_with_every_component(
    deriver: object, kwargs: dict[str, str], prefix: str
) -> None:
    """Every component genuinely participates -- one that did not would
    let two different things share an id."""
    baseline = deriver(**kwargs)  # type: ignore[operator]
    for key in kwargs:
        changed = {**kwargs, key: kwargs[key] + "-changed"}
        assert deriver(**changed) != baseline, key  # type: ignore[operator]


@pytest.mark.parametrize(("deriver", "kwargs", "prefix"), _DERIVERS)
def test_deriver_never_returns_a_uuid(
    deriver: object, kwargs: dict[str, str], prefix: str
) -> None:
    """UUID4 is prohibited by the milestone's Determinism section. A
    UUID4 has four hyphens; these ids have exactly one."""
    assert deriver(**kwargs).count("-") == 1  # type: ignore[operator]


# --- derive_identifier -------------------------------------------------------------


def test_derive_identifier_is_deterministic() -> None:
    assert derive_identifier("p", "a", "b") == derive_identifier("p", "a", "b")


def test_derive_identifier_separates_components() -> None:
    """Without the separator, ("ab","c") and ("a","bc") would collide --
    two genuinely different edges hashing to one id."""
    assert derive_identifier("p", "ab", "c") != derive_identifier("p", "a", "bc")


def test_derive_identifier_is_order_sensitive() -> None:
    assert derive_identifier("p", "a", "b") != derive_identifier("p", "b", "a")


def test_derive_identifier_distinguishes_prefixes() -> None:
    assert derive_identifier("x", "a") != derive_identifier("y", "a")


@pytest.mark.parametrize("count", [1, 2, 3, 5])
def test_derive_identifier_accepts_any_component_count(count: int) -> None:
    assert derive_identifier("p", *[str(i) for i in range(count)])


def test_derive_identifier_handles_empty_components() -> None:
    assert derive_identifier("p", "", "") != derive_identifier("p", "")


def test_derive_identifier_handles_unicode() -> None:
    assert derive_identifier("p", "café") != derive_identifier("p", "cafe")


def test_derive_identifier_is_stable_across_processes() -> None:
    """A hardcoded expected value -- if the hashing scheme ever changes,
    every previously-derived id silently changes with it, and this test
    is the only thing that would catch it."""
    assert derive_identifier("edg", "a", "b") == (
        "edg-0eab8a0a3380abf4c7d1fb0b43b66aaf"
    )


def test_derive_edge_id_matches_manual_derivation() -> None:
    assert derive_edge_id(
        edge_type="orb", hypothesis_reference="h", regime_context="r"
    ) == derive_identifier("edg", "orb", "h", "r")


def test_derive_node_id_is_shared_across_references() -> None:
    """The same feature referenced from two edges is one node."""
    assert derive_node_id(node_type="feature", reference="f") == derive_node_id(
        node_type="feature", reference="f"
    )


def test_derive_node_id_distinguishes_types() -> None:
    assert derive_node_id(node_type="feature", reference="x") != derive_node_id(
        node_type="asset", reference="x"
    )
