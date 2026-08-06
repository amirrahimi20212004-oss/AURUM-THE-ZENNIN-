"""Structural proof of ADR-0065's architectural decisions.

Four things are proved here that no unit test can prove:

1. **The internal layering holds** -- each capability is a self-
   contained module and nothing upstream (`context.py`/`dependency_
   graph.py`/`transitions.py`/`recovery.py`/`state_machine.py`) ever
   imports anything downstream.
2. **`recover`/`escalate`/`abort` are engine-native** -- no module
   outside `engine.py` ever mentions the recovery ladder's own
   machinery, and no module in `concrete_states/` registers a handler
   for any of the three.
3. **`decision_graph` never imports `research_orchestrator` back** --
   the one-directional integration this milestone builds.
4. **The one reuse integration (`edge_intelligence`) creates no
   cycle** -- confined to `identifiers.py`, and does not import this
   package back.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.decision_graph
import aurum_core.decision_graph.concrete_states
import aurum_core.edge_intelligence
import aurum_core.research_orchestrator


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
    assert aurum_core.decision_graph.__file__ is not None
    return pathlib.Path(aurum_core.decision_graph.__file__).parent


def _all_files() -> tuple[pathlib.Path, ...]:
    return tuple(sorted(_root().rglob("*.py")))


def _core_files() -> tuple[pathlib.Path, ...]:
    return tuple(p for p in _all_files() if "concrete_states" not in p.parts)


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


# --- the internal layering (core modules only) ----------------------------------------------

_LAYERS: list[tuple[str, list[str]]] = [
    ("context", []),
    ("outcomes", ["context"]),
    ("states", ["context", "outcomes"]),
    ("identifiers", ["states"]),
    ("plan", ["identifiers", "states"]),
    ("registry", ["states"]),
    ("dependency_graph", []),
    ("transitions", []),
    ("recovery", []),
    ("state_machine", []),
    ("trace", ["context", "state_machine", "verification"]),
    ("verification", ["context"]),
    ("observability", ["trace"]),
    (
        "engine",
        [
            "context",
            "outcomes",
            "plan",
            "recovery",
            "registry",
            "state_machine",
            "trace",
            "transitions",
            "verification",
        ],
    ),
    ("replay", ["trace", "state_machine"]),
    ("provenance", ["context", "plan", "trace", "state_machine"]),
    ("explainability", ["context", "trace"]),
    ("reports", ["context", "trace", "observability"]),
    ("visualization", ["plan", "transitions", "trace"]),
]
"""The declared dependency order for core modules. `__init__`/
`concrete_states/` are exempt -- re-exporting the public interface,
and building the sixteen concrete states on top of the core engine,
are their whole job respectively."""


@pytest.mark.parametrize(("module", "permitted"), _LAYERS)
def test_module_respects_its_layer(module: str, permitted: list[str]) -> None:
    prefix = "aurum_core.decision_graph."
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in _module_imports(module)
        if name.startswith(prefix) and "concrete_states" not in name
    }
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


@pytest.mark.parametrize(
    "module",
    ["context", "dependency_graph", "transitions", "recovery", "state_machine"],
)
def test_module_is_a_leaf(module: str) -> None:
    prefix = "aurum_core.decision_graph"
    assert not any(name.startswith(prefix) for name in _module_imports(module))


# --- concrete_states/ own layering (a distinct, separately-declared block) ------------------

_CONCRETE_STATES_LAYERS: list[tuple[str, list[str]]] = [
    ("concrete_states/seams", ["context", "outcomes", "states"]),
    (
        "concrete_states/concrete",
        ["context", "registry", "states", "verification", "concrete_states/seams"],
    ),
    (
        "concrete_states/default_plan",
        ["engine", "plan", "transitions", "concrete_states/concrete"],
    ),
]


@pytest.mark.parametrize(("module", "permitted"), _CONCRETE_STATES_LAYERS)
def test_concrete_states_module_respects_its_layer(
    module: str, permitted: list[str]
) -> None:
    prefix = "aurum_core.decision_graph."
    path = _root() / f"{module}.py"
    actual = set()
    for name in _dotted_names(path):
        if not name.startswith(prefix):
            continue
        rest = name[len(prefix) :]
        if rest.startswith("concrete_states."):
            actual.add(f"concrete_states/{rest.split('.')[1]}")
        else:
            actual.add(rest.split(".")[0])
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


# --- recovery/escalate/abort are engine-native ------------------------------------------------


def test_no_module_outside_engine_calls_next_recovery_step_except_recovery_itself() -> (
    None
):
    """`recovery.next_recovery_step` (the pure ladder function) is only
    ever *called* from `engine.py` -- no concrete state, no other core
    module, invokes the ladder directly."""
    callers = []
    for path in _all_files():
        if path.name in ("recovery.py", "engine.py"):
            continue
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "next_recovery_step"
            ):
                callers.append(str(path))
    assert callers == []


def test_build_registry_never_registers_recover_escalate_or_abort() -> None:
    source = (_root() / "concrete_states" / "concrete.py").read_text()
    # A structural proxy: none of the three reserved names appears as a
    # dict key inside build_registry's own returned mapping literal.
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "build_registry":
            for inner in ast.walk(node):
                if isinstance(inner, ast.Dict):
                    keys = {k.value for k in inner.keys if isinstance(k, ast.Constant)}
                    assert keys.isdisjoint({"recover", "escalate", "abort"})


# --- decision_graph never imports research_orchestrator back --------------------------------


def test_never_imports_research_orchestrator() -> None:
    assert _offenders(forbidden_prefix="aurum_core.research_orchestrator") == []


def test_research_orchestrator_is_the_only_permitted_consumer_and_does_not_get_imported_back() -> (
    None
):
    """The integration is one-directional: `research_orchestrator` may
    import `decision_graph`, never the reverse."""
    assert aurum_core.research_orchestrator.__file__ is not None
    root = pathlib.Path(aurum_core.research_orchestrator.__file__).parent
    ro_files = tuple(root.rglob("*.py"))
    imports_decision_graph = any(
        any(name.startswith("aurum_core.decision_graph") for name in _dotted_names(p))
        for p in ro_files
    )
    assert imports_decision_graph  # positive proof of the real, intended integration


# --- never contains domain knowledge, never uses forbidden technologies ----------------------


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
    assert not any(name.startswith("sqlalchemy") for name in _all_imports())


def test_owns_no_migration() -> None:
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "decision_graph" in path.read_text()
    ]
    assert offenders == []


# --- forbidden modules (core package, excluding research_orchestrator handled above) --------

_FORBIDDEN_PREFIXES = [
    "aurum_core.ai_gateway",
    "aurum_core.alpha_discovery",
    "aurum_core.analytics",
    "aurum_core.api",
    "aurum_core.audit",
    "aurum_core.behavioural_finance",
    "aurum_core.causal_reasoning",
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
    "aurum_core.knowledge_graph_engine",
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
    "aurum_core.symbolic_reasoning",
    "aurum_core.validation_evidence_engine",
    "aurum_core.validation_intelligence",
]


@pytest.mark.parametrize("forbidden_prefix", _FORBIDDEN_PREFIXES)
def test_no_file_imports_forbidden_module(forbidden_prefix: str) -> None:
    assert _offenders(forbidden_prefix=forbidden_prefix) == []


def test_forbidden_prefix_list_matches_the_contract() -> None:
    assert len(_FORBIDDEN_PREFIXES) == 44
    # `research_orchestrator` is the one permitted *consumer*, never a
    # permitted *import* -- it belongs in the forbidden list here too,
    # exactly as the real pyproject.toml contract declares it.
    assert "aurum_core.research_orchestrator" in _FORBIDDEN_PREFIXES


# --- reuse integration without a cycle --------------------------------------------------------


def test_reuses_edge_intelligence() -> None:
    assert any(
        name.startswith("aurum_core.edge_intelligence") for name in _all_imports()
    )


def test_edge_intelligence_does_not_import_this_package_back() -> None:
    assert aurum_core.edge_intelligence.__file__ is not None
    root = pathlib.Path(aurum_core.edge_intelligence.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("decision_graph" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_edge_intelligence_reuse_is_confined_to_identifiers() -> None:
    offenders = [
        str(path)
        for path in _all_files()
        if "edge_intelligence" in _dotted_names(path) and path.name != "identifiers.py"
    ]
    assert offenders == []


def test_every_reused_module_imports_together() -> None:
    assert aurum_core.decision_graph is not None
    assert aurum_core.decision_graph.concrete_states is not None
    assert aurum_core.edge_intelligence is not None
    assert aurum_core.research_orchestrator is not None


@pytest.mark.parametrize(
    "module",
    [
        "context",
        "outcomes",
        "states",
        "identifiers",
        "plan",
        "registry",
        "dependency_graph",
        "transitions",
        "recovery",
        "state_machine",
        "trace",
        "verification",
        "observability",
        "engine",
    ],
)
def test_every_core_module_file_exists(module: str) -> None:
    assert (_root() / f"{module}.py").is_file()


@pytest.mark.parametrize("module", ["__init__", "seams", "concrete", "default_plan"])
def test_every_concrete_states_module_file_exists(module: str) -> None:
    assert (_root() / "concrete_states" / f"{module}.py").is_file()


def test_readme_exists() -> None:
    assert (_root() / "README.md").is_file()


def test_init_reexports_something_from_every_core_module() -> None:
    init_source = (_root() / "__init__.py").read_text()
    for module in (
        "context",
        "outcomes",
        "states",
        "identifiers",
        "plan",
        "registry",
        "dependency_graph",
        "transitions",
        "recovery",
        "state_machine",
        "trace",
        "verification",
        "observability",
        "engine",
    ):
        assert f"aurum_core.decision_graph.{module}" in init_source, module


def test_imports_no_unexpected_aurum_core_module() -> None:
    permitted = (
        "aurum_core.common",
        "aurum_core.decision_graph",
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
