"""The Equation (`docs/77` §6, ADR-0061) -- a deterministic
relationship between variables.

**Exactly one output.** `EquationEvaluator.__call__` (`protocols.py`)
returns a single `Decimal` -- `outputs` is a `tuple[str, ...]` (matching
the instruction's own "variables"/"equations" plural-tuple shapes
throughout this package) but is constrained to exactly one entry, so
`executor.py`'s fixed-point resolver can always bind the evaluator's
one return value to the one output it produces without ambiguity. A
model expressing "this equation computes two things" is two equations.


**"Initial implementation may remain symbolic. No symbolic algebra
required"** is read literally: `expression` is a caller-supplied,
human-readable string (`"cost = quantity * unit_price"`) carried purely
for `explanation.py` to render -- this module never parses it, never
evaluates it, never checks it against `evaluator`'s actual behaviour.
The real computation is `evaluator`, a plain Python callable satisfying
`protocols.EquationEvaluator`. This milestone supplies no concrete
equations of its own (a domain-agnostic infrastructure milestone
provides the seam, not the science -- ADR-0061 Context); a future
domain-specific milestone supplies both the expression and the
evaluator together, and this module guarantees neither drifts silently
out of sync with the other -- only that both are present and
internally consistent (`inputs`/`outputs` name real, distinct
variables).
"""

from dataclasses import dataclass, field

from aurum_core.domain_models.identifiers import derive_equation_id
from aurum_core.domain_models.protocols import EquationEvaluator


class InvalidEquationError(ValueError):
    """Raised when a caller-supplied `Equation` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Equation:
    """One deterministic relationship. `order=True` sorts by every
    field except `evaluator` (declaration order:
    `identifier`/`name`/`description`/`expression`/`inputs`/
    `outputs`/`equation_id`), so a caller-supplied, unordered equation
    set always has one stable, reproducible order.

    `evaluator` is excluded from both equality and ordering
    (`compare=False`) -- plain Python functions do not support `<`,
    so leaving it comparable would raise `TypeError` the moment two
    equations ever tied on every other field during a sort. This also
    matches `identifiers.derive_equation_id`'s own scope, which hashes
    the declared shape (identifier/expression/inputs/outputs), never
    the evaluator implementation: two `Equation`s with identical
    declared shape are the same equation for this package's purposes,
    regardless of which Python object happens to implement it.
    """

    identifier: str
    name: str
    description: str
    expression: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    evaluator: EquationEvaluator = field(compare=False)
    equation_id: str = ""
    """Populated by `build_equation` -- see `Variable.variable_id`'s
    identical convention."""


def validate_equation(equation: Equation) -> Equation:
    """`docs/77` §6. Raises rather than repairing."""
    if not equation.identifier.strip():
        raise InvalidEquationError("identifier must not be empty")
    if not equation.name.strip():
        raise InvalidEquationError("name must not be empty")
    if not equation.expression.strip():
        raise InvalidEquationError("expression must not be empty")
    if len(equation.inputs) == 0:
        raise InvalidEquationError(
            "inputs must contain at least one variable identifier"
        )
    if len(equation.outputs) != 1:
        raise InvalidEquationError(
            "outputs must contain exactly one variable identifier — "
            "EquationEvaluator returns a single Decimal (module docstring)"
        )
    if len(set(equation.inputs)) != len(equation.inputs):
        raise InvalidEquationError(
            "inputs must not contain duplicate variable identifiers"
        )
    overlap = set(equation.inputs) & set(equation.outputs)
    if overlap:
        raise InvalidEquationError(
            f"inputs and outputs must not overlap, both contain {sorted(overlap)}"
        )
    return equation


def build_equation(
    *,
    identifier: str,
    name: str,
    description: str,
    expression: str,
    inputs: tuple[str, ...],
    outputs: tuple[str, ...],
    evaluator: EquationEvaluator,
) -> Equation:
    """`docs/77` §6. `inputs`/`outputs` are sorted before the id is
    derived, so the same equation declared with its inputs listed in a
    different order still derives the same `equation_id`."""
    sorted_inputs = tuple(sorted(inputs))
    sorted_outputs = tuple(sorted(outputs))
    return validate_equation(
        Equation(
            identifier=identifier,
            name=name,
            description=description,
            expression=expression,
            inputs=sorted_inputs,
            outputs=sorted_outputs,
            evaluator=evaluator,
            equation_id=derive_equation_id(
                identifier=identifier,
                expression=expression,
                inputs=sorted_inputs,
                outputs=sorted_outputs,
            ),
        )
    )
