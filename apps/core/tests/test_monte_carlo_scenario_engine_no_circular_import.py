"""Structural proof accompanying the import-linter contract: no module
anywhere in `aurum_core` imports `monte_carlo_scenario_engine` -- it is
a pure leaf with zero named integration points this milestone
(ADR-0032). Mirrors
`test_validation_evidence_engine_no_circular_import.py`.
"""

import ast
import pathlib

import aurum_core


def _imports_monte_carlo_scenario_engine(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "monte_carlo_scenario_engine" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "monte_carlo_scenario_engine" in alias.name:
                    return True
    return False


def test_no_module_imports_monte_carlo_scenario_engine() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "monte_carlo_scenario_engine" not in path.parts
        and _imports_monte_carlo_scenario_engine(path)
    ]
    assert offenders == []
