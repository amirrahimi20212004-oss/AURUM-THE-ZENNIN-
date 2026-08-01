"""The DomainModel (`docs/77` §8, ADR-0061) -- an immutable
representation of a real-world system: what it is, which quantities
it reasons over, how those quantities relate, what limits apply, and
where the whole thing came from.

**Composition, not computation.** This module's only job is to prove a
caller-supplied set of variables/equations/constraints is internally
consistent -- every equation's and constraint's own variable references
resolve to a variable this model actually declares, and the model's own
declared `inputs`/`outputs` do too. It does not evaluate anything
(`executor.py`'s job) and does not explain anything (`explanation.py`'s
job).
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.domain_models.constraints import Constraint
from aurum_core.domain_models.equations import Equation
from aurum_core.domain_models.identifiers import derive_domain_model_id
from aurum_core.domain_models.variables import Variable

_ZERO = Decimal("0")
_ONE = Decimal("1")


class InvalidDomainModelError(ValueError):
    """Raised when a caller-supplied `DomainModel` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class DomainModel:
    """One immutable domain model. `order=True` sorts by
    `(identifier, name, domain_model_id)`, so a caller-supplied,
    unordered model set (e.g. `registry.enumerate()`) always has one
    stable, reproducible order."""

    identifier: str
    name: str
    description: str
    variables: tuple[Variable, ...]
    equations: tuple[Equation, ...]
    assumptions: tuple[str, ...]
    constraints: tuple[Constraint, ...]
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    provenance: str
    confidence: Decimal
    domain_model_id: str = ""
    """Populated by `build_domain_model` -- see `Variable.variable_id`'s
    identical convention."""


def _variable_identifiers(variables: tuple[Variable, ...]) -> frozenset[str]:
    return frozenset(v.identifier for v in variables)


def validate_domain_model(model: DomainModel) -> DomainModel:
    """`docs/77` §8. Raises rather than repairing -- a `DomainModel`
    that passes this function is guaranteed internally consistent for
    every downstream consumer (`registry.py`, `executor.py`,
    `explanation.py`) to rely on without re-checking."""
    if not model.identifier.strip():
        raise InvalidDomainModelError("identifier must not be empty")
    if not model.name.strip():
        raise InvalidDomainModelError("name must not be empty")
    if not model.description.strip():
        raise InvalidDomainModelError("description must not be empty")
    if not model.provenance.strip():
        raise InvalidDomainModelError("provenance must not be empty")
    if len(model.variables) == 0:
        raise InvalidDomainModelError("variables must contain at least one Variable")
    if not (_ZERO <= model.confidence <= _ONE):
        raise InvalidDomainModelError(
            f"confidence must be within [0, 1], got {model.confidence}"
        )

    variable_ids = [v.identifier for v in model.variables]
    if len(set(variable_ids)) != len(variable_ids):
        raise InvalidDomainModelError(
            "variables must not declare duplicate identifiers"
        )
    known_variables = _variable_identifiers(model.variables)

    equation_ids = [e.identifier for e in model.equations]
    if len(set(equation_ids)) != len(equation_ids):
        raise InvalidDomainModelError(
            "equations must not declare duplicate identifiers"
        )
    produced_by: dict[str, str] = {}
    for equation in model.equations:
        unknown = (set(equation.inputs) | set(equation.outputs)) - known_variables
        if unknown:
            raise InvalidDomainModelError(
                f"equation {equation.identifier!r} references undeclared "
                f"variable(s) {sorted(unknown)}"
            )
        for output in equation.outputs:
            if output in produced_by:
                raise InvalidDomainModelError(
                    f"variable {output!r} is produced by both equation "
                    f"{produced_by[output]!r} and {equation.identifier!r} — a "
                    "variable must have at most one producing equation"
                )
            produced_by[output] = equation.identifier

    constraint_ids = [c.identifier for c in model.constraints]
    if len(set(constraint_ids)) != len(constraint_ids):
        raise InvalidDomainModelError(
            "constraints must not declare duplicate identifiers"
        )
    for constraint in model.constraints:
        unknown = set(constraint.variables) - known_variables
        if unknown:
            raise InvalidDomainModelError(
                f"constraint {constraint.identifier!r} references undeclared "
                f"variable(s) {sorted(unknown)}"
            )

    unknown_inputs = set(model.inputs) - known_variables
    if unknown_inputs:
        raise InvalidDomainModelError(
            f"inputs reference undeclared variable(s) {sorted(unknown_inputs)}"
        )
    unknown_outputs = set(model.outputs) - known_variables
    if unknown_outputs:
        raise InvalidDomainModelError(
            f"outputs reference undeclared variable(s) {sorted(unknown_outputs)}"
        )
    overlap = set(model.inputs) & set(model.outputs)
    if overlap:
        raise InvalidDomainModelError(
            f"inputs and outputs must not overlap, both contain {sorted(overlap)}"
        )
    return model


def build_domain_model(
    *,
    identifier: str,
    name: str,
    description: str,
    variables: tuple[Variable, ...],
    equations: tuple[Equation, ...] = (),
    assumptions: tuple[str, ...] = (),
    constraints: tuple[Constraint, ...] = (),
    inputs: tuple[str, ...] = (),
    outputs: tuple[str, ...] = (),
    provenance: str,
    confidence: Decimal,
) -> DomainModel:
    """`docs/77` §8. The one constructor every caller should use --
    sorts every component tuple into its own canonical order before
    deriving `domain_model_id`, so the same model declared with its
    components listed in a different order derives the same id, and
    validates in one step."""
    sorted_variables = tuple(sorted(variables))
    return validate_domain_model(
        DomainModel(
            identifier=identifier,
            name=name,
            description=description,
            variables=sorted_variables,
            equations=tuple(sorted(equations)),
            assumptions=tuple(assumptions),
            constraints=tuple(sorted(constraints)),
            inputs=tuple(sorted(inputs)),
            outputs=tuple(sorted(outputs)),
            provenance=provenance,
            confidence=confidence,
            domain_model_id=derive_domain_model_id(
                identifier=identifier,
                name=name,
                variable_ids=tuple(v.identifier for v in sorted_variables),
            ),
        )
    )


def variable_by_identifier(model: DomainModel, *, identifier: str) -> Variable:
    """`docs/77` §8. Raises `KeyError` for an unknown identifier --
    every caller of this function has already been through
    `validate_domain_model`, so a genuinely missing variable here is a
    programming error, not a data problem to tolerate."""
    for variable in model.variables:
        if variable.identifier == identifier:
            return variable
    raise KeyError(f"no variable {identifier!r} declared in model {model.identifier!r}")
