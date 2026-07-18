"""Structural proof accompanying the import-linter contract: no module
anywhere in `aurum_core` imports `analytics` -- it is a pure leaf with
zero named integration points this milestone (ADR-0041). Mirrors
`test_decision_engine_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core


def _imports_analytics(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "analytics" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "analytics" in alias.name:
                    return True
    return False


def test_no_module_imports_analytics() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "analytics" not in path.parts and _imports_analytics(path)
    ]
    assert offenders == []
