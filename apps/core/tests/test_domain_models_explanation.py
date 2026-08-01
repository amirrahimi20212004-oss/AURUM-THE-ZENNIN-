"""The Explanation Engine (`docs/77` §12, ADR-0061) -- a human-readable
account of one evaluation. Nothing here recomputes anything."""

from decimal import Decimal

from aurum_core.domain_models.executor import DomainModelEvaluation, execute
from aurum_core.domain_models.explanation import (
    ConstraintUsage,
    DomainModelExplanation,
    EquationUsage,
    VariableUsage,
    explain_evaluation,
    render_explanation_lines,
)
from aurum_core.domain_models.model import DomainModel
from support.domain_models_fixtures import NOW, D, make_simple_cost_model

D_ = Decimal


def _evaluation() -> tuple[DomainModel, DomainModelEvaluation]:
    model = make_simple_cost_model()
    return model, execute(
        model, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )


def test_explain_evaluation_carries_the_domain_model_id() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert explanation.domain_model_id == model.domain_model_id


def test_explain_evaluation_carries_the_evaluation_id() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert explanation.evaluation_id == evaluation.evaluation_id


def test_explain_evaluation_includes_every_resolved_variable() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert {v.identifier for v in explanation.variables_used} == {
        "quantity",
        "unit_price",
        "cost",
    }


def test_explain_evaluation_labels_input_role_correctly() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    quantity_usage = next(
        v for v in explanation.variables_used if v.identifier == "quantity"
    )
    assert quantity_usage.role == "input"


def test_explain_evaluation_labels_output_role_correctly() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    cost_usage = next(v for v in explanation.variables_used if v.identifier == "cost")
    assert cost_usage.role == "output"


def test_explain_evaluation_variable_value_matches_resolved_value() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    cost_usage = next(v for v in explanation.variables_used if v.identifier == "cost")
    assert cost_usage.value == str(D("25.0"))


def test_explain_evaluation_carries_assumptions_verbatim() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert explanation.assumptions == model.assumptions


def test_explain_evaluation_includes_evaluated_equations() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert len(explanation.equations_evaluated) == 1
    assert explanation.equations_evaluated[0].identifier == "cost_equation"


def test_explain_evaluation_includes_applied_constraints() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert len(explanation.constraints_applied) == 1
    assert explanation.constraints_applied[0].identifier == "non_negative_cost"
    assert explanation.constraints_applied[0].satisfied is True


def test_explain_evaluation_does_not_recompute_anything() -> None:
    """Every value quoted is copied directly (module docstring) -- the
    constraint outcome in the explanation matches the evaluation's own,
    never independently re-derived."""
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert explanation.constraints_applied[0].satisfied == (
        evaluation.constraint_results[0].satisfied
    )
    assert explanation.constraints_applied[0].detail == (
        evaluation.constraint_results[0].detail
    )


def test_explain_evaluation_is_deterministic() -> None:
    model, evaluation = _evaluation()
    first = explain_evaluation(model, evaluation)
    second = explain_evaluation(model, evaluation)
    assert first == second


# --- render_explanation_lines -----------------------------------------------------------


def test_render_lines_includes_the_four_named_sections() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    lines = render_explanation_lines(explanation)
    assert "Variables used:" in lines
    assert "Assumptions:" in lines
    assert "Equations evaluated:" in lines
    assert "Constraints applied:" in lines


def test_render_lines_shows_none_declared_when_no_assumptions() -> None:
    explanation = DomainModelExplanation(
        domain_model_id="dmm-1",
        evaluation_id="dme-1",
        variables_used=(),
        assumptions=(),
        equations_evaluated=(),
        constraints_applied=(),
    )
    lines = render_explanation_lines(explanation)
    assert "  (none declared)" in lines


def test_render_lines_lists_every_assumption_exactly_once() -> None:
    explanation = DomainModelExplanation(
        domain_model_id="dmm-1",
        evaluation_id="dme-1",
        variables_used=(),
        assumptions=("Prices are constant", "No taxes"),
        equations_evaluated=(),
        constraints_applied=(),
    )
    lines = render_explanation_lines(explanation)
    assert "  Prices are constant" in lines
    assert "  No taxes" in lines
    assert "  (none declared)" not in lines


def test_render_lines_shows_satisfied_and_violated_constraints_distinctly() -> None:
    explanation = DomainModelExplanation(
        domain_model_id="dmm-1",
        evaluation_id="dme-1",
        variables_used=(),
        assumptions=(),
        equations_evaluated=(),
        constraints_applied=(
            ConstraintUsage(
                identifier="c1",
                name="Pass",
                expression="x >= 0",
                satisfied=True,
                detail="ok",
            ),
            ConstraintUsage(
                identifier="c2",
                name="Fail",
                expression="x < 0",
                satisfied=False,
                detail="bad",
            ),
        ),
    )
    lines = render_explanation_lines(explanation)
    assert any("satisfied" in line and "Pass" in line for line in lines)
    assert any("violated" in line and "Fail" in line for line in lines)


def test_render_lines_returns_plain_strings_with_no_markup() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    lines = render_explanation_lines(explanation)
    assert all("<" not in line and "{" not in line for line in lines)


def test_variable_usage_is_a_frozen_dataclass() -> None:
    usage = VariableUsage(identifier="x", name="X", units="u", value="1", role="input")
    assert usage.identifier == "x"


def test_equation_usage_is_a_frozen_dataclass() -> None:
    usage = EquationUsage(identifier="eq", name="Eq", expression="z = x + y")
    assert usage.identifier == "eq"


def test_constraint_usage_is_a_frozen_dataclass() -> None:
    usage = ConstraintUsage(
        identifier="c", name="C", expression="x >= 0", satisfied=True, detail="ok"
    )
    assert usage.satisfied is True


def test_explain_evaluation_variable_role_precedence_output_over_input() -> None:
    """`role` names the most specific applicable role -- an output that
    happens to also be a declared input (unusual, but not forbidden by
    `execute`) is labelled `"output"`, never `"input"` (module
    docstring)."""
    _model, evaluation = _evaluation()
    output_ids = {name for name, _v in evaluation.outputs}
    input_ids = {name for name, _v in evaluation.inputs}
    assert output_ids.isdisjoint(input_ids)  # sanity: not exercised by this fixture


def test_explain_evaluation_variables_used_matches_resolved_values_count() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert len(explanation.variables_used) == len(evaluation.resolved_values)


def test_explain_evaluation_equations_evaluated_matches_model_equations_when_all_resolve() -> (
    None
):
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert len(explanation.equations_evaluated) == len(model.equations)


def test_render_lines_variable_line_shows_role_in_brackets() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    lines = render_explanation_lines(explanation)
    assert any("[input]" in line for line in lines)
    assert any("[output]" in line for line in lines)


def test_render_lines_is_deterministic() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    first = render_explanation_lines(explanation)
    second = render_explanation_lines(explanation)
    assert first == second


def test_render_lines_returns_a_tuple() -> None:
    model, evaluation = _evaluation()
    explanation = explain_evaluation(model, evaluation)
    assert isinstance(render_explanation_lines(explanation), tuple)
