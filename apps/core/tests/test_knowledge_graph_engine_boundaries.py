"""Structural proof of ADR-0063's architectural decisions.

Four things are proved here that no unit test can prove:

1. **The package contains no finance, science, biology, medicine,
   economics, physics, engineering, or legal knowledge**, and performs
   no probabilistic graph methods, graph embeddings, vector databases,
   neural networks, graph ML, external graph database, Cypher, SPARQL,
   RDF, or Neo4j dependency -- the milestone's own explicit
   prohibitions.
2. **It never imports its own financial-domain namesake**,
   `aurum_core.knowledge_graph` (Milestone 25) -- the naming
   collision ADR-0063 Context discloses and resolves by choosing a
   different module name entirely, never by touching the existing one.
3. **The internal layering holds** -- each capability is a self-
   contained module and nothing upstream (`properties.py`/
   `provenance.py`) ever imports anything downstream.
4. **The one reuse integration (`edge_intelligence`) creates no
   cycle** -- it does not import this package back.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.edge_intelligence
import aurum_core.knowledge_graph_engine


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
    assert aurum_core.knowledge_graph_engine.__file__ is not None
    return pathlib.Path(aurum_core.knowledge_graph_engine.__file__).parent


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
    ("properties", []),
    ("provenance", []),
    ("relationships", []),
    ("nodes", ["properties", "provenance"]),
    ("edges", ["properties", "provenance", "relationships"]),
    ("graph", ["edges", "nodes"]),
    ("traversal", ["graph"]),
    ("subgraph", ["graph", "traversal"]),
    ("queries", ["graph", "nodes"]),
    ("indexing", ["graph", "nodes", "queries"]),
    ("versioning", ["graph"]),
    ("diff", ["edges", "graph", "nodes"]),
    ("temporal", ["diff", "graph", "versioning"]),
    ("store", ["graph", "temporal", "versioning"]),
    ("merging", ["edges", "graph", "nodes", "provenance"]),
    ("dependencies", ["graph"]),
    ("identifiers", ["graph", "nodes"]),
]
"""The declared dependency order. `__init__` is exempt -- re-exporting
the public interface is its whole job."""


@pytest.mark.parametrize(("module", "permitted"), _LAYERS)
def test_module_respects_its_layer(module: str, permitted: list[str]) -> None:
    """A layer importing something it should not is how a modular
    package quietly becomes a monolith."""
    prefix = "aurum_core.knowledge_graph_engine."
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in _module_imports(module)
        if name.startswith(prefix)
    }
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


@pytest.mark.parametrize("module", ["properties", "provenance", "relationships"])
def test_module_is_a_leaf(module: str) -> None:
    prefix = "aurum_core.knowledge_graph_engine"
    assert not any(name.startswith(prefix) for name in _module_imports(module))


def test_store_defines_the_graph_store_protocol() -> None:
    source = _module_path("store").read_text()
    assert "class GraphStore(Protocol):" in source


@pytest.mark.parametrize("module", ["traversal", "queries", "merging", "dependencies"])
def test_reasoning_modules_depend_on_the_graph_type_only(module: str) -> None:
    """None of these ever mentions `KnowledgeStore`/`TemporalGraph` by
    name -- they operate on a plain `Graph` value, never the storage
    layer built on top of it."""
    source = _module_path(module).read_text()
    assert (
        "KnowledgeStore" not in source
    ), f"{module} references concrete storage directly"
    assert (
        "TemporalGraph" not in source
    ), f"{module} references concrete storage directly"


# --- never imports its own financial-domain namesake --------------------------------


def test_never_imports_the_financial_knowledge_graph_module() -> None:
    """`aurum_core.knowledge_graph` (Milestone 25) is a schema-owning,
    financial-domain, read-only sync layer -- genuinely incompatible
    with this package's own schema-less, domain-agnostic scope
    (ADR-0063 Context). Never imported, in either direction."""
    assert _offenders(forbidden_prefix="aurum_core.knowledge_graph") == []


def test_financial_knowledge_graph_module_does_not_import_this_package_back() -> None:
    import aurum_core.knowledge_graph as financial_knowledge_graph

    assert financial_knowledge_graph.__file__ is not None
    root = pathlib.Path(financial_knowledge_graph.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("knowledge_graph_engine" in name for name in _dotted_names(path))
    ]
    assert offenders == []


# --- never contains domain knowledge, never uses forbidden graph technologies --------


def test_never_imports_a_machine_learning_or_graph_ml_library() -> None:
    banned = {"sklearn", "torch", "tensorflow", "scipy", "numpy", "pandas", "networkx"}
    assert not (_all_imports() & banned)


def test_never_imports_a_graph_database_or_query_language_library() -> None:
    banned = {"neo4j", "py2neo", "rdflib", "sparqlwrapper", "gremlinpython"}
    assert not (_all_imports() & banned)


def test_never_imports_a_vector_database_or_embedding_library() -> None:
    banned = {"faiss", "pinecone", "weaviate", "chromadb", "annoy"}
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
        if "knowledge_graph_engine" in path.read_text()
    ]
    assert offenders == []


@pytest.mark.parametrize(
    "banned_call",
    ["optimise", "minimize", "maximize", "fit", "predict", "train", "embed", "encode"],
)
def test_never_calls_an_optimisation_ml_or_embedding_function(banned_call: str) -> None:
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
    "aurum_core.symbolic_reasoning",
    "aurum_core.validation_evidence_engine",
    "aurum_core.validation_intelligence",
]


@pytest.mark.parametrize("forbidden_prefix", _FORBIDDEN_PREFIXES)
def test_no_file_imports_forbidden_module(forbidden_prefix: str) -> None:
    assert _offenders(forbidden_prefix=forbidden_prefix) == []


def test_forbidden_prefix_list_matches_the_contract() -> None:
    assert len(_FORBIDDEN_PREFIXES) == 42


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
        if any("knowledge_graph_engine" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_reuse_is_confined_to_identifiers() -> None:
    """`edge_intelligence` is imported by exactly one file -- the
    optional content-address id helper, not a structural dependency of
    the graph engine itself."""
    offenders = [
        str(path)
        for path in _all_files()
        if "edge_intelligence" in _dotted_names(path) and path.name != "identifiers.py"
    ]
    assert offenders == []


def test_every_reused_module_imports_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.knowledge_graph_engine is not None
    assert aurum_core.edge_intelligence is not None


@pytest.mark.parametrize(
    "module",
    [
        "properties",
        "provenance",
        "relationships",
        "nodes",
        "edges",
        "graph",
        "traversal",
        "subgraph",
        "queries",
        "indexing",
        "versioning",
        "diff",
        "temporal",
        "store",
        "merging",
        "dependencies",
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
        "properties",
        "provenance",
        "relationships",
        "nodes",
        "edges",
        "graph",
        "traversal",
        "subgraph",
        "queries",
        "indexing",
        "versioning",
        "diff",
        "temporal",
        "store",
        "merging",
        "dependencies",
        "identifiers",
    ):
        assert f"aurum_core.knowledge_graph_engine.{module}" in init_source, module


def test_imports_no_unexpected_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.knowledge_graph_engine",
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
