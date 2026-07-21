"""Structural proof accompanying ADR-0049's own disclosed read-only,
three-sibling integration: `research.explainability` must never import
`aurum_core.analytics` (it reads governed sibling facts, never performs
analytics itself), and must genuinely import all three of its own
siblings (`edge_lifecycle`, `opportunity_ranking`,
`autonomous_orchestrator`) -- the first subpackage in this arc to do so
at once. Mirrors `test_research_autonomous_orchestrator_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.research.autonomous_orchestrator
import aurum_core.research.edge_lifecycle
import aurum_core.research.explainability
import aurum_core.research.opportunity_ranking


def _dotted_names_imported_by(path: pathlib.Path) -> set[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
    return names


def _imports_any(path: pathlib.Path, *, forbidden_prefix: str) -> bool:
    for name in _dotted_names_imported_by(path):
        if name == forbidden_prefix or name.startswith(f"{forbidden_prefix}."):
            return True
    return False


def _offenders(root: pathlib.Path, *, forbidden_prefix: str) -> list[str]:
    return [
        str(path)
        for path in root.rglob("*.py")
        if _imports_any(path, forbidden_prefix=forbidden_prefix)
    ]


def _explainability_root() -> pathlib.Path:
    assert aurum_core.research.explainability.__file__ is not None
    return pathlib.Path(aurum_core.research.explainability.__file__).parent


def test_no_explainability_file_imports_analytics() -> None:
    assert (
        _offenders(_explainability_root(), forbidden_prefix="aurum_core.analytics")
        == []
    )


def test_no_explainability_file_imports_pipeline() -> None:
    assert (
        _offenders(_explainability_root(), forbidden_prefix="aurum_core.pipeline") == []
    )


def test_no_explainability_file_imports_ai_gateway() -> None:
    assert (
        _offenders(_explainability_root(), forbidden_prefix="aurum_core.ai_gateway")
        == []
    )


def test_no_explainability_file_imports_api() -> None:
    assert _offenders(_explainability_root(), forbidden_prefix="aurum_core.api") == []


def test_edge_lifecycle_does_not_import_explainability() -> None:
    assert aurum_core.research.edge_lifecycle.__file__ is not None
    root = pathlib.Path(aurum_core.research.edge_lifecycle.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.research.explainability") == []


def test_opportunity_ranking_does_not_import_explainability() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.research.explainability") == []


def test_autonomous_orchestrator_does_not_import_explainability() -> None:
    assert aurum_core.research.autonomous_orchestrator.__file__ is not None
    root = pathlib.Path(aurum_core.research.autonomous_orchestrator.__file__).parent
    assert _offenders(root, forbidden_prefix="aurum_core.research.explainability") == []


def test_explainability_imports_all_three_of_its_own_siblings() -> None:
    """A real, positive proof (not just an absence) -- the first
    subpackage in this arc to integrate with three siblings at once
    (ADR-0049 Context)."""
    names: set[str] = set()
    for path in _explainability_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.edge_lifecycle"
        or n.startswith("aurum_core.research.edge_lifecycle.")
        for n in names
    )
    assert any(
        n == "aurum_core.research.opportunity_ranking"
        or n.startswith("aurum_core.research.opportunity_ranking.")
        for n in names
    )
    assert any(
        n == "aurum_core.research.autonomous_orchestrator"
        or n.startswith("aurum_core.research.autonomous_orchestrator.")
        for n in names
    )


def test_explainability_never_imports_a_sibling_mutator_module_it_should_not() -> None:
    """`facts.py` is the sole point of contact with the three siblings
    for *reading facts*; `sections.py` imports sibling value types only
    (`Edge`, `EdgeHealth`, ...) for its own function signatures;
    `__init__.py` re-exports `KNOWN_ANALYSIS_TYPES` from `edge_lifecycle`
    directly (ADR-0049 Context: a disclosed departure from
    "reimplement independently" for a bare, parameterless label set).
    No *other* file in the subpackage imports a sibling directly."""
    exempt = {"facts.py", "sections.py", "__init__.py"}
    for path in _explainability_root().rglob("*.py"):
        if path.name in exempt:
            continue
        names = _dotted_names_imported_by(path)
        for sibling in (
            "aurum_core.research.edge_lifecycle",
            "aurum_core.research.opportunity_ranking",
            "aurum_core.research.autonomous_orchestrator",
        ):
            offending = [
                n for n in names if n == sibling or n.startswith(f"{sibling}.")
            ]
            assert not offending, f"{path} imports {offending}"


def test_all_four_research_subpackages_import_successfully_together() -> None:
    """A real proof, not just a static one -- all four subpackages are
    already imported at the top of this file; if a circular import
    existed, collecting this test file at all would already have
    raised `ImportError`."""
    assert aurum_core.research.explainability is not None
    assert aurum_core.research.edge_lifecycle is not None
    assert aurum_core.research.opportunity_ranking is not None
    assert aurum_core.research.autonomous_orchestrator is not None
