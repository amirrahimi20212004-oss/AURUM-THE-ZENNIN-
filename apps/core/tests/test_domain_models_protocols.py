"""The two callable Protocol shapes this engine executes against
(`docs/77` §4, ADR-0061)."""

from collections.abc import Mapping
from decimal import Decimal

from aurum_core.domain_models.protocols import ConstraintChecker, EquationEvaluator


def test_equation_evaluator_is_runtime_checkable() -> None:
    def evaluate(inputs: Mapping[str, Decimal]) -> Decimal:
        return inputs["x"]

    assert isinstance(evaluate, EquationEvaluator)


def test_a_plain_function_satisfying_the_signature_is_an_equation_evaluator() -> None:
    def evaluate(inputs: Mapping[str, Decimal]) -> Decimal:
        return sum(inputs.values(), Decimal("0"))

    assert isinstance(evaluate, EquationEvaluator)
    assert evaluate({"a": Decimal("1"), "b": Decimal("2")}) == Decimal("3")


def test_a_callable_class_can_be_an_equation_evaluator() -> None:
    class Multiplier:
        def __call__(self, inputs: Mapping[str, Decimal]) -> Decimal:
            return inputs["x"] * Decimal("2")

    multiplier = Multiplier()
    assert isinstance(multiplier, EquationEvaluator)
    assert multiplier({"x": Decimal("5")}) == Decimal("10")


def test_a_non_callable_object_does_not_satisfy_equation_evaluator() -> None:
    assert not isinstance(object(), EquationEvaluator)


def test_constraint_checker_is_runtime_checkable() -> None:
    def check(values: Mapping[str, Decimal]) -> bool:
        return values["x"] >= Decimal("0")

    assert isinstance(check, ConstraintChecker)


def test_a_plain_function_satisfying_the_signature_is_a_constraint_checker() -> None:
    def check(values: Mapping[str, Decimal]) -> bool:
        return all(v >= Decimal("0") for v in values.values())

    assert isinstance(check, ConstraintChecker)
    assert check({"a": Decimal("1")}) is True
    assert check({"a": Decimal("-1")}) is False


def test_a_callable_class_can_be_a_constraint_checker() -> None:
    class Bounded:
        def __call__(self, values: Mapping[str, Decimal]) -> bool:
            return values["x"] <= Decimal("100")

    bounded = Bounded()
    assert isinstance(bounded, ConstraintChecker)
    assert bounded({"x": Decimal("50")}) is True


def test_a_non_callable_object_does_not_satisfy_constraint_checker() -> None:
    assert not isinstance(object(), ConstraintChecker)


def test_equation_evaluator_and_constraint_checker_are_distinct_protocols() -> None:
    assert EquationEvaluator is not ConstraintChecker  # type: ignore[comparison-overlap]


def test_equation_evaluator_can_be_a_lambda() -> None:
    evaluate: EquationEvaluator = lambda inputs: inputs["x"] + inputs["y"]  # noqa: E731
    assert isinstance(evaluate, EquationEvaluator)
    assert evaluate({"x": Decimal("1"), "y": Decimal("2")}) == Decimal("3")


def test_constraint_checker_can_be_a_lambda() -> None:
    check: ConstraintChecker = lambda values: len(values) > 0  # noqa: E731
    assert isinstance(check, ConstraintChecker)
    assert check({"x": Decimal("1")}) is True


def test_equation_evaluator_reads_multiple_named_inputs() -> None:
    def evaluate(inputs: Mapping[str, Decimal]) -> Decimal:
        return inputs["a"] * inputs["b"] - inputs["c"]

    assert isinstance(evaluate, EquationEvaluator)
    result = evaluate({"a": Decimal("3"), "b": Decimal("4"), "c": Decimal("2")})
    assert result == Decimal("10")


def test_constraint_checker_reads_multiple_named_values() -> None:
    def check(values: Mapping[str, Decimal]) -> bool:
        return values["low"] <= values["mid"] <= values["high"]

    assert isinstance(check, ConstraintChecker)
    assert (
        check({"low": Decimal("1"), "mid": Decimal("2"), "high": Decimal("3")}) is True
    )
    assert (
        check({"low": Decimal("1"), "mid": Decimal("5"), "high": Decimal("3")}) is False
    )


def test_a_partial_function_can_satisfy_equation_evaluator() -> None:
    from functools import partial

    def scale(factor: Decimal, inputs: Mapping[str, Decimal]) -> Decimal:
        return inputs["x"] * factor

    scaled = partial(scale, Decimal("3"))
    assert isinstance(scaled, EquationEvaluator)
    assert scaled({"x": Decimal("2")}) == Decimal("6")
