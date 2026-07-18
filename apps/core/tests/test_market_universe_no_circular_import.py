"""Structural proof accompanying the import-linter contract: no module
anywhere in `aurum_core` imports `market_universe` -- it is a pure leaf
with zero named integration points this milestone (ADR-0034). Mirrors
`test_behavioural_finance_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core


def _imports_market_universe(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "market_universe" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "market_universe" in alias.name:
                    return True
    return False


def test_no_module_imports_market_universe() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "market_universe" not in path.parts and _imports_market_universe(path)
    ]
    assert offenders == []
