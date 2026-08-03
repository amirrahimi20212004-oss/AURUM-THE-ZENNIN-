"""One-directional bridge from `aurum_core.symbolic_reasoning`'s own
`KnowledgeBase` into this package's `Assumption`/`CausalRelation`
shapes (`docs/80` §20, ADR-0064). `symbolic_reasoning` does not import
`causal_reasoning` back.

`Fact`/`Rule`/`Relation` carry no native string id of their own
(content-based equality only, per `symbolic_reasoning.identifiers`'s
own docstring) -- ids here are minted via `identifiers.
derive_assumption_id`/`derive_entity_id`/`derive_relation_id`, this
package's own content-addressing.

**Interpretive choice, disclosed here rather than left implicit**: a
`Fact` becomes an `Assumption` ("this ground fact currently holds" is
treated as an active precondition); a `Rule`'s body relations each
become one `CausalRelation` into the rule's own head, with the rule's
own `name` as `mechanism`. This is a structural bridge, not a claim
that logical entailment *is* causation -- the milestone's own
"structural consequences only" discipline applies here as much as
anywhere else in this package.

`CausalRelation.assumption_ids` is deliberately left empty by
`rule_to_causal_relations`: deciding which `Assumption`s a given
`Rule`'s own validity depends on would require matching a body
relation's own rendered label against a `Fact`'s, which is exactly the
kind of fuzzy/implicit inference this platform's Determinism
discipline forbids (mirrors `domain_models.adapters.
research_intelligence`'s own explicit refusal to fuzzy-match, Milestone
61). A caller who wants that link makes it explicitly, by constructing
their own `CausalRelation` via `relations.build_causal_relation` with
an `assumption_ids` tuple of their own choosing.
"""

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.identifiers import (
    derive_assumption_id,
    derive_entity_id,
    derive_relation_id,
)
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.relations import CausalRelation, build_causal_relation
from aurum_core.symbolic_reasoning.knowledge_base import KnowledgeBase
from aurum_core.symbolic_reasoning.relations import Fact, Relation
from aurum_core.symbolic_reasoning.rules import Rule
from aurum_core.symbolic_reasoning.terms import Entity


def _relation_label(relation: Relation) -> str:
    """A deterministic, human-readable label for a `Relation` --
    predicate name applied to its own term names, e.g.
    `"parent(socrates, sophroniscus)"` for a ground `Fact`'s relation,
    or `"raining(?x)"` for a `Rule`'s own (necessarily non-ground) body
    or head relation. **Every term is included**, `Variable`s
    `?`-prefixed to disambiguate from an `Entity` of the same name
    (mirrors `symbolic_reasoning.identifiers`'s own `_relation_
    components` convention) -- dropping `Variable` terms would collapse
    every arity-matched rule body for the same predicate onto one
    identical label (e.g. every `raining(?x)` rendering as bare
    `"raining()"`, however many distinct rules actually use it)."""
    term_names = ", ".join(
        term.name if isinstance(term, Entity) else f"?{term.name}"
        for term in relation.terms
    )
    return f"{relation.predicate.name}({term_names})"


def fact_to_assumption(fact: Fact) -> Assumption:
    """`docs/80` §20. One `Fact`, treated as one active `Assumption`."""
    label = _relation_label(fact.relation)
    return Assumption(id=derive_assumption_id(description=label), description=label)


def _relation_to_cause(relation: Relation) -> Cause:
    label = _relation_label(relation)
    return Cause(id=derive_entity_id(label=label), label=label)


def rule_to_causal_relations(rule: Rule) -> tuple[CausalRelation, ...]:
    """`docs/80` §20. Every body relation of `rule` becomes one
    `CausalRelation` into `rule`'s own head -- `rule.name` as the
    mechanism, so the resulting model records exactly which rule
    licensed each edge. See the module docstring for why
    `assumption_ids` is left empty."""
    head_effect = as_effect(_relation_to_cause(rule.head))
    relations = []
    for body_relation in rule.body:
        body_cause = _relation_to_cause(body_relation)
        relations.append(
            build_causal_relation(
                id=derive_relation_id(
                    cause_id=body_cause.id,
                    effect_id=head_effect.id,
                    mechanism=rule.name,
                ),
                cause=body_cause,
                effect=head_effect,
                mechanism=rule.name,
            )
        )
    return tuple(relations)


def knowledge_base_to_causal_model(knowledge_base: KnowledgeBase) -> CausalModel:
    """`docs/80` §20. Converts a full `KnowledgeBase` into a
    `CausalModel`: every `Fact` becomes one `Assumption`, every `Rule`
    becomes one `CausalRelation` per body relation, and every entity
    mentioned by any of those relations becomes one model entity."""
    assumptions = tuple(
        fact_to_assumption(fact) for fact in knowledge_base.sorted_facts()
    )
    relations: list[CausalRelation] = []
    for rule in knowledge_base.rules():
        relations.extend(rule_to_causal_relations(rule))
    entities_by_id: dict[str, Cause] = {}
    for relation in relations:
        entities_by_id.setdefault(relation.cause.id, relation.cause)
        entities_by_id.setdefault(
            relation.effect.id,
            Cause(id=relation.effect.id, label=relation.effect.label),
        )
    return build_causal_model(
        entities=tuple(entities_by_id.values()),
        relations=tuple(relations),
        assumptions=assumptions,
    )
