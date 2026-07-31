"""Structural proof of ADR-0060's architectural decisions.

Three things are proved here that no unit test can prove:

1. **The package never validates, approves, executes, allocates
   capital, mutates portfolio state, or publishes an edge.**
2. **The internal layering holds** -- each capability is a self-
   contained module and nothing downstream is imported by anything
   upstream, mirroring `hypothesis_generation`'s identical discipline.
3. **Every reuse integration (`feature_mining`, `relationship_
   discovery`, `analytics`, `edge_intelligence`, `hypothesis_
   generation`) creates no cycle** -- none of those five modules imports
   this package back.
"""

import ast
import pathlib
import types

import pytest

import aurum_core
import aurum_core.analytics
import aurum_core.edge_intelligence
import aurum_core.feature_mining
import aurum_core.hypothesis_generation
import aurum_core.relationship_discovery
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
    assert aurum_core.research_intelligence.__file__ is not None
    return pathlib.Path(aurum_core.research_intelligence.__file__).parent


def _all_imports() -> set[str]:
    names: set[str] = set()
    for path in _root().rglob("*.py"):
        names |= _dotted_names(path)
    return names


def _module_imports(module: str) -> set[str]:
    return _dotted_names(_root() / f"{module}.py")


def _offenders(*, forbidden_prefix: str) -> list[str]:
    return [
        str(path)
        for path in _root().rglob("*.py")
        if any(
            name == forbidden_prefix or name.startswith(f"{forbidden_prefix}.")
            for name in _dotted_names(path)
        )
    ]


# --- the internal layering ---------------------------------------------------------

_LAYERS: list[tuple[str, list[str]]] = [
    # (module, modules it may import from this package)
    ("identifiers", []),
    ("market_inputs", []),
    ("lifecycle", []),
    ("providers", ["market_inputs"]),
    ("concepts", ["identifiers", "market_inputs"]),
    ("pattern_discovery", ["identifiers"]),
    ("relationship_discovery", ["identifiers", "market_inputs"]),
    ("regime_discovery", ["identifiers", "market_inputs"]),
    ("anomaly_detection", ["identifiers", "market_inputs"]),
    ("feature_discovery", ["identifiers"]),
    (
        "opportunities",
        [
            "anomaly_detection",
            "concepts",
            "feature_discovery",
            "identifiers",
            "pattern_discovery",
            "regime_discovery",
            "relationship_discovery",
        ],
    ),
    ("ranking", ["opportunities"]),
    ("explanation", ["ranking"]),
    ("publishing", ["identifiers", "opportunities", "ranking"]),
]
"""The declared dependency order. `engine` is exempt -- composing every
layer is its whole job."""


@pytest.mark.parametrize(("module", "permitted"), _LAYERS)
def test_module_respects_its_layer(module: str, permitted: list[str]) -> None:
    """A layer importing something it should not is how a modular
    package quietly becomes a monolith."""
    prefix = "aurum_core.research_intelligence."
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in _module_imports(module)
        if name.startswith(prefix)
    }
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


def test_identifiers_is_a_leaf() -> None:
    prefix = "aurum_core.research_intelligence"
    assert not any(name.startswith(prefix) for name in _module_imports("identifiers"))


def test_market_inputs_is_a_leaf() -> None:
    prefix = "aurum_core.research_intelligence"
    assert not any(name.startswith(prefix) for name in _module_imports("market_inputs"))


def test_lifecycle_is_a_leaf() -> None:
    prefix = "aurum_core.research_intelligence"
    assert not any(name.startswith(prefix) for name in _module_imports("lifecycle"))


def test_the_five_discovery_engines_do_not_import_each_other() -> None:
    """Pattern, Relationship, Regime, Anomaly and Feature Discovery are
    independently usable -- `opportunities.py` is the first place they
    meet."""
    engines = (
        "pattern_discovery",
        "relationship_discovery",
        "regime_discovery",
        "anomaly_detection",
        "feature_discovery",
    )
    prefix = "aurum_core.research_intelligence."
    for engine in engines:
        others = {e for e in engines if e != engine}
        actual = {
            name[len(prefix) :].split(".")[0]
            for name in _module_imports(engine)
            if name.startswith(prefix)
        }
        assert not (actual & others), f"{engine} imports {actual & others}"


def test_engine_imports_every_discovery_module() -> None:
    """Composition happens in exactly one place."""
    imports = _module_imports("engine")
    for module in (
        "pattern_discovery",
        "relationship_discovery",
        "regime_discovery",
        "anomaly_detection",
        "feature_discovery",
        "concepts",
        "opportunities",
        "ranking",
        "explanation",
        "publishing",
    ):
        assert any(module in name for name in imports), module


