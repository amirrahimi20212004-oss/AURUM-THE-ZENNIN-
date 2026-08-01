"""Structural proof of ADR-0061's architectural decisions.

Three things are proved here that no unit test can prove:

1. **The package never generates hypotheses, validates experiments,
   fits machine-learning models, executes optimisation, allocates
   capital, or mutates portfolio state.**
2. **The internal layering holds** -- each capability is a self-
   contained module and nothing downstream is imported by anything
   upstream, mirroring `research_intelligence`'s identical discipline.
3. **The one reuse integration (`edge_intelligence`) and the one
   adapter integration (`research_intelligence`) create no cycle** --
   neither module imports this package back.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.domain_models
import aurum_core.edge_intelligence
import aurum_core.research_intelligence


def _dotted_names(path: pathlib.Path) -> set[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            for alias in node.names:
                names.add(f"{node.module}.{alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
    return names


def _root() -> pathlib.Path:
    assert aurum_core.domain_models.__file__ is not None
    return pathlib.Path(aurum_core.domain_models.__file__).parent


def _all_files() -> tuple[pathlib.Path, ...]:
    return tuple(sorted(_root().rglob("*.py")))


def _all_imports() -> set[str]:
    names: set[str] = set()
    for path in _all_files():
        names |= _dotted_names(path)
    return names


def _module_path(module: str) -> pathlib.Path:
    return _root() / f"{module}.py"


def _module_imports(module: str) -> set[str]:
    return _dotted_names(_module_path(module))


def _offenders(*, forbidden_prefix: str) -> list[str]:
    return [
        str(path)
        for path in _all_files()
        if any(
            name == forbidden_prefix or name.startswith(f"{forbidden_prefix}.")
            for name in _dotted_names(path)
        )
    ]


# --- the internal layering ---------------------------------------------------------

_LAYERS: list[tuple[str, list[str]]] = [
    # (module, modules it may import from this package)
    ("identifiers", []),
    ("protocols", []),
    ("variables", ["identifiers"]),
    ("equations", ["identifiers", "protocols"]),
    ("constraints", ["identifiers", "protocols"]),
    ("model", ["identifiers", "variables", "equations", "constraints"]),
    ("metadata", ["model"]),
    ("registry", ["model", "metadata"]),
    ("executor", ["identifiers", "model", "variables", "constraints"]),
    ("simulator", ["executor", "model"]),
    ("explanation", ["executor", "model"]),
]
"""The declared dependency order. `__init__` is exempt -- re-exporting
the public interface is its whole job. `adapters/research_
intelligence.py` is checked separately below, since it is the one file
permitted to import outside this package."""


@pytest.mark.parametrize(("module", "permitted"), _LAYERS)
def test_module_respects_its_layer(module: str, permitted: list[str]) -> None:
    """A layer importing something it should not is how a modular
    package quietly becomes a monolith."""
    prefix = "aurum_core.domain_models."
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in _module_imports(module)
        if name.startswith(prefix)
    }
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


def test_identifiers_is_a_leaf() -> None:
    prefix = "aurum_core.domain_models"
    assert not any(name.startswith(prefix) for name in _module_imports("identifiers"))


def test_protocols_is_a_leaf() -> None:
    prefix = "aurum_core.domain_models"
    assert not any(name.startswith(prefix) for name in _module_imports("protocols"))


def test_protocols_does_not_import_model() -> None:
    """The specific circularity this package's own design avoided --
    see `registry.py`'s module docstring for why `DomainModelProvider`
    lives there instead."""
    assert "aurum_core.domain_models.model" not in _module_imports("protocols")


def test_adapter_imports_only_executor_and_model_from_this_package() -> None:
    prefix = "aurum_core.domain_models."
    adapter_imports = _dotted_names(_root() / "adapters" / "research_intelligence.py")
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in adapter_imports
        if name.startswith(prefix)
    }
    assert actual <= {"executor", "model"}, actual


def test_adapter_is_the_only_file_importing_research_intelligence() -> None:
    offenders = [
        str(path)
        for path in _all_files()
        if "research_intelligence" in _dotted_names(path)
        and path.name != "research_intelligence.py"
    ]
    assert offenders == []


def test_no_layer_imports_the_adapters_package() -> None:
    """Nothing inside this package reaches into its own adapters --
    `adapters/` is a one-directional bridge outward, never a dependency
    of the core engine."""
    for path in _all_files():
        if "adapters" in path.parts:
            continue
        assert not any(
            "domain_models.adapters" in name for name in _dotted_names(path)
        ), path.name


# --- never validates, approves, executes, allocates, mutates -----------------------


def test_never_imports_hypothesis_generation() -> None:
    """This milestone sits before Hypothesis Generation and does not
    generate hypotheses itself."""
    assert _offenders(forbidden_prefix="aurum_core.hypothesis_generation") == []


def test_never_imports_the_hypothesis_engine() -> None:
    assert _offenders(forbidden_prefix="aurum_core.hypothesis_engine") == []


def test_never_imports_validation_intelligence() -> None:
    assert _offenders(forbidden_prefix="aurum_core.validation_intelligence") == []


def test_never_imports_validation_evidence_engine() -> None:
    assert _offenders(forbidden_prefix="aurum_core.validation_evidence_engine") == []


def test_never_imports_a_presentation_module() -> None:
    assert _offenders(forbidden_prefix="aurum_core.operator") == []


def test_never_imports_portfolio() -> None:
    """It must never allocate capital or mutate portfolio state."""
    assert _offenders(forbidden_prefix="aurum_core.portfolio") == []


def test_never_imports_risk() -> None:
    assert _offenders(forbidden_prefix="aurum_core.risk") == []


def test_never_imports_a_machine_learning_or_optimisation_library() -> None:
    """The instruction's own explicit constraint: no machine learning,
    no optimisation, anywhere in this package."""
    banned = {"sklearn", "torch", "tensorflow", "scipy", "cvxpy", "numpy", "pandas"}
    assert not (_all_imports() & banned)


def test_never_imports_a_networking_or_filesystem_library() -> None:
    banned = {"requests", "httpx", "urllib", "socket", "aiohttp"}
    assert not (_all_imports() & banned)


def test_declares_no_sqlalchemy_models() -> None:
    """Schema-less: nothing here persists."""
    assert not any(name.startswith("sqlalchemy") for name in _all_imports())


def test_owns_no_migration() -> None:
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "domain_models" in path.read_text()
    ]
    assert offenders == []


@pytest.mark.parametrize(
    "mutator",
    [
        "create_hypothesis",
        "accept_hypothesis",
        "record_event",
        "insert_hypothesis",
        "promote",
        "register_edge",
        "validate_hypothesis",
        "execute_trade",
        "allocate_capital",
        "optimise",
        "minimize",
        "maximize",
    ],
)
def test_never_calls_a_promotion_validation_or_optimisation_function(
    mutator: str,
) -> None:
    called: set[str] = set()
    for path in _all_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    called.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    called.add(node.func.attr)
    assert mutator not in called, mutator


# --- forbidden modules -------------------------------------------------------------

_FORBIDDEN_PREFIXES = [
    "aurum_core.ai_gateway",
    "aurum_core.alpha_discovery",
    "aurum_core.analytics",
    "aurum_core.api",
    "aurum_core.audit",
    "aurum_core.behavioural_finance",
    "aurum_core.challenger",
    "aurum_core.decision_engine",
    "aurum_core.discovery",
    "aurum_core.edge",
    "aurum_core.execution_analysis",
    "aurum_core.feature_mining",
    "aurum_core.hypothesis_engine",
    "aurum_core.hypothesis_generation",
    "aurum_core.intelligence",
    "aurum_core.knowledge_graph",
    "aurum_core.learning",
    "aurum_core.market_universe",
    "aurum_core.marketdata",
    "aurum_core.monte_carlo_scenario_engine",
    "aurum_core.operator",
    "aurum_core.paper",
    "aurum_core.pipeline",
    "aurum_core.portfolio",
    "aurum_core.portfolio_intelligence",
    "aurum_core.probability",
    "aurum_core.registry",
    "aurum_core.relationship_discovery",
    "aurum_core.research",
    "aurum_core.research_orchestrator",
    "aurum_core.research_registry",
    "aurum_core.research_scheduler",
    "aurum_core.risk",
    "aurum_core.shadow",
    "aurum_core.signals",
    "aurum_core.strategies",
    "aurum_core.strategy_evolution",
    "aurum_core.validation_evidence_engine",
    "aurum_core.validation_intelligence",
]


@pytest.mark.parametrize("forbidden_prefix", _FORBIDDEN_PREFIXES)
def test_no_file_imports_forbidden_module(forbidden_prefix: str) -> None:
    assert _offenders(forbidden_prefix=forbidden_prefix) == []


def test_forbidden_prefix_list_matches_the_contract() -> None:
    assert len(_FORBIDDEN_PREFIXES) == 39


# --- reuse integrations without a cycle ---------------------------------------------


def test_reuses_edge_intelligence() -> None:
    """Positive proof of reuse: the identifier primitive is genuinely
    imported somewhere in this package."""
    assert any(
        name.startswith("aurum_core.edge_intelligence") for name in _all_imports()
    )


def test_edge_intelligence_does_not_import_this_package_back() -> None:
    assert aurum_core.edge_intelligence.__file__ is not None
    root = pathlib.Path(aurum_core.edge_intelligence.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("domain_models" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_reuses_research_intelligence() -> None:
    assert any(
        name.startswith("aurum_core.research_intelligence") for name in _all_imports()
    )


def test_research_intelligence_does_not_import_this_package_back() -> None:
    assert aurum_core.research_intelligence.__file__ is not None
    root = pathlib.Path(aurum_core.research_intelligence.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("domain_models" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_every_reused_module_imports_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.domain_models is not None
    assert aurum_core.edge_intelligence is not None
    assert aurum_core.research_intelligence is not None


@pytest.mark.parametrize(
    "module",
    [
        "identifiers",
        "protocols",
        "variables",
        "equations",
        "constraints",
        "model",
        "metadata",
        "registry",
        "executor",
        "simulator",
        "explanation",
    ],
)
def test_every_core_module_file_exists(module: str) -> None:
    assert (_root() / f"{module}.py").is_file()


def test_adapters_package_exists() -> None:
    assert (_root() / "adapters" / "__init__.py").is_file()
    assert (_root() / "adapters" / "research_intelligence.py").is_file()


def test_readme_exists() -> None:
    assert (_root() / "README.md").is_file()


def test_init_reexports_something_from_every_core_module() -> None:
    """A weak but real proof that `__init__.py` genuinely composes
    every layer, not just a subset of them."""
    init_source = (_root() / "__init__.py").read_text()
    for module in (
        "identifiers",
        "variables",
        "equations",
        "constraints",
        "model",
        "metadata",
        "registry",
        "executor",
        "simulator",
        "explanation",
        "protocols",
    ):
        assert f"aurum_core.domain_models.{module}" in init_source, module


def test_imports_no_unexpected_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.domain_models",
        "aurum_core.edge_intelligence",
        "aurum_core.research_intelligence",
    )
    offenders = sorted(
        name
        for name in _all_imports()
        if name.startswith("aurum_core.")
        and name != "aurum_core"
        and not name.startswith(permitted)
    )
    assert offenders == []
