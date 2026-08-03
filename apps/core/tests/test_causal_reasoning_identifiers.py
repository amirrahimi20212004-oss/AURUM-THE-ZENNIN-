"""Content-address identifiers (`docs/80` §19, ADR-0064)."""

from aurum_core.causal_reasoning.identifiers import (
    derive_assumption_id,
    derive_entity_id,
    derive_relation_id,
)

# --- determinism ---------------------------------------------------------------------------


def test_derive_entity_id_is_deterministic() -> None:
    assert derive_entity_id(label="raining(town)") == derive_entity_id(
        label="raining(town)"
    )


def test_derive_assumption_id_is_deterministic() -> None:
    assert derive_assumption_id(description="d") == derive_assumption_id(
        description="d"
    )


def test_derive_relation_id_is_deterministic() -> None:
    first = derive_relation_id(cause_id="a", effect_id="b", mechanism="m")
    second = derive_relation_id(cause_id="a", effect_id="b", mechanism="m")
    assert first == second


# --- distinctness --------------------------------------------------------------------------


def test_derive_entity_id_differs_for_different_labels() -> None:
    assert derive_entity_id(label="a") != derive_entity_id(label="b")


def test_derive_assumption_id_differs_for_different_descriptions() -> None:
    assert derive_assumption_id(description="a") != derive_assumption_id(
        description="b"
    )


def test_derive_relation_id_differs_for_different_cause() -> None:
    first = derive_relation_id(cause_id="a", effect_id="c", mechanism="m")
    second = derive_relation_id(cause_id="b", effect_id="c", mechanism="m")
    assert first != second


def test_derive_relation_id_differs_for_different_effect() -> None:
    first = derive_relation_id(cause_id="a", effect_id="c", mechanism="m")
    second = derive_relation_id(cause_id="a", effect_id="d", mechanism="m")
    assert first != second


def test_derive_relation_id_differs_for_different_mechanism() -> None:
    first = derive_relation_id(cause_id="a", effect_id="c", mechanism="m1")
    second = derive_relation_id(cause_id="a", effect_id="c", mechanism="m2")
    assert first != second


def test_derive_relation_id_does_not_collide_across_component_boundaries() -> None:
    """`("ab", "c")` and `("a", "bc")` must not hash identically -- the
    separator is load-bearing (mirrors `edge_intelligence.identifiers`'
    own regression pin)."""
    first = derive_relation_id(cause_id="ab", effect_id="c", mechanism="m")
    second = derive_relation_id(cause_id="a", effect_id="bc", mechanism="m")
    assert first != second


def test_different_namespaces_never_collide_for_the_same_input_string() -> None:
    """An entity label and an assumption description that happen to be
    the same string still mint different ids -- the `derive_identifier`
    prefix (`"cse"`/`"asm"`) namespaces them apart."""
    assert derive_entity_id(label="x") != derive_assumption_id(description="x")


# --- shape ------------------------------------------------------------------------------


def test_derive_entity_id_has_the_cse_prefix() -> None:
    assert derive_entity_id(label="x").startswith("cse-")


def test_derive_assumption_id_has_the_asm_prefix() -> None:
    assert derive_assumption_id(description="x").startswith("asm-")


def test_derive_relation_id_has_the_crl_prefix() -> None:
    assert derive_relation_id(cause_id="a", effect_id="b", mechanism="m").startswith(
        "crl-"
    )


def test_derive_entity_id_is_a_nonempty_string() -> None:
    assert len(derive_entity_id(label="x")) > len("cse-")
