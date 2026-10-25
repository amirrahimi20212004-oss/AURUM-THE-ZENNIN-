"""The engine is structurally unable to reach trading code or write research."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from aurum_video.pipeline import check_output_dir
from aurum_video.sources import repo_root

SRC = Path(__file__).resolve().parents[1] / "src" / "aurum_video"
FORBIDDEN = ("aurum_core", "broker", "execution", "nautilus", "mt5", "MetaTrader5")


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text())
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.extend(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            out.append(node.module)
    return out


@pytest.mark.parametrize(
    "path", sorted(SRC.rglob("*.py")), ids=lambda p: str(p.relative_to(SRC))
)
def test_no_module_imports_trading_or_research_code(path: Path) -> None:
    for name in _imports(path):
        assert not any(
            name == f or name.startswith(f + ".") for f in FORBIDDEN
        ), f"{path.name} imports {name}"


@pytest.mark.parametrize(
    "target", ["docs/evidence/p812", "apps/core", "packages/contracts", "docs"]
)
def test_output_into_research_paths_is_refused(target: str) -> None:
    repo = repo_root(Path(__file__).parent)
    with pytest.raises(PermissionError):
        check_output_dir(repo / target / "video-out", repo)


def test_output_into_the_library_is_allowed() -> None:
    repo = repo_root(Path(__file__).parent)
    check_output_dir(repo / "apps" / "video" / "library", repo)
