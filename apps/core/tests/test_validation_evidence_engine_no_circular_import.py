"""Structural proof accompanying the import-linter contract (Milestone
29, ADR-0031). At the time this test was written, `validation_evidence_engine`
was "a pure leaf with zero named integration points this milestone" --
scoped deliberately to *that* milestone, since its own six `Protocol`
interfaces (`interfaces.py`) were built with zero concrete
implementations "per the instruction's own 'Implement interfaces only
where calculations belong to future milestones'" (that module's own
docstring).

**Milestone 57 is that future milestone.**
`aurum_core.validation_intelligence.protocols` fulfils all six
Protocols, and is therefore the first, sanctioned consumer -- the
identical "first real consumer arrives, contract updated to name it"
shape `probability` (Milestone 18, ADR-0019) established for `edge`.
Every *other* module in the platform remains forbidden from importing
it, checked just as exhaustively as before.
"""

import ast
import pathlib

import aurum_core

_SANCTIONED_CONSUMERS = frozenset({"validation_intelligence"})
"""Modules permitted to import `validation_evidence_engine`, because
they exist specifically to fulfil its own deliberately-deferred
`Protocol` seam (module docstring). Any addition to this set must be a
real, disclosed integration -- never a silent workaround."""


def _imports_validation_evidence_engine(path: pathlib.Path) -> bool:
    tree = ast.parse(path.read_text(), filename=str(path))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and "validation_evidence_engine" in node.module
        ):
            return True
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "validation_evidence_engine" in alias.name:
                    return True
    return False


def _top_level_package(path: pathlib.Path, *, root: pathlib.Path) -> str:
    relative = path.relative_to(root)
    return relative.parts[0]


def test_no_unsanctioned_module_imports_validation_evidence_engine() -> None:
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if "validation_evidence_engine" not in path.parts
        and _top_level_package(path, root=root) not in _SANCTIONED_CONSUMERS
        and _imports_validation_evidence_engine(path)
    ]
    assert offenders == []


def test_validation_intelligence_genuinely_imports_it() -> None:
    """A positive proof, not just an absence -- the sanctioned consumer
    really does fulfil the deferred Protocols, so the exception above is
    not a vestigial allowance for something that no longer happens."""
    assert aurum_core.__file__ is not None
    root = pathlib.Path(aurum_core.__file__).parent / "validation_intelligence"
    assert any(_imports_validation_evidence_engine(path) for path in root.rglob("*.py"))
