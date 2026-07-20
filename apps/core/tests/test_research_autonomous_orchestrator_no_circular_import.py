"""Structural proof accompanying ADR-0048's own disclosed three-way
disambiguation: `research.autonomous_orchestrator` must never import
`aurum_core.analytics` (execution is reported back, never invoked),
`aurum_core.research_scheduler`, or `aurum_core.research_orchestrator`
(conceptual overlap only, disclosed at length, no import path either
direction). Mirrors
`test_research_opportunity_ranking_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.research.autonomous_orchestrator
import aurum_core.research_orchestrator
import aurum_core.research_scheduler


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


def _orchestrator_root() -> pathlib.Path:
    assert aurum_core.research.autonomous_orchestrator.__file__ is not None
    return pathlib.Path(aurum_core.research.autonomous_orchestrator.__file__).parent


def test_no_autonomous_orchestrator_file_imports_analytics() -> None:
    assert (
        _offenders(_orchestrator_root(), forbidden_prefix="aurum_core.analytics") == []
    )


def test_no_autonomous_orchestrator_file_imports_research_scheduler() -> None:
    assert (
        _offenders(
            _orchestrator_root(), forbidden_prefix="aurum_core.research_scheduler"
        )
        == []
    )


def test_no_autonomous_orchestrator_file_imports_research_orchestrator() -> None:
    assert (
        _offenders(
            _orchestrator_root(), forbidden_prefix="aurum_core.research_orchestrator"
        )
        == []
    )


def test_no_autonomous_orchestrator_file_imports_pipeline() -> None:
    assert (
        _offenders(_orchestrator_root(), forbidden_prefix="aurum_core.pipeline") == []
    )


def test_research_scheduler_does_not_import_autonomous_orchestrator() -> None:
    assert aurum_core.research_scheduler.__file__ is not None
    root = pathlib.Path(aurum_core.research_scheduler.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.research.autonomous_orchestrator")
        == []
    )


def test_research_orchestrator_does_not_import_autonomous_orchestrator() -> None:
    assert aurum_core.research_orchestrator.__file__ is not None
    root = pathlib.Path(aurum_core.research_orchestrator.__file__).parent
    assert (
        _offenders(root, forbidden_prefix="aurum_core.research.autonomous_orchestrator")
        == []
    )


def test_autonomous_orchestrator_imports_both_of_its_own_siblings() -> None:
    """A real, positive proof (not just an absence) -- the first
    subpackage in this arc to integrate with two siblings at once
    (ADR-0048 Context)."""
    names: set[str] = set()
    for path in _orchestrator_root().rglob("*.py"):
        names |= _dotted_names_imported_by(path)
    assert any(
        n == "aurum_core.research.edge_lifecycle"
        or n.startswith("aurum_core.research.edge_lifecycle.")
        or n == "aurum_core.research"
        for n in names
    )
    assert any(
        n == "aurum_core.research.opportunity_ranking"
        or n.startswith("aurum_core.research.opportunity_ranking.")
        or n == "aurum_core.research"
        for n in names
    )


def test_all_three_research_orchestrator_modules_import_successfully_together() -> None:
    """A real proof, not just a static one -- all three modules are
    already imported at the top of this file; if a circular import
    existed, collecting this test file at all would already have
    raised `ImportError`."""
    assert aurum_core.research.autonomous_orchestrator is not None
    assert aurum_core.research_scheduler is not None
    assert aurum_core.research_orchestrator is not None
