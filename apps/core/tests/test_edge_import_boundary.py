"""Adversarial proof for the `apps/core/pyproject.toml` edge contract:
Milestone 16 established "edge is common-only"; Milestone 17 (the
evidence pipeline, ADR-0018) widened this to also permit `research` and
`paper` (a read-only, pull-based dependency `edge.ingestion` needs to
build an `EdgeObservation` from an already-persisted, already-terminal
trade record) while keeping every other module — including `shadow`,
which never simulates a fill and has nothing terminal to observe —
forbidden.

Drives the real `lint-imports` CLI (the exact binary `make check`'s
`import-lint` target invokes) against a small, synthetic `aurum_core`
package built fresh in a temp directory for each test — the identical
approach `test_api_import_boundary.py` already established for
Milestone 15 Part B, applied here to `edge`'s own contract.
"""

import subprocess
import sys
from pathlib import Path

import pytest

_CONTRACT_TOML = """
[tool.importlinter]
root_packages = ["aurum_core"]

[[tool.importlinter.contracts]]
name = "edge may not directly import anything beyond common/research/paper"
type = "forbidden"
source_modules = ["aurum_core.edge"]
forbidden_modules = [
    "aurum_core.api", "aurum_core.marketdata", "aurum_core.intelligence",
    "aurum_core.strategies", "aurum_core.risk", "aurum_core.pipeline",
    "aurum_core.signals", "aurum_core.learning",
    "aurum_core.registry", "aurum_core.audit", "aurum_core.ai_gateway",
    "aurum_core.shadow", "aurum_core.challenger",
]
allow_indirect_imports = "True"
"""


def _lint_imports_binary() -> Path:
    return Path(sys.executable).parent / "lint-imports"


def _run_lint_imports(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(_lint_imports_binary()), "--config", str(root / "pyproject.toml")],
        cwd=root,
        env={"PYTHONPATH": str(root)},
        capture_output=True,
        text=True,
        timeout=30,
    )


def _write_package(
    root: Path, *, edge_init_body: str, extra_modules: dict[str, str]
) -> None:
    (root / "aurum_core").mkdir(parents=True, exist_ok=True)
    (root / "aurum_core" / "__init__.py").write_text("")
    (root / "aurum_core" / "edge").mkdir(exist_ok=True)
    (root / "aurum_core" / "edge" / "__init__.py").write_text(edge_init_body)
    for dotted_path, body in extra_modules.items():
        module_path = root / "aurum_core" / Path(*dotted_path.split("."))
        module_path.parent.mkdir(parents=True, exist_ok=True)
        module_path.with_suffix(".py").write_text(body)
        package_dir = module_path.parent
        while package_dir != root / "aurum_core":
            init_file = package_dir / "__init__.py"
            if not init_file.exists():
                init_file.write_text("")
            package_dir = package_dir.parent
    (root / "pyproject.toml").write_text(_CONTRACT_TOML)


@pytest.mark.parametrize(
    "forbidden_module",
    ["shadow", "challenger", "risk", "pipeline", "intelligence", "strategies"],
)
def test_edge_importing_any_other_module_is_caught(
    tmp_path: Path, forbidden_module: str
) -> None:
    """`shadow` in particular: Milestone 17 deliberately excludes shadow
    from ingestion (it never simulates a fill, ADR-0013), so `edge`
    still has no legitimate reason to import it directly."""
    _write_package(
        tmp_path,
        edge_init_body=f"from aurum_core.{forbidden_module} import Something\n",
        extra_modules={f"{forbidden_module}.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout
    assert f"aurum_core.{forbidden_module}" in result.stdout


def test_edge_importing_common_is_not_caught(tmp_path: Path) -> None:
    _write_package(
        tmp_path,
        edge_init_body="from aurum_core.common import Something\n",
        extra_modules={"common.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0


@pytest.mark.parametrize("allowed_module", ["research", "paper"])
def test_edge_importing_research_or_paper_directly_is_allowed(
    tmp_path: Path, allowed_module: str
) -> None:
    """Milestone 17: `edge.ingestion` reads already-persisted, already-
    terminal `research`/`paper` records — a direct import of either is
    now legitimate."""
    _write_package(
        tmp_path,
        edge_init_body=f"from aurum_core.{allowed_module} import Something\n",
        extra_modules={f"{allowed_module}.__init__": "Something = object()\n"},
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0


def test_edge_reaching_pipeline_transitively_through_research_is_allowed(
    tmp_path: Path,
) -> None:
    """The precise scenario `allow_indirect_imports = "True"` exists
    for: `research` (which `edge` may import) itself legitimately
    imports `pipeline` (which `edge` may not import *directly*) — that
    transitive path must not be flagged, mirroring the pre-existing
    "research may not directly import marketdata" contract's identical
    use of this flag for the identical structural reason."""
    _write_package(
        tmp_path,
        edge_init_body="from aurum_core.research import Something\n",
        extra_modules={
            "research.__init__": "from aurum_core.pipeline import Something\n",
            "pipeline.__init__": "Something = object()\n",
        },
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode == 0


def test_edge_reaching_pipeline_directly_is_still_caught_despite_indirect_allowance(
    tmp_path: Path,
) -> None:
    """`allow_indirect_imports` only excuses a *transitive* path — a
    direct `edge -> pipeline` import must remain forbidden even though
    the same target is reachable transitively via `research`."""
    _write_package(
        tmp_path,
        edge_init_body=(
            "from aurum_core.research import Something\n"
            "from aurum_core.pipeline import SomethingElse\n"
        ),
        extra_modules={
            "research.__init__": "from aurum_core.pipeline import Something\n",
            "pipeline.__init__": ("Something = object()\nSomethingElse = object()\n"),
        },
    )
    result = _run_lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout
    assert "aurum_core.pipeline" in result.stdout
