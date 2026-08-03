"""Validation (`docs/80` §14, ADR-0064) -- deterministic structural
consistency checks: `validate_assumptions` ("assumption validation")
and `validate_dependency_consistency` ("dependency consistency").
**Neither evaluates whether anything is true** -- only whether
references are internally consistent. No probability, no statistical
estimation.

Both are deliberately *not* redundant with `CausalModel.__post_init__`'s
own referential-integrity checks (which only prove a model's relations
reference assumptions that exist *somewhere* in its registry):
`validate_assumptions` checks relations against a specific *active*
subset of that registry (what a `ReasoningContext` currently has in
force, which may be narrower than the full registry); `validate_
dependency_consistency` cross-checks externally-supplied `Dependency`
claims (e.g. from an adapter) against the model's own ground truth,
neither of which construction-time validation can see.
"""

from dataclasses import dataclass

from aurum_core.causal_reasoning.model import CausalModel
from aurum_core.causal_reasoning.relations import Dependency


@dataclass(frozen=True, slots=True, kw_only=True)
class AssumptionValidationResult:
    """`valid` is `True` only if every relation's own `assumption_ids`
    are all within `active_assumption_ids`. `invalid_relation_ids`
    names the offending relations; `inactive_assumption_ids` the
    specific assumptions that made them so."""

    valid: bool
    invalid_relation_ids: tuple[str, ...]
    inactive_assumption_ids: tuple[str, ...]


def validate_assumptions(
    model: CausalModel, active_assumption_ids: tuple[str, ...]
) -> AssumptionValidationResult:
    """`docs/80` §14. "Assumption validation": which of `model`'s own
    relations depend on an assumption *not* currently in
    `active_assumption_ids` -- e.g. a `ReasoningContext` that has
    deactivated one assumption without removing the relations that
    still declare reliance on it."""
    active = set(active_assumption_ids)
    invalid_relations: set[str] = set()
    inactive_assumptions: set[str] = set()
    for relation in model.relations:
        for assumption_id in relation.assumption_ids:
            if assumption_id not in active:
                invalid_relations.add(relation.id)
                inactive_assumptions.add(assumption_id)
    return AssumptionValidationResult(
        valid=not invalid_relations,
        invalid_relation_ids=tuple(sorted(invalid_relations)),
        inactive_assumption_ids=tuple(sorted(inactive_assumptions)),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class DependencyConsistencyResult:
    """`valid` is `True` only if every supplied `Dependency` resolves
    to a relation the model actually has, whose own `(cause, effect)`
    matches `(depends_on, dependent)` exactly."""

    valid: bool
    inconsistent_dependencies: tuple[Dependency, ...]


def validate_dependency_consistency(
    model: CausalModel, dependencies: tuple[Dependency, ...]
) -> DependencyConsistencyResult:
    """`docs/80` §14. "Dependency consistency": cross-checks
    externally-supplied `dependencies` (e.g. derived by an adapter)
    against `model`'s own ground truth -- a dependency whose
    `relation_id` no longer exists, or whose `(dependent, depends_on)`
    no longer matches that relation's own `(effect, cause)`, is
    reported, never silently trusted."""
    inconsistent = []
    for dependency in dependencies:
        relation = model.relation_by_id(dependency.relation_id)
        if relation is None:
            inconsistent.append(dependency)
            continue
        if (
            relation.cause.id != dependency.depends_on.id
            or relation.effect.id != dependency.dependent.id
        ):
            inconsistent.append(dependency)
    return DependencyConsistencyResult(
        valid=not inconsistent, inconsistent_dependencies=tuple(inconsistent)
    )
