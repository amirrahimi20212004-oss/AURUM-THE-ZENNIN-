"""Structural proof of ADR-0058's architectural decisions.

Three things are proved here that no unit test can prove:

1. **The package never promotes, executes, mutates or presents.**
2. **The internal layering holds** -- each capability is a
   self-contained layer and nothing downstream is imported by anything
   upstream. This is what lets the package grow into a broader research
   intelligence subsystem (anomaly detection, feature discovery,
   research planning) without those additions having to touch hypothesis
   generation.
3. **Milestone 55 integration creates no cycle** -- one of the
   milestone's own Success Criteria.
"""

import ast
import pathlib

import pytest

import aurum_core
import aurum_core.edge_intelligence
import aurum_core.hypothesis_generation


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
    assert aurum_core.hypothesis_generation.__file__ is not None
    return pathlib.Path(aurum_core.hypothesis_generation.__file__).parent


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
    ("observations", []),
    ("scoring", []),
    ("identifiers", []),
    ("patterns", ["observations", "identifiers"]),
    ("relationships", ["observations", "identifiers", "patterns"]),
    ("hypotheses", ["observations", "identifiers", "relationships"]),
    ("ranking", ["observations", "hypotheses", "scoring"]),
    ("duplicates", ["hypotheses", "scoring"]),
    ("queue", ["duplicates", "hypotheses", "identifiers", "ranking"]),
    (
        "explanation",
        ["duplicates", "hypotheses", "ranking", "scoring"],
    ),
]
"""The declared dependency order. `engine` is exempt -- composing every
layer is its whole job."""


@pytest.mark.parametrize(("module", "permitted"), _LAYERS)
def test_module_respects_its_layer(module: str, permitted: list[str]) -> None:
    """A layer importing something it should not is how a modular
    package quietly becomes a monolith."""
    prefix = "aurum_core.hypothesis_generation."
    actual = {
        name[len(prefix) :].split(".")[0]
        for name in _module_imports(module)
        if name.startswith(prefix)
    }
    assert actual <= set(
        permitted
    ), f"{module} imports {sorted(actual - set(permitted))}"


def test_observations_is_a_leaf() -> None:
    """The shared substrate imports nothing from this package, so any
    future capability can build on it."""
    prefix = "aurum_core.hypothesis_generation"
    assert not any(name.startswith(prefix) for name in _module_imports("observations"))


def test_scoring_knows_nothing_about_hypotheses() -> None:
    """`scoring` is the reusable prioritisation primitive; coupling it
    to hypotheses would force a copy for any future capability."""
    assert not any("hypotheses" in name for name in _module_imports("scoring"))


def test_patterns_does_not_import_hypotheses() -> None:
    """Pattern Discovery is independently usable -- a future anomaly
    detector consumes it without touching hypothesis generation."""
    assert not any("hypotheses" in name for name in _module_imports("patterns"))


def test_relationships_does_not_import_hypotheses() -> None:
    assert not any("hypotheses" in name for name in _module_imports("relationships"))


def test_engine_imports_every_layer() -> None:
    """Composition happens in exactly one place."""
    imports = _module_imports("engine")
    for module in ("patterns", "relationships", "hypotheses", "ranking", "queue"):
        assert any(module in name for name in imports), module


def test_no_layer_imports_the_engine() -> None:
    """Nothing reaches back up to the composer."""
    for path in _root().rglob("*.py"):
        if path.name in ("engine.py", "__init__.py"):
            continue
        assert not any(
            name.endswith(".engine") for name in _dotted_names(path)
        ), path.name


# --- never promotes, executes, mutates or presents ---------------------------------


def test_never_imports_the_hypothesis_engine() -> None:
    """Milestone 28 owns registration and the accept/reject lifecycle.
    Importing it is how "generates but never promotes" would break."""
    assert _offenders(forbidden_prefix="aurum_core.hypothesis_engine") == []


