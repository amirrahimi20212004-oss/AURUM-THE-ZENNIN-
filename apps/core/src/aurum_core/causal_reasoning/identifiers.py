"""Content-address identifiers (`docs/80` §19, ADR-0064) -- built on
`edge_intelligence.identifiers.derive_identifier`, the platform-wide
content-addressing primitive every milestone since M55 has reused.

Needed specifically because `aurum_core.symbolic_reasoning`'s own
`Fact`/`Rule` carry no string id of their own -- content-based equality
only, per `symbolic_reasoning.identifiers`'s own docstring -- so
`adapters/symbolic_reasoning.py` needs a deterministic way to mint a
`Cause`/`Assumption`/`CausalRelation` id from one. `adapters/
knowledge_graph_engine.py` needs no equivalent: `Node.id`/`Edge.id` are
already stable, caller-assigned identities, and are reused directly,
never re-derived.
"""

from aurum_core.edge_intelligence.identifiers import derive_identifier


def derive_entity_id(*, label: str) -> str:
    """`docs/80` §19. A stable content address for a `Cause`/`Effect`
    minted from something with no native string id of its own (e.g. a
    `symbolic_reasoning.Relation`'s own rendered label)."""
    return derive_identifier("cse", label)


def derive_assumption_id(*, description: str) -> str:
    """`docs/80` §19. A stable content address for an `Assumption`
    minted from something with no native string id of its own (e.g. a
    `symbolic_reasoning.Fact`, treated as an active assumption)."""
    return derive_identifier("asm", description)


def derive_relation_id(*, cause_id: str, effect_id: str, mechanism: str) -> str:
    """`docs/80` §19. A stable content address for a `CausalRelation`
    minted from something with no native string id of its own (e.g. a
    `symbolic_reasoning.Rule`, treated as one causal step per body
    relation)."""
    return derive_identifier("crl", cause_id, effect_id, mechanism)
