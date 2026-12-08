"""Read-only artefact inventory for the forensic dossier (Part 10).

Reads files; writes only research/dossier/ARTEFACT_INVENTORY.csv and EXTERNAL_DATA_INVENTORY.csv.
Never opens a data file's contents beyond hashing bytes (no parsing, so protected files are not "used").
"""
from __future__ import annotations

import csv
import hashlib
import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATA = Path("/home/user/aurum_data")
PROTECTED_MARKERS = ("2022", "2023", "2024", "2025", "2026")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def category(rel: str) -> str:
    name = rel.rsplit("/", 1)[-1]
    if name.startswith("FREEZE_RECORD"):
        return "freeze_record"
    if name.startswith("APPROVAL") or "APPROVED_CAPS" in name:
        return "approval"
    if "/tests/" in rel or name.startswith("test_"):
        return "test"
    if name.endswith(".py"):
        return "code"
    if name.endswith(".sql"):
        return "query"
    if name.endswith(".md"):
        return "document"
    if name.endswith((".log", ".txt")):
        return "log"
    if name.endswith((".json", ".jsonl", ".csv", ".parquet", ".npz", ".npy")):
        return "output_or_data"
    if name.endswith((".png", ".jpg", ".jpeg", ".svg", ".html")):
        return "figure"
    return "other"


def main() -> None:
    files = subprocess.run(["git", "ls-files", "research", "docs", "*.md"], cwd=REPO, capture_output=True,
                           text=True, check=True).stdout.split()
    rows = []
    for rel in sorted(set(files)):
        p = REPO / rel
        if not p.is_file() or rel.startswith("research/dossier/"):
            continue
        top = rel.split("/")[1] if rel.startswith("research/") and rel.count("/") >= 2 else rel.split("/")[0]
        rows.append({"path": rel, "area": top, "category": category(rel), "bytes": p.stat().st_size,
                     "sha256": sha(p)})
    with open(OUT / "ARTEFACT_INVENTORY.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    ext = []
    if DATA.exists():
        for p in sorted(DATA.rglob("*")):
            if not p.is_file():
                continue
            rel = str(p.relative_to(DATA))
            stem = p.name
            prot = any(m in stem for m in PROTECTED_MARKERS) and not stem.endswith("_20220101.dbn.zst")
            ext.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha(p),
                        "protected_or_contaminated_by_name": "YES" if prot else ""})
        with open(OUT / "EXTERNAL_DATA_INVENTORY.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(ext[0]))
            w.writeheader()
            w.writerows(ext)
    print(len(rows), "repo artefacts;", len(ext), "external data files")


if __name__ == "__main__":
    main()