def test_no_layer_imports_the_engine() -> None:
    """Nothing reaches back up to the composer."""
    for path in _root().rglob("*.py"):
        if path.name in ("engine.py", "__init__.py"):
            continue
        assert not any(
            name.endswith(".engine") for name in _dotted_names(path)
        ), path.name


# --- never validates, approves, executes, allocates, mutates or publishes an edge --


def test_never_imports_validation_intelligence() -> None:
    """Milestone 57 owns validation -- this package only discovers."""
    assert _offenders(forbidden_prefix="aurum_core.validation_intelligence") == []


def test_never_imports_validation_evidence_engine() -> None:
    assert _offenders(forbidden_prefix="aurum_core.validation_evidence_engine") == []


def test_never_imports_the_hypothesis_engine() -> None:
    """Milestone 28 owns registration and the accept/reject lifecycle --
    this package never approves anything."""
    assert _offenders(forbidden_prefix="aurum_core.hypothesis_engine") == []


def test_never_imports_a_presentation_module() -> None:
    assert _offenders(forbidden_prefix="aurum_core.operator") == []


def test_never_imports_portfolio() -> None:
    """It must never allocate capital or mutate portfolio state."""
    assert _offenders(forbidden_prefix="aurum_core.portfolio") == []


def test_declares_no_sqlalchemy_models() -> None:
    """Schema-less: nothing here persists."""
    assert not any(name.startswith("sqlalchemy") for name in _all_imports())


def test_owns_no_migration() -> None:
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "research_intelligence" in path.read_text()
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
    ],
)
def test_never_calls_a_promotion_validation_or_persistence_function(
    mutator: str,
) -> None:
    called: set[str] = set()
    for path in _root().rglob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    called.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    called.add(node.func.attr)
    assert mutator not in called, mutator


def test_never_scrapes_a_website() -> None:
    """The instruction's own explicit constraint: no HTTP client, no
    scraping library, anywhere in this package."""
    banned = {
        "requests",
        "httpx",
        "urllib",
        "bs4",
        "BeautifulSoup",
        "scrapy",
        "aiohttp",
    }
    assert not (_all_imports() & banned)


# --- forbidden modules -------------------------------------------------------------

_FORBIDDEN_PREFIXES = [
    "aurum_core.ai_gateway",
    "aurum_core.alpha_discovery",
    "aurum_core.api",
    "aurum_core.audit",
    "aurum_core.behavioural_finance",
    "aurum_core.challenger",
    "aurum_core.decision_engine",
    "aurum_core.discovery",
    "aurum_core.edge",
    "aurum_core.execution_analysis",
    "aurum_core.hypothesis_engine",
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
    assert len(_FORBIDDEN_PREFIXES) == 35


# --- reuse integrations without a cycle ---------------------------------------------


@pytest.mark.parametrize(
    "module",
    [
        "aurum_core.feature_mining",
        "aurum_core.relationship_discovery",
        "aurum_core.analytics",
        "aurum_core.edge_intelligence",
        "aurum_core.hypothesis_generation",
    ],
)
def test_reuses_each_named_module(module: str) -> None:
    """Positive proof of reuse: every named dependency is genuinely
    imported somewhere in this package."""
    assert any(name.startswith(module) for name in _all_imports())


@pytest.mark.parametrize(
    "module",
    [
        aurum_core.feature_mining,
        aurum_core.relationship_discovery,
        aurum_core.analytics,
        aurum_core.edge_intelligence,
        aurum_core.hypothesis_generation,
    ],
)
def test_reused_module_does_not_import_this_package_back(
    module: types.ModuleType,
) -> None:
    assert module.__file__ is not None
    root = pathlib.Path(module.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("research_intelligence" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_every_reused_module_imports_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.research_intelligence is not None
    assert aurum_core.feature_mining is not None
    assert aurum_core.relationship_discovery is not None
    assert aurum_core.analytics is not None
    assert aurum_core.edge_intelligence is not None
    assert aurum_core.hypothesis_generation is not None


def test_imports_no_unexpected_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.research_intelligence",
        "aurum_core.edge_intelligence",
        "aurum_core.hypothesis_generation",
        "aurum_core.feature_mining",
        "aurum_core.relationship_discovery",
        "aurum_core.analytics",
    )
    offenders = sorted(
        name
        for name in _all_imports()
        if name.startswith("aurum_core.")
        and name != "aurum_core"
        and not name.startswith(permitted)
    )
    assert offenders == []
