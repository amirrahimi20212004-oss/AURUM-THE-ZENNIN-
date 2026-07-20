"""Structural proof accompanying ADR-0047's own disclosed naming
collision: `research.opportunity_ranking` must never import
`aurum_core.pipeline` (the two "Opportunity Ranking Engine" modules
have no import path either direction) or `aurum_core.analytics` (the
one ranking input, Regime Compatibility, deliberately stays
caller-supplied rather than importing `analytics.regime` directly).
Mirrors `test_research_edge_lifecycle_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core
import aurum_core.pipeline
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


def test_no_opportunity_ranking_file_imports_pipeline() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if _imports_any(path, forbidden_prefix="aurum_core.pipeline")
    ]
    assert offenders == []


def test_no_opportunity_ranking_file_imports_analytics() -> None:
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if _imports_any(path, forbidden_prefix="aurum_core.analytics")
    ]
    assert offenders == []


def test_no_opportunity_ranking_file_imports_aurum_core_edge() -> None:
    """The bare top-level `edge` module is unrelated to this milestone
    too -- confirmed absent for completeness alongside `edge_lifecycle`
    itself, which does have a real, legitimate intra-`research` import
    (checked separately, not forbidden)."""
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if _imports_any(path, forbidden_prefix="aurum_core.edge")
    ]
    assert offenders == []


def test_pipeline_does_not_import_opportunity_ranking() -> None:
    assert aurum_core.pipeline.__file__ is not None
    root = pathlib.Path(aurum_core.pipeline.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if _imports_any(
            path, forbidden_prefix="aurum_core.research.opportunity_ranking"
        )
    ]
    assert offenders == []


def test_opportunity_ranking_imports_its_own_sibling_edge_lifecycle() -> None:
    """A real, positive proof (not just an absence) -- `evaluation.py`
    genuinely does import `edge_lifecycle`, an ordinary intra-`research`
    import outside the scope of any cross-module contract (ADR-0047
    Context)."""
    assert aurum_core.research.opportunity_ranking.__file__ is not None
    root = pathlib.Path(aurum_core.research.opportunity_ranking.__file__).parent
    evaluation_path = root / "evaluation.py"
    names = _dotted_names_imported_by(evaluation_path)
    assert any(
        name == "aurum_core.research.edge_lifecycle"
        or name.startswith("aurum_core.research.edge_lifecycle.")
        or name == "aurum_core.research"
        for name in names
    )


def test_both_modules_import_successfully_together_no_runtime_cycle() -> None:
    """A real proof, not just a static one -- both modules are already
    imported at the top of this file; if a circular import existed,
    collecting this test file at all would already have raised
    `ImportError`."""
    assert aurum_core.pipeline is not None
    assert aurum_core.research.opportunity_ranking is not None
