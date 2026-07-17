"""Structural proof accompanying the import-linter contract: no module
anywhere in `aurum_core` imports `hypothesis_engine` -- it is a pure
leaf with zero named integration points this milestone (ADR-0030).
Mirrors `test_relationship_discovery_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core


def _imports_hypothesis_engine(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "hypothesis_engine" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "hypothesis_engine" in alias.name:
                    return True
    return False


def test_no_module_imports_hypothesis_engine() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "hypothesis_engine" not in path.parts and _imports_hypothesis_engine(path)
    ]
    assert offenders == []
