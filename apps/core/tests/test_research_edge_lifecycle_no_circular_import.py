"""Structural proof accompanying ADR-0046's own disclosed import-cycle
risk: `aurum_core.edge` (Milestone 16/17) already imports `research`, so
`research.edge_lifecycle` must never import `aurum_core.edge` back --
that would be a genuine circular import, not merely a style violation.
This is why `EdgeEvidence.analysis_reference` is an opaque string
instead of a validated reference. Mirrors
`test_research_registry_no_circular_import.py`, adapted from "is a leaf"
to "does not import back into the one module that already imports it."
"""

import ast
import pathlib

import aurum_core
import aurum_core.edge
import aurum_core.research.edge_lifecycle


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


def _imports_aurum_core_edge(path: pathlib.Path) -> bool:
    for name in _dotted_names_imported_by(path):
        if name == "aurum_core.edge" or name.startswith("aurum_core.edge."):
            return True
    return False


def test_no_edge_lifecycle_file_imports_aurum_core_edge() -> None:
    assert aurum_core.research.edge_lifecycle.__file__ is not None
    root = pathlib.Path(aurum_core.research.edge_lifecycle.__file__).parent
    offenders = [
        str(path) for path in root.rglob("*.py") if _imports_aurum_core_edge(path)
    ]
    assert offenders == []


def test_aurum_core_edge_does_not_import_research_edge_lifecycle() -> None:
    """The existing direction (`aurum_core.edge` -> `research`) is
    established and fine (ADR-0017/0018) -- but it must not additionally
    reach into `research.edge_lifecycle` specifically, which would still
    be a needless, undisclosed coupling even though not a cycle."""
    assert aurum_core.edge.__file__ is not None
    root = pathlib.Path(aurum_core.edge.__file__).parent
    offenders = []
    for path in root.rglob("*.py"):
        names = _dotted_names_imported_by(path)
        if any(
            name == "aurum_core.research.edge_lifecycle"
            or name.startswith("aurum_core.research.edge_lifecycle.")
            for name in names
        ):
            offenders.append(str(path))
    assert offenders == []


def test_both_modules_import_successfully_together_no_runtime_cycle() -> None:
    """A real proof, not just a static one: both modules are already
    imported at the top of this file (required for their own `__file__`
    introspection above) -- if a circular import existed, collecting
    this test file at all would already have raised `ImportError`."""
    assert aurum_core.edge is not None
    assert aurum_core.research.edge_lifecycle is not None


def test_no_module_anywhere_imports_edge_lifecycle_from_within_aurum_core_edge_package() -> (
    None
):
    """Belt-and-suspenders: scans every file under `aurum_core.edge`'s
    own package tree (not just its `__init__.py`) for the forbidden
    import, mirroring the whole-tree scan style of
    `test_research_registry_no_circular_import.py`."""
    assert aurum_core.__file__ is not None
    edge_root = pathlib.Path(aurum_core.edge.__file__).parent
    for path in edge_root.rglob("*.py"):
        names = _dotted_names_imported_by(path)
        assert not any(
            name == "aurum_core.research.edge_lifecycle"
            or name.startswith("aurum_core.research.edge_lifecycle.")
            for name in names
        ), f"{path} imports research.edge_lifecycle, creating a needless coupling"
