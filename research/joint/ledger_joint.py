"""Joint testing ledger and multiplicity policy for MMF + M-R2 on CME NQ 2010-2016 (frozen before download).

Policy
* Two mechanism families on one data slice: MMF (size of future movement) and M-R2 (direction of the next session).
  Each controls its own familywise error with Holm at alpha = 0.05 over its PRIMARY tests; MMF's secondary family
  (H23 replication) has its own Holm. Descriptive analyses are listed but never tested.
* Prior explored hypotheses (AP-H23, the S1 tail rows, MR2 preparation) used 2017-2021 or no data: they are linked
  for provenance, not added to the Holm sets (programme rule: Holm across tests on OVERLAPPING data).
* Shared outcomes: both families read the same contracts' prices. MMF scores magnitudes (|r|, RV, range, exceedance);
  M-R2 scores signs. Familywise control holds within each family whatever the dependence between them. A claim from
  either family is evidence only for that family's mechanism.
* No test can be added, dropped or moved between families after the download (ledger hash recorded in the plan).
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALPHA = 0.05
TARGETS = ("T1", "T2", "T3", "T4")

TESTS = (
    [dict(test_id=f"MMF-P-{t}-M4vsM3", study="MMF", family="MMF-primary", role="PRIMARY",
          contrast="M4 (H23 + opening features) vs M3 (H23)", target=t) for t in TARGETS]
    + [dict(test_id=f"MMF-P-{t}-M5vsM2", study="MMF", family="MMF-primary", role="PRIMARY",
            contrast="M5 (EWMA + opening features) vs M2 (EWMA)", target=t) for t in TARGETS]
    + [dict(test_id=f"MMF-S-{t}-M3vs{b}", study="MMF", family="MMF-secondary-H23-replication", role="SECONDARY",
            contrast=f"M3 (H23) vs {b}", target=t) for t in ("T1", "T2", "T3") for b in ("M2", "M1")]
    + [dict(test_id=f"MR2-H{i}", study="MR2", family="MR2-primary", role="PRIMARY", contrast=c, target="P(up next session)")
       for i, c in ((1, "M1 vs M0"), (2, "M2 vs M1"), (3, "M3 vs M2"))]
)
DESCRIPTIVE = [
    "MMF: M0, M1b (previous-session value), HAR-RV(1,5,22) against every model on every target",
    "MMF: by calendar year, by causal volatility tercile; T4 thresholds 1.5 and 2.5; 1-minute RV for T2; d = 0.401",
    "MR2: everything listed as descriptive in MR2_PREREG.md and MR2_AMENDMENT_1.md",
]
PRIOR_EXPLORED = {
    "AP-H23": "research/academic/pilot (DEV 2017-2021): long-memory RV beat GARCH; motivates M3 and the secondary family",
    "S1-TAIL": "research/conditional (DEV 2017-2021): vol_exp, or_width, relvol30, |gap| predicted move size; motivates M4/M5",
    "MR2 v1.0/v1.1": "research/market_intelligence/mr2: preregistered, never run; 2010-2016 touched only by free record counts",
}


def families() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for t in TESTS:
        out.setdefault(t["family"], []).append(t["test_id"])
    return out


def holm(p: dict) -> dict:
    items = sorted((v, k) for k, v in p.items())
    out, run, m = {}, 0.0, len(items)
    for i, (v, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * v))
        out[k] = run
    return out


def adjust(pvals: dict) -> dict:
    """Holm within each family. Refuses unregistered tests and incomplete families (no test may be silently dropped)."""
    fam = families()
    known = {t for ts in fam.values() for t in ts}
    extra = set(pvals) - known
    if extra:
        raise ValueError(f"unregistered tests: {sorted(extra)}")
    out = {}
    for f, ts in fam.items():
        present = [t for t in ts if t in pvals]
        if present and len(present) != len(ts):
            raise ValueError(f"family {f} incomplete: missing {sorted(set(ts) - set(present))}")
        if present:
            out.update(holm({t: pvals[t] for t in ts}))
    return out


def write_csv(path=HERE / "JOINT_LEDGER.csv") -> str:
    cols = ["test_id", "study", "family", "role", "contrast", "target"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(TESTS)
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == "__main__":
    print(write_csv(), {k: len(v) for k, v in families().items()})
