"""Common protected-data guard (GMI-1 / prereg v1.1 §7).

* Wraps the FROZEN TPI guard (research/tpi/framework/build_catalogue.py, imported unchanged) and refuses, in addition,
  the derived files that contain holdout-period values (market.pkl, bias.npy), the LSE 2022-2026 sidecar and any
  2022+ dated name.
* Asserts timestamps < 2022-01-01.
* Verifies the pinned frozen files against the v1.1 freeze record before any run.
* AST allow-list checker for the state / transition modules.
* D1 data isolation: an audit hook that refuses (and records) any open() under /home/user/aurum_data.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA_ROOT = "/home/user/aurum_data"
FREEZE_V11 = ROOT / "research/mbil/FREEZE_RECORD_SUI1_PREREG_v1_1.json"
END_NS = 1_640_995_200 * 1_000_000_000            # 2022-01-01T00:00:00Z

sys.path.insert(0, str(ROOT / "research/tpi/framework"))
import build_catalogue as BC  # noqa: E402  (frozen; imported unchanged, never modified)

EXTRA_REFUSED = {"market.pkl", "bias.npy", "NQ_1m_2022_2026.parquet.json"}
_DATE = re.compile(r"20(2[2-9])[-_]?\d{2}[-_]?\d{2}")


class ProtectedDataError(PermissionError):
    pass


def refuse(path) -> Path:
    """Return the path if permitted; raise ProtectedDataError otherwise. Never opens the file."""
    p = Path(path)
    try:
        BC.guard(p)
    except PermissionError as e:
        raise ProtectedDataError(str(e)) from None
    name = p.name.replace("_20220101.", ".")
    if p.name in EXTRA_REFUSED or _DATE.search(name) or "2022_2026" in p.name:
        raise ProtectedDataError(f"protected file refused: {p.name}")
    return p


def assert_before_2022(ns) -> None:
    import numpy as np
    a = np.asarray(ns, dtype=np.int64)
    if a.size and int(a.max()) >= END_NS:
        raise ProtectedDataError("timestamp at or after 2022-01-01 refused")


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frozen_hash_check() -> dict:
    """Pinned frozen files and v1.0 documents must equal the v1.1 freeze record; raises otherwise."""
    rec = json.loads(FREEZE_V11.read_text())
    out = {}
    for group in ("pinned_reused_files", "v1_0_files_verified_unchanged", "files"):
        for rel, want in rec[group].items():
            got = sha256(ROOT / rel)
            if got != want:
                raise RuntimeError(f"frozen file changed: {rel}")
            out[rel] = got
    return out


def ast_imports(path) -> list[tuple[str, int]]:
    """(module, level) for every import in a file."""
    tree = ast.parse(Path(path).read_text())
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(a.name, 0) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.module is None:
                found += [(a.name, node.level) for a in node.names]
            else:
                found.append((node.module or "", node.level))
    return found


STDLIB_OK = {"__future__", "math", "json", "hashlib", "dataclasses", "typing", "collections", "itertools", "functools"}
ALLOWED_LOCAL = {"bars30", "state", "transitions", "sessions"}
FORBIDDEN_LOCAL = {"retro", "gates", "synth", "availability", "run_d1"}


def allowlist_violations(path) -> list[str]:
    bad = []
    for mod, level in ast_imports(path):
        top = mod.split(".")[0]
        if level:                                     # relative import inside sui1
            if top not in ALLOWED_LOCAL:
                bad.append(f"relative import {mod}")
        elif top == "numpy" or top in STDLIB_OK:
            continue
        else:
            bad.append(f"import {mod}")
    return bad


class _Isolation:
    active = False
    violations: list[str] = []
    installed = False


def _hook(event, args):
    if not _Isolation.active or event != "open" or not args:
        return
    p = args[0]
    if isinstance(p, int):
        return
    s = str(p)
    if s.startswith(DATA_ROOT):
        _Isolation.violations.append(s)
        raise ProtectedDataError(f"D1 data isolation: open refused: {s}")


def start_isolation() -> None:
    if not _Isolation.installed:
        sys.addaudithook(_hook)
        _Isolation.installed = True
    _Isolation.violations = []
    _Isolation.active = True


def stop_isolation() -> list[str]:
    _Isolation.active = False
    return list(_Isolation.violations)
