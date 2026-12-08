"""GMI-1 / SUI-1 D1: the single frozen synthetic gate run.

Order: (1) frozen-file hash check (v1.1 freeze record); (2) code hash check (FREEZE_RECORD_GMI1_D1_CODE.json);
(3) write-once output check; (4) data-isolation audit hook ON; (5) SYN-1..SYN-10; (6) hook OFF, violations must be 0;
(7) write results. Exit 0 = all gates pass; 2 = DESIGN_INVALID; 3 = integrity failure.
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

OUT = HERE / "out_d1"
CODE_RECORD = HERE.parent / "FREEZE_RECORD_GMI1_D1_CODE.json"


def main() -> int:
    if OUT.exists():
        print(f"REFUSED: {OUT} exists (write-once)")
        return 3
    frozen = G.frozen_hash_check()
    rec = json.loads(CODE_RECORD.read_text())
    for rel, want in rec["code"].items():
        if G.sha256(G.ROOT / rel) != want:
            print(f"INTEGRITY: code changed after freeze: {rel}")
            return 3
    from sui1 import gates  # noqa: E402  (imported after hash checks)
    import numpy, pandas  # noqa: E401,E402
    t0 = time.time()
    G.start_isolation()
    try:
        res = gates.run_all()
    finally:
        violations = G.stop_isolation()
    res.update(data_isolation=dict(violations=violations, hook="sys.addaudithook('open') under /home/user/aurum_data",
                                   limitation="Python-level opens only; native-library file access is not observable"),
               frozen_hash_check=frozen, code_record_sha256=G.sha256(CODE_RECORD),
               runtime_s=round(time.time() - t0, 1),
               environment=dict(python=platform.python_version(), numpy=numpy.__version__, pandas=pandas.__version__),
               verdict=("DESIGN_INVALID" if not res["all_passed"] else "ALL_SYNTHETIC_GATES_PASSED")
               if not violations else "INTEGRITY_FAILURE")
    OUT.mkdir()
    (OUT / "d1_gate_results.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    for g in res["gates"]:
        print(g["gate"], "PASS" if g["passed"] else "FAIL", json.dumps(g["checks"], default=str))
    print("verdict:", res["verdict"], "isolation violations:", len(violations))
    if violations:
        return 3
    return 0 if res["all_passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
