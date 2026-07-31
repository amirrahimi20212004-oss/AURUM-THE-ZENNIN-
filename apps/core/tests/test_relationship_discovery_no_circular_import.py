"""Structural proof accompanying the import-linter contract (Milestone
27, ADR-0029). At the time this test was written, `relationship_
discovery` was "a pure leaf with zero named integration points this
milestone" -- scoped deliberately to *that* milestone.

**Milestone 58 is a real, disclosed consumer.** `aurum_core.research_
intelligence.relationship_discovery` reuses `relationship_discovery
.statistics`'s pure, `Decimal`-only functions directly (never this
module's schema or persisted lifecycle -- ADR-0060 Context), the
identical "first real consumer arrives, contract updated to name it"
shape `probability` (Milestone 18, ADR-0019) established for `edge`,
and `validation_intelligence` (Milestone 57, ADR-0059) established for
`validation_evidence_engine`. Every *other* module in the platform
remains forbidden from importing it, checked just as exhaustively as
before.
"""

import ast
import pathlib

import aurum_core

_SANCTIONED_CONSUMERS = frozenset({"research_intelligence"})
"""Modules permitted to import `relationship_discovery`, because they
genuinely reuse its pure statistical functions (module docstring). Any
addition to this set must be a real, disclosed integration -- never a
silent workaround."""


def _imports_relationship_discovery(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "relationship_discovery" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "relationship_discovery" in alias.name:
                    return True
    return False


def _top_level_package(path: pathlib.Path, *, root: pathlib.Path) -> str:
    relative = path.relative_to(root)
    return relative.parts[0]


def test_no_unsanctioned_module_imports_relationship_discovery() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "relationship_discovery" not in path.parts
        and _top_level_package(path, root=root) not in _SANCTIONED_CONSUMERS
        and _imports_relationship_discovery(path)
    ]
    assert offenders == []


def test_research_intelligence_genuinely_imports_it() -> None:
    """A positive proof, not just an absence -- the sanctioned consumer
    really does reuse the pure statistics, so the exception above is not
    a vestigial allowance for something that no longer happens."""
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent / "research_intelligence"
    assert any(_imports_relationship_discovery(path) for path in root.rglob("*.py"))
