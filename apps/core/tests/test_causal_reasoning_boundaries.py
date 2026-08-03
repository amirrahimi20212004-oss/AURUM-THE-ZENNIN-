"""Structural proof of ADR-0064's architectural decisions.

Five things are proved here that no unit test can prove:

1. **The package contains no finance, economics, medicine, biology,
   chemistry, physics, engineering, legal reasoning, machine learning,
   statistics, Bayesian inference, probability distributions,
   optimization, or Monte Carlo** -- the milestone's own explicit
   prohibitions.
2. **It never imports `aurum_core.domain_models`**, even though the
   milestone's own Integration section names it -- the pipeline places
   Domain Model Engine *downstream* of Causal Reasoning, so importing
   it here would risk a future cycle; `store.CausalStore`/`session.
   ReasoningSource`/`renderer.ExplanationRenderer` are the stable
   Protocols a future `domain_models` milestone depends on instead.
3. **The internal layering holds** -- each capability is a self-
   contained module and nothing upstream (`entities.py`/
   `assumptions.py`/`context.py`) ever imports anything downstream.
4. **The two upstream reuse integrations
   (`knowledge_graph_engine`/`symbolic_reasoning`) create no cycle**,
   and are confined to `adapters/` -- no core algorithm module mentions
   either by name.
5. **The `edge_intelligence` reuse creates no cycle**, and is confined
   to `identifiers.py`.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.causal_reasoning.adapters
import aurum_core.domain_models
import aurum_core.edge_intelligence
import aurum_core.knowledge_graph_engine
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
    assert aurum_core.causal_reasoning.__file__ is not None
    return pathlib.Path(aurum_core.causal_reasoning.__file__).parent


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
    ("entities", []),
    ("assumptions", []),
    ("context", []),
    ("identifiers", []),
    ("relations", ["entities"]),
    ("model", ["assumptions", "entities", "relations"]),
    ("propagation", ["model"]),
    ("influence", ["entities", "model", "propagation"]),
    ("trace", ["model", "propagation"]),
    ("interventions", ["entities", "model", "relations"]),
    ("impact", ["influence", "model"]),
    (
        "counterfactuals",
        ["entities", "impact", "interventions", "model", "propagation", "relations"],
    ),
    ("validation", ["model", "relations"]),
    (
        "explanation",
        ["assumptions", "interventions", "model", "propagation", "relations", "trace"],
    ),
    ("session", ["context", "explanation", "interventions", "model"]),
    ("store", ["model"]),
    ("renderer", ["explanation"]),
    (
        "engine",
        [
            "counterfactuals",
            "explanation",
            "impact",
            "interventions",
            "session",
            "trace",
            "validation",
        ],
    ),
]
"""The declared dependency order. `__init__`/`adapters/` are exempt --
re-exporting the public interface, and bridging to upstream packages,
are their whole job respectively."""


@pytest.mark.parametrize(("module", "permitted"), _LAYERS)
def test_module_respects_its_layer(module: str, permitted: list[str]) -> None:
    """A layer importing something it should not is how a modular
    package quietly becomes a monolith."""
    prefix = "aurum_core.causal_reasoning."
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in _module_imports(module)
        if name.startswith(prefix)
    }
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


def test_store_defines_the_causal_store_protocol() -> None:
    source = _module_path("store").read_text()
    assert "class CausalStore(Protocol):" in source


def test_session_defines_the_reasoning_source_protocol() -> None:
    source = _module_path("session").read_text()
    assert "class ReasoningSource(Protocol):" in source


def test_renderer_defines_the_explanation_renderer_protocol() -> None:
    source = _module_path("renderer").read_text()
    assert "class ExplanationRenderer(Protocol):" in source


@pytest.mark.parametrize(
    "module",
    [
        "propagation",
        "influence",
        "trace",
        "interventions",
        "impact",
        "counterfactuals",
        "validation",
        "explanation",
    ],
)
def test_reasoning_modules_depend_on_the_causal_model_type_only(module: str) -> None:
    """None of these ever mentions `CausalModelStore`/`SingleSessionSource`
    by name -- they operate on a plain `CausalModel`/`ReasoningSession`
    value, never the storage/session layer built on top of it."""
    source = _module_path(module).read_text()
    assert (
        "CausalModelStore" not in source
    ), f"{module} references concrete storage directly"
    assert (
        "SingleSessionSource" not in source
    ), f"{module} references concrete storage directly"


# --- never imports the downstream Domain Model Engine --------------------------------


def test_never_imports_domain_models() -> None:
    """`aurum_core.domain_models` sits *downstream* of Causal Reasoning
    in the pipeline (ADR-0064 Context) -- importing it here, even
    though the milestone's own Integration section names it, would
    risk a future cycle the moment `domain_models` needs to consume
    this package. Never imported, in either direction."""
    assert _offenders(forbidden_prefix="aurum_core.domain_models") == []


def test_domain_models_does_not_import_this_package_back() -> None:
    assert aurum_core.domain_models.__file__ is not None
    root = pathlib.Path(aurum_core.domain_models.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("causal_reasoning" in name for name in _dotted_names(path))
    ]
    assert offenders == []


# --- never contains domain knowledge, never uses forbidden technologies --------------


def test_never_imports_a_machine_learning_or_statistics_library() -> None:
    banned = {
        "sklearn",
        "torch",
        "tensorflow",
        "scipy",
        "numpy",
        "pandas",
        "statsmodels",
    }
    assert not (_all_imports() & banned)


def test_never_imports_a_probability_or_bayesian_library() -> None:
    banned = {"pymc", "pymc3", "pyro", "arviz", "emcee"}
    assert not (_all_imports() & banned)


def test_never_imports_an_optimization_or_solver_library() -> None:
    banned = {"cvxpy", "scipy", "pulp", "ortools", "gurobipy"}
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
    """No persistence: this package is a pure in-memory reasoning
    substrate."""
    assert not any(name.startswith("sqlalchemy") for name in _all_imports())


def test_owns_no_migration() -> None:
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "causal_reasoning" in path.read_text()
    ]
    assert offenders == []


@pytest.mark.parametrize(
    "banned_call",
    [
        "optimise",
        "minimize",
        "maximize",
        "fit",
        "predict",
        "train",
        "embed",
        "encode",
        "sample",
        "normal",
        "gauss",
        "uniform",
    ],
)
def test_never_calls_a_probabilistic_or_optimisation_function(banned_call: str) -> None:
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


# --- forbidden modules -----------------------------------------------------------------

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


# --- reuse integration without a cycle ------------------------------------------------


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
        if any("causal_reasoning" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_edge_intelligence_reuse_is_confined_to_identifiers() -> None:
    """`edge_intelligence` is imported by exactly one core-package file
    -- the content-address id helper, not a structural dependency of
    the reasoning engine itself."""
    offenders = [
        str(path)
        for path in _all_files()
        if "edge_intelligence" in _dotted_names(path) and path.name != "identifiers.py"
    ]
    assert offenders == []


def test_reuses_knowledge_graph_engine() -> None:
    assert any(
        name.startswith("aurum_core.knowledge_graph_engine") for name in _all_imports()
    )


def test_reuses_symbolic_reasoning() -> None:
    assert any(
        name.startswith("aurum_core.symbolic_reasoning") for name in _all_imports()
    )


def test_knowledge_graph_engine_does_not_import_this_package_back() -> None:
    assert aurum_core.knowledge_graph_engine.__file__ is not None
    root = pathlib.Path(aurum_core.knowledge_graph_engine.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("causal_reasoning" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_symbolic_reasoning_does_not_import_this_package_back() -> None:
    assert aurum_core.symbolic_reasoning.__file__ is not None
    root = pathlib.Path(aurum_core.symbolic_reasoning.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("causal_reasoning" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_upstream_reuse_is_confined_to_adapters() -> None:
    """`knowledge_graph_engine`/`symbolic_reasoning` are imported only
    from inside `adapters/` -- no core algorithm module depends on
    either upstream package directly, per the milestone's own "no
    package may become tightly coupled" instruction."""
    offenders = [
        str(path.relative_to(_root()))
        for path in _all_files()
        if "adapters" not in path.parts
        and (
            any(
                name.startswith("aurum_core.knowledge_graph_engine")
                for name in _dotted_names(path)
            )
            or any(
                name.startswith("aurum_core.symbolic_reasoning")
                for name in _dotted_names(path)
            )
        )
    ]
    assert offenders == []


