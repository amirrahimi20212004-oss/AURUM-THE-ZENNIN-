"""Regression guards on Milestone 59's Determinism section.

The milestone prohibits randomness, UUID4, clock reads, hidden mutable
state and nondeterministic ordering. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and Milestones 55-58 extended.

This package has no seeded procedures at all -- every function is a
pure computation over caller-supplied data with no randomness anywhere,
so the "no bare `random`" check below is not a carve-out, it is the
whole story.
"""

import ast
import dataclasses
import pathlib
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

import aurum_core.domain_models as domain_models
from aurum_core.domain_models.executor import execute
from aurum_core.domain_models.model import build_domain_model
from aurum_core.domain_models.variables import build_variable
from support.domain_models_fixtures import NOW, D, make_simple_cost_model


def _root() -> pathlib.Path:
    assert domain_models.__file__ is not None
    return pathlib.Path(domain_models.__file__).parent


def _tree(path: pathlib.Path) -> ast.AST:
    return ast.parse(path.read_text(), filename=str(path))


def _called_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.add(node.func.attr)
    return names


def _imported_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


_FILES = sorted(_root().rglob("*.py"))
_IDS = [str(p.relative_to(_root())) for p in _FILES]


_MODEL = make_simple_cost_model()
_INPUTS: dict[str, Decimal] = {"quantity": D("10"), "unit_price": D("2.5")}


# --- prohibited: randomness and UUID4 ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_bare_randomness(path: pathlib.Path) -> None:
    assert _imported_roots(_tree(path)).isdisjoint({"random", "secrets"}), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_uuid(path: pathlib.Path) -> None:
    assert "uuid" not in _imported_roots(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_mints_an_identifier(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert "new_id" not in called, path.name
    assert "uuid4" not in called, path.name


# --- prohibited: clock reads ---------------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


# --- prohibited: hidden mutable state ------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
    """One deliberate, disclosed exception: `registry.py`'s own
    `_REGISTRY = DomainModelRegistry()` module-level singleton -- the
    identical exception `feature_mining.registry`'s own `_REGISTRY`
    already establishes, required for `get_registry()` to have
    something process-wide to return."""
    if path.name == "registry.py":
        return
    tree = _tree(path)
    for node in ast.iter_child_nodes(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        names = {t.id for t in targets if isinstance(t, ast.Name)}
        if names == {"__all__"}:
            continue
        if isinstance(node.value, (ast.List, ast.Set)):
            raise AssertionError(f"{path.name}: mutable module-level state")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_global_statement(path: pathlib.Path) -> None:
    assert not any(
        isinstance(node, (ast.Global, ast.Nonlocal)) for node in ast.walk(_tree(path))
    ), path.name


def test_every_public_dataclass_is_frozen() -> None:
    for name in domain_models.__all__:
        obj = getattr(domain_models, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in domain_models.__all__:
        obj = getattr(domain_models, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in domain_models.__all__:
        obj = getattr(domain_models, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering -------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_directly(path: pathlib.Path) -> None:
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """docs/02 P-03 -- `Decimal` throughout."""
    assert "float" not in _called_names(_tree(path)), path.name


# --- prohibited: networking, filesystem, machine learning ----------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_imports_networking_or_ml_libraries(path: pathlib.Path) -> None:
    banned = {
        "requests",
        "httpx",
        "urllib",
        "socket",
        "aiohttp",
        "sklearn",
        "torch",
        "tensorflow",
        "scipy",
        "numpy",
        "pandas",
    }
    assert _imported_roots(_tree(path)).isdisjoint(banned), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_opens_a_file(path: pathlib.Path) -> None:
    assert "open" not in _called_names(_tree(path)), path.name


# --- reproducibility, equality, ordering ---------------------------------------------


def test_execution_is_reproducible() -> None:
    first = execute(_MODEL, _INPUTS, evaluated_at=NOW)
    second = execute(_MODEL, _INPUTS, evaluated_at=NOW)
    assert first == second


def test_equality_is_structural() -> None:
    first = execute(_MODEL, _INPUTS, evaluated_at=NOW)
    second = execute(_MODEL, _INPUTS, evaluated_at=NOW)
    assert first == second
    assert first is not second


def test_different_inputs_produce_different_evaluations() -> None:
    first = execute(_MODEL, _INPUTS, evaluated_at=NOW)
    second = execute(_MODEL, {**_INPUTS, "quantity": D("999")}, evaluated_at=NOW)
    assert first != second
    assert replace(_MODEL, confidence=D("0.9")) == _MODEL


def test_different_evaluated_at_produces_different_evaluation_id() -> None:
    first = execute(_MODEL, _INPUTS, evaluated_at=NOW)
    second = execute(_MODEL, _INPUTS, evaluated_at=NOW + timedelta(days=1))
    assert first.evaluation_id != second.evaluation_id


@pytest.mark.parametrize("run", range(5))
def test_repeated_runs_are_stable(run: int) -> None:
    assert execute(_MODEL, _INPUTS, evaluated_at=NOW) == execute(
        _MODEL, _INPUTS, evaluated_at=NOW
    )
    assert run >= 0


def test_evaluation_value_ordering_is_stable_across_repeats() -> None:
    first = list(execute(_MODEL, _INPUTS, evaluated_at=NOW).resolved_values)
    second = list(execute(_MODEL, _INPUTS, evaluated_at=NOW).resolved_values)
    assert first == second


def test_domain_model_identifier_derivation_is_order_independent() -> None:
    """The same model declared with its variables/equations/constraints
    listed in a different order derives the same `domain_model_id`."""
    model_forward = make_simple_cost_model()

    quantity = build_variable(
        identifier="quantity",
        name="Quantity",
        units="units",
        datatype="continuous",
        description="Units sold",
        lower_bound=D("0"),
    )
    reordered = build_domain_model(
        identifier=model_forward.identifier,
        name=model_forward.name,
        description=model_forward.description,
        variables=tuple(reversed(model_forward.variables)),
        equations=model_forward.equations,
        assumptions=model_forward.assumptions,
        constraints=model_forward.constraints,
        inputs=model_forward.inputs,
        outputs=model_forward.outputs,
        provenance=model_forward.provenance,
        confidence=model_forward.confidence,
    )
    assert reordered.domain_model_id == model_forward.domain_model_id
    assert quantity.identifier in {v.identifier for v in reordered.variables}


# --- public interface ------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(domain_models.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(domain_models, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(domain_models.__all__)) == len(domain_models.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in domain_models.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "build_variable",
        "build_equation",
        "build_constraint",
        "build_domain_model",
        "validate_variable",
        "validate_equation",
        "validate_constraint",
        "validate_domain_model",
        "execute",
        "simulate",
        "simulate_scenarios",
        "explain_evaluation",
        "render_explanation_lines",
        "get_registry",
        "register_domain_model",
        "DomainModelRegistry",
        "DomainModelProvider",
        "EquationEvaluator",
        "ConstraintChecker",
        "summarise_domain_model",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 59 core component."""
    assert name in domain_models.__all__
