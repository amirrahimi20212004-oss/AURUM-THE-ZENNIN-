"""The Constraint (`docs/77` §7, ADR-0061) -- a physical, mathematical
or logical limit a `DomainModel` must respect.

`kind` is a deliberately **open** `str`, the same "open, documented,
not enforced" precedent `variables.DataType` uses -- the instruction's
own four examples (conservation, accounting identities, capacity
limits, physical constraints) are illustrative, not exhaustive.
`KNOWN_CONSTRAINT_KINDS` documents them for reference only.

Like `Equation`, this milestone supplies no concrete constraints of its
own -- `checker` is supplied by a future domain-specific milestone,
this module only guarantees it is present and internally consistent.
"""

from dataclasses import dataclass, field

from aurum_core.domain_models.identifiers import derive_constraint_id
from aurum_core.domain_models.protocols import ConstraintChecker

ConstraintKind = str

KNOWN_CONSTRAINT_KINDS: tuple[str, ...] = (
    "accounting_identity",
    "capacity_limit",
    "conservation",
    "physical_bound",
)
"""Documentation only -- `Constraint.kind` accepts any non-empty string
(module docstring)."""


class InvalidConstraintError(ValueError):
    """Raised when a caller-supplied `Constraint` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Constraint:
    """One limit. `order=True` sorts by every field except `checker`
    (`compare=False`, the identical reason `Equation.evaluator` excludes
    itself -- plain functions do not support `<`)."""

    identifier: str
    name: str
    description: str
    kind: ConstraintKind
    expression: str
    variables: tuple[str, ...]
    checker: ConstraintChecker = field(compare=False)
    constraint_id: str = ""
    """Populated by `build_constraint` -- see `Variable.variable_id`'s
    identical convention."""


def validate_constraint(constraint: Constraint) -> Constraint:
    """`docs/77` §7. Raises rather than repairing."""
    if not constraint.identifier.strip():
        raise InvalidConstraintError("identifier must not be empty")
    if not constraint.name.strip():
        raise InvalidConstraintError("name must not be empty")
    if not constraint.kind.strip():
        raise InvalidConstraintError("kind must not be empty")
    if not constraint.expression.strip():
        raise InvalidConstraintError("expression must not be empty")
    if len(constraint.variables) == 0:
        raise InvalidConstraintError(
            "variables must contain at least one variable identifier"
        )
    if len(set(constraint.variables)) != len(constraint.variables):
        raise InvalidConstraintError(
            "variables must not contain duplicate variable identifiers"
        )
    return constraint


def build_constraint(
    *,
    identifier: str,
    name: str,
    description: str,
    kind: ConstraintKind,
    expression: str,
    variables: tuple[str, ...],
    checker: ConstraintChecker,
) -> Constraint:
    """`docs/77` §7. `variables` is sorted before the id is derived, the
    same order-independence `equations.build_equation` establishes."""
    sorted_variables = tuple(sorted(variables))
    return validate_constraint(
        Constraint(
            identifier=identifier,
            name=name,
            description=description,
            kind=kind,
            expression=expression,
            variables=sorted_variables,
            checker=checker,
            constraint_id=derive_constraint_id(
                identifier=identifier, kind=kind, expression=expression
            ),
        )
    )
