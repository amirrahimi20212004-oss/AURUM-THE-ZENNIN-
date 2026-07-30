"""Regression guards on Milestone 57's Determinism section.

The milestone prohibits randomness, UUID4, clock reads, hidden mutable
state and nondeterministic ordering. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and Milestones 55/56 extended.

One necessary carve-out: this package's own seeded procedures
(`SeededRng`) legitimately call `random`-backed methods *through*
`common.rng`, never the bare `random` module directly -- the AST checks
below verify the *import root*, which stays clean.
"""

import ast
import dataclasses
import pathlib
from datetime import timedelta

import pytest

import aurum_core.validation_intelligence as validation_intelligence
from aurum_core.common.rng import SeededRng
from aurum_core.validation_intelligence.engine import (
    ValidationInputs,
    validate_hypothesis,
)
from support.validation_intelligence_fixtures import NOW, make_hypothesis, make_series


def _root() -> pathlib.Path:
    assert validation_intelligence.__file__ is not None
    return pathlib.Path(validation_intelligence.__file__).parent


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
_IDS = [p.name for p in _FILES]

_INPUTS = ValidationInputs(
    hypothesis=make_hypothesis(),
    in_sample_observations=make_series([str(v) for v in ([1, -1] * 20)]),
    walk_forward_start=NOW,
    walk_forward_end=NOW + timedelta(days=365),
    seed=3,
)


# --- prohibited: randomness and UUID4 ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_bare_randomness(path: pathlib.Path) -> None:
    """No file imports the bare `random`/`secrets` module -- randomness
    only ever arrives through the sanctioned `SeededRng` wrapper."""
    assert _imported_roots(_tree(path)).isdisjoint({"random", "secrets"}), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_uuid(path: pathlib.Path) -> None:
    assert "uuid" not in _imported_roots(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_mints_an_identifier(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert "new_id" not in called, path.name
    assert "uuid4" not in called, path.name


# --- prohibited: clock reads during calculations -----------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


# --- prohibited: hidden mutable state ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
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
    for name in validation_intelligence.__all__:
        obj = getattr(validation_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in validation_intelligence.__all__:
        obj = getattr(validation_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in validation_intelligence.__all__:
        obj = getattr(validation_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering -----------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_directly(path: pathlib.Path) -> None:
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """docs/02 P-03 -- `Decimal` throughout."""
    assert "float" not in _called_names(_tree(path)), path.name


# --- seeds are always caller-supplied ------------------------------------------


def test_seeded_rng_is_never_constructed_with_a_hardcoded_seed() -> None:
    """Every `SeededRng(...)` call in this package must pass `seed`
    through from a caller-supplied value, never a literal constant --
    the exact anti-pattern found and fixed in `protocols
    .StabilityValidatorImpl` during verification."""
    for path in _FILES:
        tree = _tree(path)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "SeededRng"
            ):
                for keyword in node.keywords:
                    if keyword.arg == "seed":
                        assert not isinstance(
                            keyword.value, ast.Constant
                        ), f"{path.name}: SeededRng constructed with a literal seed"


def test_stability_validator_impl_requires_rng_at_construction() -> None:
    """The M29 Protocol's own signature carries no seed parameter, so
    the seed must be a required field, never a default."""
    from aurum_core.validation_intelligence.protocols import StabilityValidatorImpl

    field = next(
        f for f in dataclasses.fields(StabilityValidatorImpl) if f.name == "rng"
    )
    assert field.default is dataclasses.MISSING
    assert field.default_factory is dataclasses.MISSING


# --- reproducibility, equality, ordering -------------------------------------------


def test_pipeline_is_reproducible() -> None:
    assert validate_hypothesis(_INPUTS) == validate_hypothesis(_INPUTS)


def test_equality_is_structural() -> None:
    first = validate_hypothesis(_INPUTS)
    second = validate_hypothesis(_INPUTS)
    assert first == second
    assert first is not second


def test_different_seeds_produce_different_results() -> None:
    """The complement -- so the equality tests are not vacuous."""
    from dataclasses import replace

    first = validate_hypothesis(_INPUTS)
    second = validate_hypothesis(replace(_INPUTS, seed=999))
    assert first != second


@pytest.mark.parametrize("run", range(5))
def test_repeated_runs_are_stable(run: int) -> None:
    assert validate_hypothesis(_INPUTS) == validate_hypothesis(_INPUTS)
    assert run >= 0


def test_ordering_is_stable_across_repeats() -> None:
    first = list(validate_hypothesis(_INPUTS).decision.assessments)
    second = list(validate_hypothesis(_INPUTS).decision.assessments)
    assert first == second


# --- public interface --------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(validation_intelligence.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(validation_intelligence, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(validation_intelligence.__all__)) == len(
        validation_intelligence.__all__
    )


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in validation_intelligence.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "validate_hypothesis",
        "validate_hypotheses",
        "build_validation_evidence",
        "run_statistical_validation",
        "run_walk_forward_validation",
        "run_robustness_testing",
        "run_sensitivity_analysis",
        "decide",
        "explain_validation",
        "build_validation_report",
        "publish_validation_evidence",
        "StatisticalValidatorImpl",
        "RobustnessValidatorImpl",
        "WalkForwardValidatorImpl",
        "CrossValidatorImpl",
        "OutOfSampleValidatorImpl",
        "StabilityValidatorImpl",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 57 core component, plus the six
    fulfilled M29 protocols."""
    assert name in validation_intelligence.__all__


def test_seeded_rng_still_works_for_a_sanity_check() -> None:
    """Confirms the carve-out claim in this module's own docstring: a
    seeded rng is legitimately constructible and used within this
    package, just never with a hardcoded seed."""
    rng = SeededRng(seed=_INPUTS.seed)
    assert rng.seed == _INPUTS.seed
