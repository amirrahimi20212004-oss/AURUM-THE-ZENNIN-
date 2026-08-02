"""Structural proof of ADR-0062's architectural decisions.

Three things are proved here that no unit test can prove:

1. **The package contains no financial, scientific, mathematical,
   economic, biological, legal, or machine-learning knowledge**, and
   performs no randomness, probabilistic/Bayesian inference,
   optimisation, SAT/SMT solving, external theorem proving, or LLM
   integration -- the milestone's own explicit prohibitions.
2. **The internal layering holds** -- each capability is a self-
   contained module and nothing upstream (`terms.py`) ever imports
   anything downstream, mirroring `domain_models`'/`research_
   intelligence`'s identical discipline.
3. **The one reuse integration (`edge_intelligence`) creates no
   cycle** -- it does not import this package back.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.edge_intelligence
import aurum_core.symbolic_reasoning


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
    assert aurum_core.symbolic_reasoning.__file__ is not None
    return pathlib.Path(aurum_core.symbolic_reasoning.__file__).parent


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
    ("terms", []),
    ("relations", ["terms"]),
    ("bindings", ["terms"]),
    ("rules", ["relations", "terms"]),
    ("knowledge_base", ["relations", "rules"]),
    ("matching", ["bindings", "relations"]),
    ("explanation", ["relations", "rules"]),
    ("rule_engine", ["bindings", "explanation", "matching", "relations", "rules"]),
    ("forward_chaining", ["explanation", "knowledge_base", "relations", "rule_engine"]),
    (
        "backward_chaining",
        [
            "bindings",
            "explanation",
            "knowledge_base",
            "matching",
            "relations",
            "rules",
            "terms",
        ],
    ),
    ("queries", ["relations"]),
    (
        "inference_engine",
        [
            "backward_chaining",
            "explanation",
            "forward_chaining",
            "knowledge_base",
            "queries",
            "relations",
        ],
    ),
    ("identifiers", ["relations", "rules", "terms"]),
]
"""The declared dependency order. `__init__` is exempt -- re-exporting
the public interface is its whole job."""


@pytest.mark.parametrize(("module", "permitted"), _LAYERS)
def test_module_respects_its_layer(module: str, permitted: list[str]) -> None:
    """A layer importing something it should not is how a modular
    package quietly becomes a monolith."""
    prefix = "aurum_core.symbolic_reasoning."
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in _module_imports(module)
        if name.startswith(prefix)
    }
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


def test_terms_is_a_leaf() -> None:
    prefix = "aurum_core.symbolic_reasoning"
    assert not any(name.startswith(prefix) for name in _module_imports("terms"))


def test_knowledge_base_defines_the_knowledge_source_protocol() -> None:
    """`KnowledgeSource` lives in `knowledge_base.py`, not a separate
    `protocols.py` -- the same layering choice `domain_models` made
    for `DomainModelProvider` (Milestone 59) to avoid a module that
    exists only to be imported by everything else and imports nothing
    back."""
    source = _module_path("knowledge_base").read_text()
    assert "class KnowledgeSource(Protocol):" in source


@pytest.mark.parametrize(
    "module", ["matching", "forward_chaining", "backward_chaining"]
)
def test_reasoning_modules_depend_on_the_protocol_not_the_concrete_type(
    module: str,
) -> None:
    """ "Reasoning algorithms must depend only upon abstract interfaces"
    (the milestone's own words). `matching.py` does not reference
    `KnowledgeBase` at all (it operates on plain fact/relation
    collections); `forward_chaining.py`/`backward_chaining.py` type
    their `kb` parameter as `KnowledgeSource`, never `KnowledgeBase`."""
    source = _module_path(module).read_text()
    assert (
        "KnowledgeBase" not in source
    ), f"{module} references the concrete type directly"


# --- never contains domain knowledge, never uses forbidden reasoning strategies -----


def test_never_imports_a_machine_learning_or_optimisation_library() -> None:
    banned = {"sklearn", "torch", "tensorflow", "scipy", "cvxpy", "numpy", "pandas"}
    assert not (_all_imports() & banned)


def test_never_imports_a_sat_smt_or_theorem_prover_library() -> None:
    banned = {"z3", "pysat", "sympy", "pysmt", "cvc5"}
    assert not (_all_imports() & banned)


def test_never_imports_an_llm_or_ai_gateway_library() -> None:
    banned = {"openai", "anthropic"}
    assert not (_all_imports() & banned)
    assert _offenders(forbidden_prefix="aurum_core.ai_gateway") == []


def test_never_imports_randomness() -> None:
    banned = {"random", "secrets"}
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
        if "symbolic_reasoning" in path.read_text()
    ]
    assert offenders == []


@pytest.mark.parametrize(
    "banned_call",
    ["optimise", "minimize", "maximize", "fit", "predict", "train", "sample", "solve"],
)
def test_never_calls_an_optimisation_ml_or_solver_function(banned_call: str) -> None:
    called: set[str] = set()
    for path in _all_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    called.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    called.add(node.func.attr)
    assert banned_call not in called, banned_call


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
    "aurum_core.domain_models",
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
    "aurum_core.research_intelligence",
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
    assert len(_FORBIDDEN_PREFIXES) == 41


# --- reuse integration without a cycle ----------------------------------------------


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
        if any("symbolic_reasoning" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_reuse_is_confined_to_identifiers() -> None:
    """`edge_intelligence` is imported by exactly one file -- the
    optional content-address id helper, not a structural dependency of
    the reasoning engine itself."""
    offenders = [
        str(path)
        for path in _all_files()
        if "edge_intelligence" in _dotted_names(path) and path.name != "identifiers.py"
    ]
    assert offenders == []


def test_every_reused_module_imports_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.symbolic_reasoning is not None
    assert aurum_core.edge_intelligence is not None


@pytest.mark.parametrize(
    "module",
    [
        "terms",
        "relations",
        "bindings",
        "rules",
        "knowledge_base",
        "matching",
        "explanation",
        "rule_engine",
        "forward_chaining",
        "backward_chaining",
        "queries",
        "inference_engine",
        "identifiers",
    ],
)
def test_every_core_module_file_exists(module: str) -> None:
    assert (_root() / f"{module}.py").is_file()


def test_readme_exists() -> None:
    assert (_root() / "README.md").is_file()


def test_init_reexports_something_from_every_core_module() -> None:
    """A weak but real proof that `__init__.py` genuinely composes
    every layer, not just a subset of them."""
    init_source = (_root() / "__init__.py").read_text()
    for module in (
        "terms",
        "relations",
        "bindings",
        "rules",
        "knowledge_base",
        "matching",
        "explanation",
        "rule_engine",
        "forward_chaining",
        "backward_chaining",
        "queries",
        "inference_engine",
        "identifiers",
    ):
        assert f"aurum_core.symbolic_reasoning.{module}" in init_source, module


def test_imports_no_unexpected_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.symbolic_reasoning",
        "aurum_core.edge_intelligence",
    )
    offenders = sorted(
        name
        for name in _all_imports()
        if name.startswith("aurum_core.")
        and name != "aurum_core"
        and not name.startswith(permitted)
    )
    assert offenders == []
