"""Read research evidence at a pinned commit, and nothing else.

The engine never opens a research file through the filesystem. It asks
git for the blob at ``<commit>:<path>``, which has three consequences
that matter more than convenience:

* the input is immutable: a commit hash names exactly one set of bytes;
* an uncommitted, half-finished result cannot leak into a video;
* there is no write path back into research, because this module has no
  file handle on it.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .contract import EvidenceRef

_HEX40 = re.compile(r"^[0-9a-f]{40}$")


class EvidenceError(RuntimeError):
    """Raised when evidence cannot be read exactly as cited."""


def _git(repo_dir: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise EvidenceError(
            f"git {' '.join(args)} failed: {result.stderr.decode(errors='replace').strip()}"
        )
    return result.stdout


@dataclass
class GitEvidence:
    """A read-only view of one repository at one commit."""

    repo_dir: Path
    repo_name: str
    commit: str
    _cache: dict[str, bytes] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not _HEX40.match(self.commit):
            raise EvidenceError(
                f"evidence must be pinned to a full 40-character commit, got {self.commit!r}"
            )
        kind = _git(self.repo_dir, "cat-file", "-t", self.commit).decode().strip()
        if kind != "commit":
            raise EvidenceError(f"{self.commit} is a {kind}, not a commit")

    def read(self, path: str) -> bytes:
        if path not in self._cache:
            self._cache[path] = _git(
                self.repo_dir, "cat-file", "blob", f"{self.commit}:{path}"
            )
        return self._cache[path]

    def exists(self, path: str) -> bool:
        try:
            _git(self.repo_dir, "cat-file", "-e", f"{self.commit}:{path}")
        except EvidenceError:
            return False
        return True

    def list_dir(self, path: str) -> list[str]:
        out = _git(self.repo_dir, "ls-tree", "--name-only", f"{self.commit}:{path}")
        return [line for line in out.decode().splitlines() if line]

    def sha256(self, path: str) -> str:
        return hashlib.sha256(self.read(path)).hexdigest()

    def ref(self, path: str, pointer: str) -> EvidenceRef:
        return EvidenceRef(
            repo=self.repo_name,
            commit=self.commit,
            path=path,
            blob_sha256=self.sha256(path),
            pointer=pointer,
        )

    # --- typed reads -----------------------------------------------------

    def json(self, path: str) -> Any:
        return json.loads(self.read(path))

    def json_at(self, path: str, pointer: str) -> tuple[Any, EvidenceRef]:
        """Resolve a JSON pointer. A missing key raises; it never defaults."""
        return resolve_pointer(self.json(path), pointer), self.ref(path, pointer)

    def text_line(self, path: str, needle: str) -> tuple[str, EvidenceRef]:
        """The one line of a text file containing `needle`.

        Matching by content rather than line number means an edit above the
        quote cannot silently shift the citation onto a different sentence;
        zero or several matches is an error, not a guess.
        """
        lines = self.read(path).decode().splitlines()
        hits = [i for i, line in enumerate(lines) if needle in line]
        if len(hits) != 1:
            raise EvidenceError(
                f"{path}: {needle!r} matches {len(hits)} lines, need exactly 1"
            )
        n = hits[0]
        return lines[n], self.ref(path, f"L{n + 1}")

    def python_constant(self, path: str, name: str) -> tuple[Any, EvidenceRef]:
        """A module-level literal assignment ``NAME = <literal>``, parsed
        with `ast` so the research module is never imported or executed."""
        import ast

        tree = ast.parse(self.read(path).decode())
        for node in tree.body:
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                targets = [node.target]
            else:
                continue
            if any(isinstance(t, ast.Name) and t.id == name for t in targets):
                value_node = node.value
                assert value_node is not None
                return ast.literal_eval(value_node), self.ref(path, f"code:{name}")
        raise EvidenceError(f"{path}: no module-level constant {name}")

    def branches_containing(self) -> list[str]:
        out = _git(self.repo_dir, "branch", "-a", "--contains", self.commit)
        return [line.strip().lstrip("* ").strip() for line in out.decode().splitlines()]


def resolve_pointer(doc: Any, pointer: str) -> Any:
    if pointer in ("", "/"):
        return doc
    if not pointer.startswith("/"):
        raise EvidenceError(f"JSON pointer must start with '/': {pointer!r}")
    node = doc
    for raw in pointer[1:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            node = node[int(token)]
        elif isinstance(node, dict):
            if token not in node:
                raise EvidenceError(f"JSON pointer {pointer!r}: no key {token!r}")
            node = node[token]
        else:
            raise EvidenceError(f"JSON pointer {pointer!r} walks into a scalar")
    return node


def repo_root(start: Path) -> Path:
    return Path(_git(start, "rev-parse", "--show-toplevel").decode().strip())