def test_never_imports_the_relationship_discovery_module() -> None:
    """Milestone 27 is a different, persisted system; ADR-0058 records
    why the two stay separate."""
    assert _offenders(forbidden_prefix="aurum_core.relationship_discovery") == []


def test_never_imports_a_presentation_module() -> None:
    assert _offenders(forbidden_prefix="aurum_core.operator") == []


def test_never_imports_portfolio() -> None:
    """It must never mutate portfolio state."""
    assert _offenders(forbidden_prefix="aurum_core.portfolio") == []


def test_declares_no_sqlalchemy_models() -> None:
    """Schema-less: nothing here persists."""
    assert not any(name.startswith("sqlalchemy") for name in _all_imports())


def test_owns_no_migration() -> None:
    migrations = pathlib.Path(__file__).resolve().parents[1] / "migrations" / "versions"
    offenders = [
        str(path)
        for path in migrations.glob("*.py")
        if "hypothesis_generation" in path.read_text()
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
    ],
)
def test_never_calls_a_promotion_or_persistence_function(mutator: str) -> None:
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


# --- forbidden modules -------------------------------------------------------------

_FORBIDDEN_PREFIXES = [
    "aurum_core.api",
    "aurum_core.marketdata",
    "aurum_core.strategies",
    "aurum_core.risk",
    "aurum_core.pipeline",
    "aurum_core.signals",
    "aurum_core.learning",
    "aurum_core.registry",
    "aurum_core.audit",
    "aurum_core.ai_gateway",
    "aurum_core.shadow",
    "aurum_core.paper",
    "aurum_core.challenger",
    "aurum_core.probability",
    "aurum_core.execution_analysis",
    "aurum_core.discovery",
    "aurum_core.research_scheduler",
    "aurum_core.validation_evidence_engine",
    "aurum_core.monte_carlo_scenario_engine",
    "aurum_core.behavioural_finance",
    "aurum_core.market_universe",
    "aurum_core.research_registry",
    "aurum_core.strategy_evolution",
    "aurum_core.alpha_discovery",
    "aurum_core.research_orchestrator",
    "aurum_core.portfolio_intelligence",
    "aurum_core.decision_engine",
    "aurum_core.analytics",
    "aurum_core.portfolio",
    "aurum_core.operator",
]


@pytest.mark.parametrize("forbidden_prefix", _FORBIDDEN_PREFIXES)
def test_no_file_imports_forbidden_module(forbidden_prefix: str) -> None:
    assert _offenders(forbidden_prefix=forbidden_prefix) == []


def test_forbidden_prefix_list_matches_the_contract() -> None:
    assert len(_FORBIDDEN_PREFIXES) == 30


# --- Edge Intelligence integration without a cycle ---------------------------------


def test_reuses_the_edge_intelligence_identifier_primitive() -> None:
    """Positive proof of reuse: the SHA-256 helper is Milestone 55's,
    not a second copy."""
    assert any(
        name.startswith("aurum_core.edge_intelligence") for name in _all_imports()
    )


def test_edge_intelligence_does_not_import_this_package() -> None:
    """The Success Criterion: integrate with Edge Intelligence without
    creating dependency cycles."""
    assert aurum_core.edge_intelligence.__file__ is not None
    root = pathlib.Path(aurum_core.edge_intelligence.__file__).parent
    offenders = [
        path.name
        for path in root.rglob("*.py")
        if any("hypothesis_generation" in name for name in _dotted_names(path))
    ]
    assert offenders == []


def test_both_packages_import_together() -> None:
    """A real proof, not a static one -- a cycle would have raised
    `ImportError` during collection."""
    assert aurum_core.hypothesis_generation is not None
    assert aurum_core.edge_intelligence is not None
    assert aurum_core is not None


def test_imports_no_unexpected_aurum_core_module() -> None:
    """The complete positive statement of the boundary."""
    permitted = (
        "aurum_core.common",
        "aurum_core.hypothesis_generation",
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
