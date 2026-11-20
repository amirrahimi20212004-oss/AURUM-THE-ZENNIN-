"""SUI2-NULL-REPLICATE-RERUN-1: per-replicate null rates for the SUI-2 B4 decision.

Specification: research/gmi_review/PHASE7_CONTRADICTION_RESOLUTION_REPORT.md section K-6.4.
Authorisation: owner Phase 8 instruction, section B (exactly one execution).

What this does:
* imports the FROZEN derivation model research/mbil/sui2/derive_sui2.py unchanged (its hash is checked against
  FREEZE_RECORD_SUI2_SPEC.json before anything runs);
* replays, on SeedSequence(20261121), the seven scenarios that precede null_w4 in derive_sui2.main(), in the
  original order, so that the null sessions are drawn from the identical random-number stream;
* re-draws null_w4 (1,000 replicates x 40 sessions) with the frozen make() and session() functions, recording
  confirmed transition counts per replicate and per session;
* ACCEPTANCE CHECK: the seven preceding scenario outputs and the pooled null_w4 rates must equal the stored
  out_derivations_v2 values exactly. On any mismatch no result is written; only a failure record is.

What this does not do: the SUI-2 gate run (gate seed 20261122), any SUI-2 v1.1 freeze, any B4 selection, any
real or protected data (the GMI-1 isolation hook is active), any network access.

Write-once output: research/mbil/sui2/out_null_replicates_v1/
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import derive_sui2 as DV  # noqa: E402  (frozen; imported unchanged)

G = DV.G
OUT = HERE / "out_null_replicates_v1"
STORED_REL = "research/mbil/sui2/out_derivations_v2/sui2_derivations.json"
FROZEN_REL = "research/mbil/sui2/derive_sui2.py"
FREEZE_REL = "research/mbil/FREEZE_RECORD_SUI2_SPEC.json"
TRANSITIONS = ("C->E", "N->E", "E->N", "B->D", "D->B")
PRECEDING = ("CE_onset_w4", "NE_onset", "CE_spike_normalisation", "EN", "DB_balance", "DB_reversal", "BD_onset")
REPS, NSESS = 1000, 40           # derivation null size (derive_sui2.main: scen_null(rng, 1000, 40))
GATE_REPS, GATE_NSESS = 200, 40  # gate null size (SUI2_SYNTHETIC_SPEC.md line 9); used only for review figures


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canon(x):
    """The same float/int representation the stored JSON went through."""
    return json.loads(json.dumps(x))


def check_frozen() -> dict:
    rec = json.loads((ROOT / FREEZE_REL).read_text())
    out = {}
    for rel in (FROZEN_REL, STORED_REL):
        want, got = rec["files"][rel], sha(ROOT / rel)
        if want != got:
            raise SystemExit(f"STOP: frozen file hash mismatch: {rel}")
        out[rel] = got
    return out


def null_per_replicate(rng, reps: int, nsess: int, w: int = 4):
    """Identical draws and counting to derive_sui2.scen_null, additionally keeping per-replicate and per-session counts."""
    cnt = Counter()
    sess = 0
    per_rep = []
    per_session_nonzero = []          # [replicate, session, transition, count] for every non-zero count
    for j, rows in enumerate(DV.make(rng, reps, np.ones((nsess, DV.N13)))):
        rc = Counter()
        for i, rr in enumerate(rows):
            o = DV.session(*rr, w=w)
            sess += 1
            sc = Counter()
            for r in o["recs"]:
                if r["kind"] == "T" and r["status"].startswith("CONFIRMED"):
                    sc[r["type"]] += 1
            for t in sorted(sc):
                per_session_nonzero.append([j, i, t, sc[t]])
            rc.update(sc)
        per_rep.append({t: rc[t] for t in sorted(rc)})
        cnt.update(rc)
    pooled = dict(sessions=sess, confirmed_per_session={t: cnt[t] / sess for t in TRANSITIONS})
    return pooled, per_rep, per_session_nonzero


def review_figures(per_rep: list[dict]) -> dict:
    """Descriptive dispersion and candidate thresholds under B4-a / b / c. For owner review only; nothing is selected."""
    out = {}
    for t in TRANSITIONS:
        rates = np.array([r.get(t, 0) / NSESS for r in per_rep], dtype=float)
        p = float(rates.mean())
        sd_emp = float(rates.std(ddof=1))
        sd_binom = math.sqrt(p * (1 - p) / NSESS)
        pt = min(max(p, 0.005), 0.995)
        a = p + 3 * math.sqrt(pt * (1 - pt) * (1 / (GATE_REPS * GATE_NSESS) + 1 / (REPS * NSESS)))
        b = p + 3 * math.sqrt(pt * (1 - pt) * (1 / GATE_REPS + 1 / REPS))
        c = p + 3 * math.sqrt(sd_emp ** 2 / GATE_REPS + sd_emp ** 2 / REPS)
        counts = np.array([r.get(t, 0) for r in per_rep])
        out[t] = dict(
            mean_rate_per_session=p,
            sd_per_replicate_rate_empirical=sd_emp,
            sd_per_replicate_rate_binomial=sd_binom,
            variance_ratio_empirical_over_binomial=(sd_emp ** 2 / sd_binom ** 2) if sd_binom > 0 else None,
            replicates_with_zero_events=int((counts == 0).sum()),
            max_events_in_a_replicate=int(counts.max()),
            expected_events_in_gate_null=p * GATE_REPS * GATE_NSESS,
            candidate_upper_threshold_B4a_sessions=a,
            candidate_upper_threshold_B4b_replicates=b,
            candidate_upper_threshold_B4c_empirical=c,
        )
    return out


def main():
    if OUT.exists():
        raise SystemExit("write-once: output directory exists; the authorised single execution has already run")
    frozen = check_frozen()
    stored = json.loads((ROOT / STORED_REL).read_text())
    G.frozen_hash_check()
    G.start_isolation()
    try:
        rng = np.random.default_rng(np.random.SeedSequence(DV.SEED))
        N = 4000
        new = {}
        new["CE_onset_w4"] = DV.scen_ce(rng, N)
        new["NE_onset"] = DV.scen_ne(rng, N)
        new["CE_spike_normalisation"] = DV.scen_spike_norm(rng, N)
        new["EN"] = DV.scen_en(rng, N)
        new["DB_balance"] = DV.scen_db(rng, N, 0.0)
        new["DB_reversal"] = DV.scen_db(rng, N, -1.5)
        new["BD_onset"] = DV.scen_bd(rng, N)
        pooled, per_rep, per_session = null_per_replicate(rng, REPS, NSESS)
    finally:
        viol = G.stop_isolation()

    checks = {k: canon(new[k]) == stored[k] for k in PRECEDING}
    checks["null_w4_pooled"] = canon(pooled) == stored["null_w4"]
    checks["per_replicate_sums_equal_pooled"] = all(
        sum(r.get(t, 0) for r in per_rep) / pooled["sessions"] == pooled["confirmed_per_session"][t] for t in TRANSITIONS)
    checks["replicates_and_sessions"] = len(per_rep) == REPS and pooled["sessions"] == REPS * NSESS
    checks["seed_matches_stored"] = DV.SEED == stored["seed"]
    checks["no_data_isolation_violations"] = not viol
    accepted = all(checks.values())

    env = dict(python=platform.python_version(), numpy=np.__version__)
    OUT.mkdir()
    acceptance = dict(run_id="SUI2-NULL-REPLICATE-RERUN-1", seed=DV.SEED, accepted=accepted, checks=checks,
                      data_isolation_violations=viol, environment=env, frozen_hashes_verified=frozen)
    if not accepted:
        acceptance["mismatch_detail"] = {k: dict(recomputed=canon(new[k]), stored=stored[k])
                                         for k in PRECEDING if not checks[k]}
        if not checks["null_w4_pooled"]:
            acceptance["mismatch_detail"]["null_w4"] = dict(recomputed=canon(pooled), stored=stored["null_w4"])
        (OUT / "acceptance.json").write_text(json.dumps(acceptance, indent=1) + "\n")
        print(json.dumps(acceptance, indent=1))
        raise SystemExit("STOP: acceptance check failed; no results written")

    (OUT / "acceptance.json").write_text(json.dumps(acceptance, indent=1) + "\n")
    results = dict(run_id="SUI2-NULL-REPLICATE-RERUN-1", seed=DV.SEED, replicates=REPS, sessions_per_replicate=NSESS,
                   pooled=pooled, per_replicate_counts=per_rep,
                   per_session_nonzero_counts=dict(columns=["replicate", "session", "transition", "count"],
                                                   rows=per_session))
    (OUT / "null_replicates.json").write_text(json.dumps(results) + "\n")
    review = dict(note="Descriptive figures for owner review of B4. No option is selected by this file. "
                       "Candidate thresholds are upper ('<=') gate bounds computed from the derivation null.",
                  gate_size=dict(replicates=GATE_REPS, sessions_per_replicate=GATE_NSESS),
                  derivation_size=dict(replicates=REPS, sessions_per_replicate=NSESS),
                  by_transition=review_figures(per_rep))
    (OUT / "review_figures.json").write_text(json.dumps(review, indent=1) + "\n")
    rec = dict(run_id="SUI2-NULL-REPLICATE-RERUN-1",
               wrapper=dict(path="research/mbil/sui2/rerun_null_replicates_v1.py", sha256=sha(Path(__file__))),
               frozen_inputs=frozen,
               outputs={p.name: sha(p) for p in sorted(OUT.glob("*.json"))})
    (OUT / "HASH_RECORD.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(dict(acceptance=acceptance, review=review), indent=1))


if __name__ == "__main__":
    main()
