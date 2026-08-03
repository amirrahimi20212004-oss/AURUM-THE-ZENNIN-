"""`ExplanationNode`/`ExplanationTree`/`Explanation`/`generate_explanation`
/`generate_explanation_tree` (`docs/80` §16, ADR-0064). Exercises every
one of the milestone's own seven required `Explanation` components,
plus cycle-safe tree generation on causal loops."""

import pytest

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.explanation import (
    Explanation,
    ExplanationNode,
    ExplanationTree,
    generate_explanation,
    generate_explanation_tree,
)
from aurum_core.causal_reasoning.interventions import build_intervention
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.propagation import UnknownEntityError
from aurum_core.causal_reasoning.relations import build_causal_relation

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
D = Cause(id="d", label="D")
ASM = Assumption(id="asm-1", description="the mechanism holds")


def _chain() -> CausalModel:
    r_ab = build_causal_relation(
        id="r_ab",
        cause=A,
        effect=as_effect(B),
        mechanism="a causes b",
        assumption_ids=("asm-1",),
    )
    r_bc = build_causal_relation(
        id="r_bc", cause=B, effect=as_effect(C), mechanism="b causes c"
    )
    r_cd = build_causal_relation(
        id="r_cd", cause=C, effect=as_effect(D), mechanism="c causes d"
    )
    return build_causal_model(
        entities=(A, B, C, D), relations=(r_ab, r_bc, r_cd), assumptions=(ASM,)
    )


def _self_loop() -> CausalModel:
    relation = build_causal_relation(
        id="r_xx", cause=A, effect=as_effect(A), mechanism="m"
    )
    return build_causal_model(entities=(A,), relations=(relation,))


def _three_cycle() -> CausalModel:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    r_ca = build_causal_relation(id="r_ca", cause=C, effect=as_effect(A), mechanism="m")
    return build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc, r_ca))


# --- generate_explanation_tree: basic shape --------------------------------------------------


def test_tree_root_is_the_queried_entity() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    assert tree.root.entity_id == "d"


def test_tree_root_has_no_relation_id() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    assert tree.root.relation_id is None


def test_tree_child_relation_id_matches_the_connecting_relation() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    child = tree.root.children[0]
    assert child.entity_id == "c"
    assert child.relation_id == "r_cd"


def test_tree_on_a_chain_has_depth_matching_the_chain_length() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    node = tree.root
    depth = 0
    while node.children:
        node = node.children[0]
        depth += 1
    assert depth == 3


def test_tree_originating_cause_leaf_has_no_children() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    node = tree.root
    while node.children:
        node = node.children[0]
    assert node.entity_id == "a"
    assert node.children == ()


def test_tree_raises_for_unknown_entity() -> None:
    with pytest.raises(UnknownEntityError):
        generate_explanation_tree(_chain(), "nope")


def test_tree_returns_an_explanation_tree_instance() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    assert isinstance(tree, ExplanationTree)


def test_tree_root_is_an_explanation_node_instance() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    assert isinstance(tree.root, ExplanationNode)


def test_tree_is_deterministic() -> None:
    assert generate_explanation_tree(_chain(), "d") == generate_explanation_tree(
        _chain(), "d"
    )


# --- cycle-safe tree generation ("causal loops" testing category) ---------------------------


def test_tree_on_a_self_loop_terminates_and_prunes() -> None:
    tree = generate_explanation_tree(_self_loop(), "a")
    assert tree.root.entity_id == "a"
    child = tree.root.children[0]
    assert child.entity_id == "a"
    assert child.children == ()


def test_tree_on_a_self_loop_prune_description_mentions_the_loop() -> None:
    tree = generate_explanation_tree(_self_loop(), "a")
    child = tree.root.children[0]
    assert "loop" in child.description.lower()


def test_tree_on_a_three_cycle_terminates() -> None:
    tree = generate_explanation_tree(_three_cycle(), "a")
    # a <- c <- b <- a(pruned)
    node = tree.root
    path_ids = [node.entity_id]
    while node.children:
        node = node.children[0]
        path_ids.append(node.entity_id)
    assert path_ids == ["a", "c", "b", "a"]


def test_tree_on_a_three_cycle_final_node_is_pruned_not_expanded() -> None:
    tree = generate_explanation_tree(_three_cycle(), "a")
    node = tree.root
    while node.children:
        node = node.children[0]
    assert node.children == ()


# --- generate_explanation: the seven required components ------------------------------------


def test_explanation_has_a_reasoning_trace() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert len(explanation.reasoning_trace) > 0
    assert all(isinstance(line, str) for line in explanation.reasoning_trace)


def test_explanation_has_supporting_assumptions() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert explanation.supporting_assumptions == (ASM,)


def test_explanation_has_a_causal_chain() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert [r.id for r in explanation.causal_chain] == ["r_ab", "r_bc", "r_cd"]


