"""`Rule` (`docs/78` §7, ADR-0062) -- a Horn-clause-shaped inference
step: `head :- body`. `body` is a conjunction (every relation must
hold for `head` to be derived); `head` is the single relation the rule
concludes. A `Rule` is pure data -- no embedded callable, deliberately
(the callable-field dataclass-ordering hazard `aurum_protocol_readonly_
gotcha.md` records for Milestone 59 does not apply here because there
is nothing here to compare that way). "Rules are pure functions" (the
milestone's own words) describes how a `Rule` is *evaluated* by
`rule_engine.py`, not its own shape.
"""

from dataclasses import dataclass

from aurum_core.symbolic_reasoning.relations import Relation, relation_variables
from aurum_core.symbolic_reasoning.terms import Variable


class InvalidRuleError(ValueError):
    """Raised when a caller-supplied `Rule` is internally inconsistent
    -- never silently repaired. Covers an empty name, an empty body,
    and an unsafe rule (a head `Variable` the body never binds)."""


_MIN_BODY_LENGTH = 1


@dataclass(frozen=True, slots=True, kw_only=True)
class Rule:
    """One inference step. `name` identifies the rule for explanation
    rendering and canonical ordering (`rule_sort_key`); it is not
    required to be globally unique by this type alone -- `KnowledgeBase`
    enforces uniqueness, since only it knows the full rule set."""

    name: str
    head: Relation
    body: tuple[Relation, ...]

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidRuleError("Rule name must not be empty")
        if len(self.body) < _MIN_BODY_LENGTH:
            raise InvalidRuleError(
                f"Rule {self.name!r} must have at least one body relation "
                "(a rule with no body is a Fact, not a Rule)"
            )
        head_variables = set(relation_variables(self.head))
        body_variables: set[Variable] = set()
        for relation in self.body:
            body_variables.update(relation_variables(relation))
        unsafe_variables = head_variables - body_variables
        if unsafe_variables:
            unsafe_names = sorted(variable.name for variable in unsafe_variables)
            raise InvalidRuleError(
                f"Rule {self.name!r} is unsafe: head variable(s) "
                f"{unsafe_names} do not appear in any body relation"
            )


def rule_sort_key(rule: Rule) -> str:
    """`docs/78` §7. The canonical order rules fire in, independent of
    the order they were added to a `KnowledgeBase` -- so that two
    knowledge bases built from the same rule *set* in different
    insertion orders still infer in the same order and produce
    byte-identical explanation traces. Sorting by `name` alone is
    sufficient because `KnowledgeBase` rejects duplicate rule names."""
    return rule.name


def build_rule(name: str, head: Relation, *body: Relation) -> Rule:
    """`docs/78` §7. The one constructor every caller should use --
    validates name, non-empty body, and rule safety in one step."""
    return Rule(name=name, head=head, body=body)
