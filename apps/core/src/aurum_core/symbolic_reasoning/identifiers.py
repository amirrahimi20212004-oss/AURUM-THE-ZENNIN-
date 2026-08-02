"""Content-address identifiers (`docs/78` §15, ADR-0062) -- built on
`edge_intelligence.identifiers.derive_identifier`, the platform-wide
content-addressing primitive every milestone since M55 has reused.

**Not structurally required**, unlike M55-M59's own registries: a
frozen `Fact`/`Rule` already has natural, content-based
`__eq__`/`__hash__` from its own fields, so nothing in this package
needs a separate string id to detect duplicates or key a lookup.
These exist only for callers that want a short, stable, human-loggable
label for a fact or rule -- a log line, an external cross-reference --
instead of the full dataclass repr.
"""

from aurum_core.edge_intelligence.identifiers import derive_identifier
from aurum_core.symbolic_reasoning.relations import Fact, Relation
from aurum_core.symbolic_reasoning.rules import Rule
from aurum_core.symbolic_reasoning.terms import Variable


def derive_fact_id(fact: Fact) -> str:
    """`docs/78` §15. A stable content address for `fact`, over its
    predicate name, arity, and every (ground) term name in order."""
    return derive_identifier("fact", *_relation_components(fact.relation))


def derive_rule_id(rule: Rule) -> str:
    """`docs/78` §15. A stable content address for `rule`, over its
    own name, its head, and every body relation in order -- two rules
    with the same name but a different head or body never collide."""
    body_components = tuple(
        component
        for relation in rule.body
        for component in _relation_components(relation)
    )
    return derive_identifier(
        "rule", rule.name, *_relation_components(rule.head), *body_components
    )


def _relation_components(relation: Relation) -> tuple[str, ...]:
    """A `Variable` and an `Entity` sharing the same `name` must not
    collapse onto the same identifier component -- `?`-prefix every
    `Variable` name to disambiguate. `Fact` relations never actually
    contain a `Variable` (`Fact.__post_init__` already enforces that),
    so this branch is only ever exercised by `derive_rule_id`; sharing
    one helper for both keeps `derive_fact_id`/`derive_rule_id` from
    duplicating the same term-to-string logic."""
    term_components = tuple(
        f"?{term.name}" if isinstance(term, Variable) else term.name
        for term in relation.terms
    )
    return (relation.predicate.name, str(relation.predicate.arity), *term_components)
