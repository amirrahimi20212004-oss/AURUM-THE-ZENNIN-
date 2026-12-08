"""Cross-study isolation for the joint 2010-2016 validation.

Rules (enforced and tested):
1. Each study writes only inside its own output directory, and each output file can be written once.
2. MMF code never imports M-R2 run code or reads M-R2 outputs; M-R2 code never imports MMF code or reads MMF outputs.
   Both may import the shared data layer (research/joint/jdata.py) and Aurum's general libraries.
3. Neither study's frozen specification may change after the other's results exist (ledger order record).
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDIES = {
    "MMF": dict(code=[ROOT / "research/forecasting"], out=ROOT / "research/forecasting/out_2010_2016",
                forbidden_imports={"run_mr2", "mr2", "power_sim_v2"},
                forbidden_paths=["market_intelligence/mr2/out_2010_2016"]),
    "MR2": dict(code=[ROOT / "research/market_intelligence/mr2"], out=ROOT / "research/market_intelligence/mr2/out_2010_2016",
                forbidden_imports={"mmf", "mmf_models", "power_sim"},
                forbidden_paths=["forecasting/out_2010_2016"]),
}


class IsolationError(PermissionError):
    pass


def write_once(study: str, path, payload: bytes) -> Path:
    out = STUDIES[study]["out"].resolve()
    p = Path(path).resolve()
    if out not in p.parents:
        raise IsolationError(f"{study} may write only under {out}")
    if p.exists():
        raise IsolationError(f"{p} already written: outputs are write-once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(payload)
    return p


def scan(study: str, files=None) -> list[str]:
    """Return isolation violations in the study's Python files (imports and string references)."""
    cfg = STUDIES[study]
    files = files or [f for d in cfg["code"] for f in Path(d).glob("*.py")]
    bad = []
    for f in files:
        tree = ast.parse(Path(f).read_text())
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + ([node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
                for n in names:
                    if n and n.split(".")[0] in cfg["forbidden_imports"]:
                        bad.append(f"{f.name}: imports {n}")
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if any(fp in node.value for fp in cfg["forbidden_paths"]):
                    bad.append(f"{f.name}: references {node.value}")
    return bad
