"""The Domain Model Executor (`docs/77` §10, ADR-0061) -- evaluates a
`DomainModel` against caller-supplied inputs.

**Deterministic execution only. No optimisation.** `execute` runs every
equation *forward*, exactly once each, in dependency order -- it never
searches for input values that satisfy a target output, never
iterates toward convergence, never guesses. An equation whose inputs
are not yet known (because whatever should have produced them has not
run, or never will) is left unevaluated; if the model's own declared
`outputs` are still unresolved once no further equation can make
progress, `execute` raises rather than returning a partial result.

Constraints are *checked*, never *enforced* -- `execute` reports which
constraints held and which did not, exactly once, over the final
resolved values. It never rejects an execution for a failed
constraint, never adjusts inputs to satisfy one: that would be
optimisation, explicitly out of scope.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from json import dumps

from aurum_core.common.time import require_utc
from aurum_core.domain_models.constraints import Constraint
from aurum_core.domain_models.identifiers import derive_evaluation_id
from aurum_core.domain_models.model import DomainModel, variable_by_identifier
from aurum_core.domain_models.variables import is_within_bounds


class DomainModelExecutionError(ValueError):
    """Raised when `execute` cannot produce a complete result -- a
    required input is missing, an input violates its own variable's
    declared bounds, or the model's own declared outputs cannot all be
    resolved from the equations that ran. Never silently returns a
    partial result."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class ConstraintCheckResult:
    """The outcome of checking one `Constraint` against one
    evaluation's resolved values. `order=True` sorts by
    `(identifier, satisfied, detail)`."""

    identifier: str
    constraint_id: str
    satisfied: bool
    detail: str


@dataclass(frozen=True, slots=True, kw_only=True)
class DomainModelEvaluation:
    """One immutable, pure evaluation of a `DomainModel`. Every value
    tuple is sorted by variable identifier, so the same evaluation
    re-run in a different process always compares equal."""

    evaluation_id: str
    domain_model_id: str
    inputs: tuple[tuple[str, Decimal], ...]
    resolved_values: tuple[tuple[str, Decimal], ...]
    outputs: tuple[tuple[str, Decimal], ...]
    constraint_results: tuple[ConstraintCheckResult, ...]
    evaluated_at: datetime


def _fingerprint_inputs(inputs: tuple[tuple[str, Decimal], ...]) -> str:
    """A stable, order-independent fingerprint over an already-sorted
    `(identifier, value)` sequence -- feeds `identifiers
    .derive_evaluation_id`, which needs one string, not a mapping."""
    return dumps([[k, str(v)] for k, v in inputs], sort_keys=False)


def _check_constraint(
    constraint: Constraint, values: Mapping[str, Decimal]
) -> ConstraintCheckResult:
    satisfied = constraint.checker(values)
    detail = (
        f"{constraint.name} held over {list(constraint.variables)}."
        if satisfied
        else f"{constraint.name} was violated over {list(constraint.variables)}."
    )
    return ConstraintCheckResult(
        identifier=constraint.identifier,
        constraint_id=constraint.constraint_id,
        satisfied=satisfied,
        detail=detail,
    )


def _resolve_equations(
    model: DomainModel, known: dict[str, Decimal]
) -> dict[str, Decimal]:
    """`docs/77` §10. Repeatedly evaluates every equation whose inputs
    are all currently known, adding its output to `known`, until a full
    pass makes no further progress -- a plain, deterministic fixed-point
    iteration, never a search."""
    remaining = list(model.equations)
    progressed = True
    while remaining and progressed:
        progressed = False
        still_remaining = []
        for equation in remaining:
            if all(name in known for name in equation.inputs):
                equation_inputs = {name: known[name] for name in equation.inputs}
                value = equation.evaluator(equation_inputs)
                (output_name,) = equation.outputs
                known[output_name] = value
                progressed = True
            else:
                still_remaining.append(equation)
        remaining = still_remaining
    return known


def execute(
    model: DomainModel,
    inputs: Mapping[str, Decimal],
    *,
    evaluated_at: datetime,
) -> DomainModelEvaluation:
    """`docs/77` §10. Pure: every input is caller-supplied, no clock is
    read, nothing is written. Runs every equation forward exactly once
    each (`_resolve_equations`), then checks every constraint exactly
    once over the final resolved values."""
    require_utc(evaluated_at, field_name="evaluated_at")

    missing = set(model.inputs) - set(inputs)
    if missing:
        raise DomainModelExecutionError(f"missing required input(s) {sorted(missing)}")

    known: dict[str, Decimal] = {}
    for name in model.inputs:
        value = inputs[name]
        variable = variable_by_identifier(model, identifier=name)
        if not is_within_bounds(variable, value):
            raise DomainModelExecutionError(
                f"input {name!r} value {value} violates variable "
                f"{name!r}'s own declared bounds "
                f"[{variable.lower_bound}, {variable.upper_bound}]"
            )
        known[name] = value

    known = _resolve_equations(model, known)

    unresolved_outputs = set(model.outputs) - set(known)
    if unresolved_outputs:
        raise DomainModelExecutionError(
            f"output(s) {sorted(unresolved_outputs)} could not be resolved from "
            "the supplied inputs and this model's own equations"
        )

    constraint_results = tuple(
        sorted(_check_constraint(c, known) for c in model.constraints)
    )

    sorted_inputs = tuple(sorted((name, inputs[name]) for name in model.inputs))
    sorted_resolved = tuple(sorted(known.items()))
    sorted_outputs = tuple(sorted((name, known[name]) for name in model.outputs))

    return DomainModelEvaluation(
        evaluation_id=derive_evaluation_id(
            domain_model_id=model.domain_model_id,
            inputs_fingerprint=_fingerprint_inputs(sorted_inputs),
            evaluated_at=evaluated_at.isoformat(),
        ),
        domain_model_id=model.domain_model_id,
        inputs=sorted_inputs,
        resolved_values=sorted_resolved,
        outputs=sorted_outputs,
        constraint_results=constraint_results,
        evaluated_at=evaluated_at,
    )
