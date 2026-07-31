"""Structural proof accompanying the import-linter contract (Milestone
43, ADR-0041). At the time this test was written, `analytics` was "a
pure leaf with zero named integration points this milestone" -- scoped
deliberately to *that* milestone.

**Milestone 58 is a real, disclosed consumer.** `aurum_core.research_
intelligence.regime_discovery` reuses `analytics.regime
.classify_market_state` directly (never this module's persisted,
versioned `RegimeAnalysis` entity -- ADR-0060 Context), the identical
"first real consumer arrives, contract updated to name it" shape
`probability` (Milestone 18, ADR-0019) established for `edge`, and
`validation_intelligence` (Milestone 57, ADR-0059) established for
`validation_evidence_engine`. Every *other* module in the platform
remains forbidden from importing it, checked just as exhaustively as
before.
"""

import ast
import pathlib

import aurum_core

_SANCTIONED_CONSUMERS = frozenset({"research_intelligence"})
"""Modules permitted to import `analytics`, because they genuinely
reuse its pure classifier (module docstring). Any addition to this set
must be a real, disclosed integration -- never a silent workaround."""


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


def _top_level_package(path: pathlib.Path, *, root: pathlib.Path) -> str:
    relative = path.relative_to(root)
    return relative.parts[0]


def test_no_unsanctioned_module_imports_analytics() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "analytics" not in path.parts
        and _top_level_package(path, root=root) not in _SANCTIONED_CONSUMERS
        and _imports_analytics(path)
    ]
    assert offenders == []


def test_research_intelligence_genuinely_imports_it() -> None:
    """A positive proof, not just an absence -- the sanctioned consumer
    really does reuse the pure classifier, so the exception above is not
    a vestigial allowance for something that no longer happens."""
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent / "research_intelligence"
    assert any(_imports_analytics(path) for path in root.rglob("*.py"))
