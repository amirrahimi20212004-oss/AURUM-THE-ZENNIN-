"""The Explanation Engine (`docs/77` §12, ADR-0061) -- a human-readable
account of one `DomainModelEvaluation`: which variables were used,
which assumptions the model declares, which equations were evaluated,
and which constraints were applied.

**Nothing here recomputes anything.** Every value quoted is copied
directly from the `DomainModel` and the `DomainModelEvaluation` already
produced -- the same "explain what already happened, never re-derive
it" discipline `research_intelligence.explanation.explain_opportunity`
and `validation_intelligence.explanation.explain_validation` already
establish.
"""

from dataclasses import dataclass

from aurum_core.domain_models.executor import DomainModelEvaluation
from aurum_core.domain_models.model import DomainModel


@dataclass(frozen=True, slots=True, kw_only=True)
class VariableUsage:
    """One variable's own role in an evaluation. `role` is one of
    `"input"`/`"resolved"`/`"output"` -- an output is always also
    resolved, and this field names the most specific role that
    applies, `"output"` taking precedence over `"resolved"` taking
    precedence over `"input"`."""

    identifier: str
    name: str
    units: str
    value: str
    role: str


@dataclass(frozen=True, slots=True, kw_only=True)
class EquationUsage:
    """One equation's own contribution, described without
    re-evaluating it."""

    identifier: str
    name: str
    expression: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ConstraintUsage:
    """One constraint's own outcome, copied from the evaluation's own
    `ConstraintCheckResult`."""

    identifier: str
    name: str
    expression: str
    satisfied: bool
    detail: str


@dataclass(frozen=True, slots=True, kw_only=True)
class DomainModelExplanation:
    """`docs/77` §12. The complete, structured account of one
    evaluation."""

    domain_model_id: str
    evaluation_id: str
    variables_used: tuple[VariableUsage, ...]
    assumptions: tuple[str, ...]
    equations_evaluated: tuple[EquationUsage, ...]
    constraints_applied: tuple[ConstraintUsage, ...]


def _role_for(
    identifier: str, *, inputs: frozenset[str], outputs: frozenset[str]
) -> str:
    if identifier in outputs:
        return "output"
    if identifier in inputs:
        return "input"
    return "resolved"


def explain_evaluation(
    model: DomainModel, evaluation: DomainModelEvaluation
) -> DomainModelExplanation:
    """`docs/77` §12. `model.domain_model_id` and
    `evaluation.domain_model_id` are not cross-checked here -- the
    caller is responsible for passing a matching pair, exactly the
    contract `research_intelligence.ranking.score_opportunity` places
    on its own `population` argument."""
    input_ids = frozenset(name for name, _value in evaluation.inputs)
    output_ids = frozenset(name for name, _value in evaluation.outputs)
    resolved_by_id = dict(evaluation.resolved_values)

    variables_used = tuple(
        VariableUsage(
            identifier=variable.identifier,
            name=variable.name,
            units=variable.units,
            value=str(resolved_by_id[variable.identifier]),
            role=_role_for(variable.identifier, inputs=input_ids, outputs=output_ids),
        )
        for variable in model.variables
        if variable.identifier in resolved_by_id
    )

    equations_evaluated = tuple(
        EquationUsage(
            identifier=equation.identifier,
            name=equation.name,
            expression=equation.expression,
        )
        for equation in model.equations
        if equation.outputs[0] in resolved_by_id
    )

    constraint_by_identifier = {c.identifier: c for c in model.constraints}
    constraints_applied = tuple(
        ConstraintUsage(
            identifier=result.identifier,
            name=constraint.name,
            expression=constraint.expression,
            satisfied=result.satisfied,
            detail=result.detail,
        )
        for result in evaluation.constraint_results
        for constraint in (constraint_by_identifier[result.identifier],)
    )

    return DomainModelExplanation(
        domain_model_id=model.domain_model_id,
        evaluation_id=evaluation.evaluation_id,
        variables_used=variables_used,
        assumptions=model.assumptions,
        equations_evaluated=equations_evaluated,
        constraints_applied=constraints_applied,
    )


def render_explanation_lines(explanation: DomainModelExplanation) -> tuple[str, ...]:
    """`docs/77` §12. Rendering-neutral (plain strings, no markup) -- a
    caller building Markdown/JSON/plain text wraps these, the same
    `research_intelligence.explanation.render_explanation_lines`
    precedent."""
    lines: list[str] = ["Variables used:"]
    lines.extend(
        f"  {v.name} ({v.identifier}) = {v.value} {v.units} [{v.role}]"
        for v in explanation.variables_used
    )
    lines.append("Assumptions:")
    if explanation.assumptions:
        lines.extend(f"  {a}" for a in explanation.assumptions)
    else:
        lines.append("  (none declared)")
    lines.append("Equations evaluated:")
    lines.extend(f"  {e.name}: {e.expression}" for e in explanation.equations_evaluated)
    lines.append("Constraints applied:")
    lines.extend(
        f"  {c.name}: {'satisfied' if c.satisfied else 'violated'} ({c.detail})"
        for c in explanation.constraints_applied
    )
    return tuple(lines)
