"""SUI-1 v1.2: the single run of the complete ten-gate synthetic suite.

Checks before running: v1.1 frozen-file record; D1 code record (engine, state, transitions, generator, v1.1 gates
unchanged); v1.2 freeze record (revision document, derivations, gates_v12, this runner). Then the isolation hook, the
suite, and write-once outputs in out_d1_v12/. Exit 0 = all pass; 2 = DESIGN_INVALID; 3 = integrity failure.
"""
from __future__ import annotations

import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from sui1 import guards as G  # noqa: E402

OUT = HERE / "out_d1_v12"
RECORDS = [HERE.parent / "FREEZE_RECORD_GMI1_D1_CODE.json", HERE.parent / "FREEZE_RECORD_SUI1_V1_2.json"]


def main() -> int:
    if OUT.exists():
        print(f"REFUSED: {OUT} exists (write-once)")
        return 3
    frozen = G.frozen_hash_check()
    for rp in RECORDS:
        rec = json.loads(rp.read_text())
        for group in ("code", "files"):
            for rel, want in rec.get(group, {}).items():
                if G.sha256(G.ROOT / rel) != want:
                    print(f"INTEGRITY: changed after freeze: {rel}")
                    return 3
    if (HERE / "out_d1/d1_gate_results.json").exists() is False:
        print("INTEGRITY: v1.1 results missing")
        return 3
    v11_hash = G.sha256(HERE / "out_d1/d1_gate_results.json")
    from sui1 import gates_v12  # noqa: E402
    import numpy, pandas, scipy  # noqa: E401,E402
    t0 = time.time()
    G.start_isolation()
    try:
        res = gates_v12.run_all()
    finally:
        violations = G.stop_isolation()
    res.update(data_isolation=dict(violations=violations, limitation="Python-level opens only"),
               frozen_hash_check=frozen, freeze_records={str(p.name): G.sha256(p) for p in RECORDS},
               v11_results_sha256_unchanged=v11_hash, runtime_s=round(time.time() - t0, 1),
               environment=dict(python=platform.python_version(), numpy=numpy.__version__, pandas=pandas.__version__,
                                scipy=scipy.__version__),
               verdict=("INTEGRITY_FAILURE" if violations else
                        "ALL_SYNTHETIC_GATES_PASSED" if res["all_passed"] else "DESIGN_INVALID"))
    OUT.mkdir()
    (OUT / "v12_gate_results.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    for g in res["gates"]:
        print(g["gate"], "PASS" if g["passed"] else "FAIL", json.dumps(g["checks"], default=str))
    print("verdict:", res["verdict"], "isolation violations:", len(violations))
    if violations:
        return 3
    return 0 if res["all_passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
