"""Structural proof accompanying the import-linter contract: none of
the eight source modules `knowledge_graph` reads from import it back --
required to keep `knowledge_graph` a genuine leaf consumer. Mirrors
`test_portfolio_risk_integration.py::test_risk_module_does_not_import_portfolio`.
"""

import ast
import pathlib

import aurum_core.challenger as challenger_package
import aurum_core.discovery as discovery_package
import aurum_core.edge as edge_package
import aurum_core.execution_analysis as execution_analysis_package
import aurum_core.feature_mining as feature_mining_package
import aurum_core.marketdata as marketdata_package
import aurum_core.portfolio as portfolio_package
import aurum_core.research as research_package

_SOURCE_PACKAGES = (
    research_package,
    discovery_package,
    feature_mining_package,
    challenger_package,
    edge_package,
    execution_analysis_package,
    portfolio_package,
    marketdata_package,
)


def _imports_knowledge_graph(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "knowledge_graph" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "knowledge_graph" in alias.name:
                    return True
    return False


def test_no_source_module_imports_knowledge_graph() -> None:
    offenders = []
    for package in _SOURCE_PACKAGES:
        assert package.__file__ is not None
        package_dir = pathlib.Path(package.__file__).parent
        for path in package_dir.rglob("*.py"):
            if _imports_knowledge_graph(path):
                offenders.append(str(path))
    assert offenders == []