def test_explanation_has_a_dependency_chain() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert len(explanation.dependency_chain) == 3


def test_explanation_has_intervention_history_when_supplied() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="x"
    )
    explanation = generate_explanation(
        _chain(), "d", intervention_history=(intervention,)
    )
    assert explanation.intervention_history == (intervention,)


def test_explanation_intervention_history_defaults_to_empty() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert explanation.intervention_history == ()


def test_explanation_has_affected_entities() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert explanation.affected_entities == ("a", "b", "c", "d")


def test_explanation_has_a_human_readable_narrative() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert isinstance(explanation.narrative, str)
    assert len(explanation.narrative) > 0
    assert "D" in explanation.narrative


def test_explanation_has_a_tree() -> None:
    explanation = generate_explanation(_chain(), "d")
    assert explanation.tree == generate_explanation_tree(_chain(), "d")


def test_explanation_has_all_seven_named_fields() -> None:
    explanation = generate_explanation(_chain(), "d")
    field_names = {f.name for f in explanation.__dataclass_fields__.values()}
    assert field_names == {
        "reasoning_trace",
        "supporting_assumptions",
        "causal_chain",
        "dependency_chain",
        "intervention_history",
        "affected_entities",
        "narrative",
        "tree",
    }


# --- an entity with no recorded cause --------------------------------------------------------


def test_explanation_of_an_originating_cause_has_no_causal_chain() -> None:
    explanation = generate_explanation(_chain(), "a")
    assert explanation.causal_chain == ()
    assert explanation.supporting_assumptions == ()


def test_explanation_of_an_originating_cause_still_has_a_narrative() -> None:
    explanation = generate_explanation(_chain(), "a")
    assert "no recorded cause" in explanation.narrative.lower()


def test_explanation_of_an_originating_cause_affected_entities_is_just_itself() -> None:
    explanation = generate_explanation(_chain(), "a")
    assert explanation.affected_entities == ("a",)


# --- causal loops in full explanations --------------------------------------------------------


def test_explanation_on_a_three_cycle_terminates() -> None:
    explanation = generate_explanation(_three_cycle(), "a")
    assert isinstance(explanation, Explanation)


def test_explanation_on_a_three_cycle_includes_every_relation_in_the_loop() -> None:
    """A pure cycle has no *originating* (no-incoming) cause, so
    `backward_cause_tracing` alone would find nothing -- `causal_chain`
    is instead derived from the `ExplanationTree` itself, which does
    walk into the loop before pruning, so every relation the loop
    passes through is still correctly reported."""
    explanation = generate_explanation(_three_cycle(), "a")
    assert {r.id for r in explanation.causal_chain} == {"r_ab", "r_bc", "r_ca"}


def test_explanation_on_a_three_cycle_includes_every_entity_in_the_loop() -> None:
    explanation = generate_explanation(_three_cycle(), "a")
    assert explanation.affected_entities == ("a", "b", "c")


def test_explanation_on_a_three_cycle_narrative_mentions_the_loop() -> None:
    explanation = generate_explanation(_three_cycle(), "a")
    assert "loop" in explanation.narrative.lower()


def test_explanation_on_a_three_cycle_reasoning_trace_mentions_the_loop() -> None:
    explanation = generate_explanation(_three_cycle(), "a")
    assert any("loop" in line.lower() for line in explanation.reasoning_trace)


def test_explanation_on_a_self_loop_terminates() -> None:
    explanation = generate_explanation(_self_loop(), "a")
    assert explanation.affected_entities == ("a",)


# --- reproducibility ----------------------------------------------------------------------------


def test_explanation_is_deterministic() -> None:
    assert generate_explanation(_chain(), "d") == generate_explanation(_chain(), "d")


def test_explanation_is_reproducible_across_separate_models_with_the_same_content() -> (
    None
):
    """Two independently-built models with identical content produce
    identical explanations -- reproducibility, not just idempotence
    against the same object."""
    assert generate_explanation(_chain(), "d") == generate_explanation(_chain(), "d")


def test_explanation_raises_for_unknown_entity() -> None:
    with pytest.raises(UnknownEntityError):
        generate_explanation(_chain(), "nope")


def test_explanation_is_frozen() -> None:
    explanation = generate_explanation(_chain(), "d")
    with pytest.raises(AttributeError):
        explanation.narrative = "z"  # type: ignore[misc]


def test_explanation_node_is_frozen() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    with pytest.raises(AttributeError):
        tree.root.entity_id = "z"  # type: ignore[misc]


def test_explanation_tree_is_frozen() -> None:
    tree = generate_explanation_tree(_chain(), "d")
    with pytest.raises(AttributeError):
        tree.root = tree.root  # type: ignore[misc]