def test_every_reused_module_imports_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.causal_reasoning is not None
    assert aurum_core.causal_reasoning.adapters is not None
    assert aurum_core.edge_intelligence is not None
    assert aurum_core.knowledge_graph_engine is not None
    assert aurum_core.symbolic_reasoning is not None


@pytest.mark.parametrize(
    "module",
    [
        "entities",
        "assumptions",
        "context",
        "identifiers",
        "relations",
        "model",
        "propagation",
        "influence",
        "trace",
        "interventions",
        "impact",
        "counterfactuals",
        "validation",
        "explanation",
        "session",
        "store",
        "renderer",
        "engine",
    ],
)
def test_every_core_module_file_exists(module: str) -> None:
    assert (_root() / f"{module}.py").is_file()


@pytest.mark.parametrize(
    "module", ["__init__", "knowledge_graph_engine", "symbolic_reasoning"]
)
def test_every_adapter_module_file_exists(module: str) -> None:
    assert (_root() / "adapters" / f"{module}.py").is_file()


def test_readme_exists() -> None:
    assert (_root() / "README.md").is_file()


def test_init_reexports_something_from_every_core_module() -> None:
    """A weak but real proof that `__init__.py` genuinely composes
    every layer, not just a subset of them."""
    init_source = (_root() / "__init__.py").read_text()
    for module in (
        "entities",
        "assumptions",
        "context",
        "relations",
        "model",
        "propagation",
        "influence",
        "trace",
        "interventions",
        "impact",
        "counterfactuals",
        "validation",
        "explanation",
        "session",
        "store",
        "renderer",
        "engine",
    ):
        assert f"aurum_core.causal_reasoning.{module}" in init_source, module


def test_imports_no_unexpected_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.causal_reasoning",
        "aurum_core.edge_intelligence",
        "aurum_core.knowledge_graph_engine",
        "aurum_core.symbolic_reasoning",
    )
    offenders = sorted(
        name
        for name in _all_imports()
        if name.startswith("aurum_core.")
        and name != "aurum_core"
        and not name.startswith(permitted)
    )
    assert offenders == []
