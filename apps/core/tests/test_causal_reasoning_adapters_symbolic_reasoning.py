"""`adapters/symbolic_reasoning.py` (`docs/80` §20, ADR-0064) -- the
one-directional bridge from `symbolic_reasoning.KnowledgeBase` into
`Assumption`/`CausalRelation` shapes."""

from aurum_core.causal_reasoning.adapters.symbolic_reasoning import (
    fact_to_assumption,
    knowledge_base_to_causal_model,
    rule_to_causal_relations,
)
from aurum_core.symbolic_reasoning import (
    Entity,
    Predicate,
    Variable,
    build_fact,
    build_knowledge_base,
    build_relation,
    build_rule,
)

RAINING = Predicate(name="raining", arity=1)
WET_GROUND = Predicate(name="wet_ground", arity=1)
FLOODING = Predicate(name="flooding", arity=1)
TOWN = Entity(name="town")
X = Variable(name="x")

FACT = build_fact(build_relation(RAINING, TOWN))
RULE = build_rule(
    "rain_causes_wet", build_relation(WET_GROUND, X), build_relation(RAINING, X)
)


# --- fact_to_assumption ------------------------------------------------------------------


def test_fact_to_assumption_produces_a_readable_description() -> None:
    assumption = fact_to_assumption(FACT)
    assert assumption.description == "raining(town)"


def test_fact_to_assumption_is_deterministic() -> None:
    assert fact_to_assumption(FACT) == fact_to_assumption(FACT)


def test_fact_to_assumption_id_is_content_addressed() -> None:
    assumption = fact_to_assumption(FACT)
    assert assumption.id.startswith("asm-")


def test_different_facts_produce_different_assumptions() -> None:
    other_fact = build_fact(build_relation(RAINING, Entity(name="city")))
    assert fact_to_assumption(FACT) != fact_to_assumption(other_fact)


# --- rule_to_causal_relations --------------------------------------------------------------


def test_rule_to_causal_relations_produces_one_relation_per_body_relation() -> None:
    relations = rule_to_causal_relations(RULE)
    assert len(relations) == 1


def test_rule_to_causal_relations_mechanism_is_the_rule_name() -> None:
    relations = rule_to_causal_relations(RULE)
    assert relations[0].mechanism == "rain_causes_wet"


def test_rule_to_causal_relations_cause_reflects_the_body_relation() -> None:
    """A `Rule`'s body relation is necessarily non-ground (it uses the
    unbound variable `?x`, never the ground `town` from `FACT`) -- the
    label reflects the variable, not any particular instantiation."""
    relations = rule_to_causal_relations(RULE)
    assert relations[0].cause.label == "raining(?x)"


def test_rule_to_causal_relations_effect_reflects_the_head() -> None:
    relations = rule_to_causal_relations(RULE)
    assert relations[0].effect.label == "wet_ground(?x)"


def test_rule_to_causal_relations_distinguishes_different_variable_bodies() -> None:
    """Two rules with the same predicate/arity body but different
    variable names must not collapse onto the same label -- dropping
    `Variable` terms entirely would have caused exactly that."""
    other_rule = build_rule(
        "rain_causes_wet_alt",
        build_relation(WET_GROUND, Variable(name="z")),
        build_relation(RAINING, Variable(name="z")),
    )
    first = rule_to_causal_relations(RULE)[0]
    second = rule_to_causal_relations(other_rule)[0]
    assert first.cause.label != second.cause.label


def test_rule_to_causal_relations_leaves_assumption_ids_empty() -> None:
    """Deliberate: linking a rule-derived relation to a specific
    fact-derived assumption would require fuzzy label matching, which
    this platform's Determinism discipline forbids."""
    relations = rule_to_causal_relations(RULE)
    assert relations[0].assumption_ids == ()


def test_rule_to_causal_relations_with_a_multi_relation_body_produces_one_per_relation() -> (
    None
):
    y = Variable(name="y")
    flood_rule = build_rule(
        "combined_causes_flood",
        build_relation(FLOODING, X),
        build_relation(RAINING, X),
        build_relation(WET_GROUND, y),
    )
    relations = rule_to_causal_relations(flood_rule)
    assert len(relations) == 2
    assert {r.mechanism for r in relations} == {"combined_causes_flood"}


def test_rule_to_causal_relations_is_deterministic() -> None:
    assert rule_to_causal_relations(RULE) == rule_to_causal_relations(RULE)


# --- knowledge_base_to_causal_model ----------------------------------------------------------


def test_knowledge_base_to_causal_model_converts_facts_to_assumptions() -> None:
    kb = build_knowledge_base(facts=(FACT,), rules=(RULE,))
    model = knowledge_base_to_causal_model(kb)
    assert len(model.assumptions) == 1
    assert model.assumptions[0].description == "raining(town)"


def test_knowledge_base_to_causal_model_converts_rules_to_relations() -> None:
    kb = build_knowledge_base(facts=(FACT,), rules=(RULE,))
    model = knowledge_base_to_causal_model(kb)
    assert len(model.relations) == 1
    assert model.relations[0].mechanism == "rain_causes_wet"


def test_knowledge_base_to_causal_model_registers_every_mentioned_entity() -> None:
    kb = build_knowledge_base(facts=(FACT,), rules=(RULE,))
    model = knowledge_base_to_causal_model(kb)
    relation = model.relations[0]
    assert model.has_entity(relation.cause.id)
    assert model.has_entity(relation.effect.id)


def test_knowledge_base_to_causal_model_of_an_empty_knowledge_base_is_empty() -> None:
    model = knowledge_base_to_causal_model(build_knowledge_base())
    assert model.entities == ()
    assert model.relations == ()
    assert model.assumptions == ()


def test_knowledge_base_to_causal_model_with_multiple_facts() -> None:
    other_fact = build_fact(build_relation(RAINING, Entity(name="city")))
    kb = build_knowledge_base(facts=(FACT, other_fact))
    model = knowledge_base_to_causal_model(kb)
    assert len(model.assumptions) == 2


def test_knowledge_base_to_causal_model_with_multiple_rules() -> None:
    other_rule = build_rule(
        "wet_causes_flood", build_relation(FLOODING, X), build_relation(WET_GROUND, X)
    )
    kb = build_knowledge_base(rules=(RULE, other_rule))
    model = knowledge_base_to_causal_model(kb)
    assert len(model.relations) == 2


def test_knowledge_base_to_causal_model_is_deterministic() -> None:
    kb = build_knowledge_base(facts=(FACT,), rules=(RULE,))
    assert knowledge_base_to_causal_model(kb) == knowledge_base_to_causal_model(kb)


def test_knowledge_base_to_causal_model_supports_causal_reasoning_algorithms_afterward() -> (
    None
):
    from aurum_core.causal_reasoning.propagation import cause_propagation

    kb = build_knowledge_base(facts=(FACT,), rules=(RULE,))
    model = knowledge_base_to_causal_model(kb)
    relation = model.relations[0]
    steps = cause_propagation(model, relation.cause.id)
    assert steps[0].relation_id == relation.id


def test_knowledge_base_to_causal_model_never_shares_entity_ids_across_unrelated_facts() -> (
    None
):
    other_fact = build_fact(build_relation(RAINING, Entity(name="city")))
    kb = build_knowledge_base(facts=(FACT, other_fact), rules=(RULE,))
    model = knowledge_base_to_causal_model(kb)
    assert len(model.assumptions) == 2
    assert model.assumptions[0].id != model.assumptions[1].id
