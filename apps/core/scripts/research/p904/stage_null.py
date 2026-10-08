# ruff: noqa: SIM115
"""P904 stage 1 — the null and the pipeline placebo. NO REAL CELL IS READ.

1. 1,000 correlation-preserving date permutations of the discovery
   targets (seed 903, P903 NULL) -> the 95th percentile of the maximum
   oriented t per mechanism family and over the global 48-cell family.
2. The pipeline placebo (P903 PIPELINE_PLACEBO): 200 fully permuted
   datasets run through the complete seven-criterion chain with those
   thresholds. If more than 5% of them validate any mechanism, the
   design must be tightened by amendment BEFORE the real data is read.
   The resolution check is omitted (AMENDMENT_1 D11), so the rate is an
   upper bound.
"""
import pickle
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p904")
import engine as E  # noqa: N812

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
OUT = SCRATCH / "p904"
P = pickle.load(open(OUT / "panel.pkl", "rb"))
PANEL, P1M = P["panel"], P["panel_1m"]
SPREADS = {k: (v["spread_bp"] if v else None) for k, v in
           pickle.load(open(OUT / "closespread.pkl", "rb"))["result"].items()}
ALLD = sorted({r["day"] for rows in PANEL.values() for r in rows})
MECHS = ("A1", "B1", "D1", "H2", "I1", "F1", "H1")


def null_chunk(args):
    seed, n = args
    return E.null_maxima(PANEL, n, seed, {})


def placebo_one(args):
    k, thr = args
    rng = random.Random(9030000 + k)
    v = E.View(PANEL, E.make_perms(ALLD, rng))
    res, _, _, _ = E.chain(v, PANEL, P1M, thr, SPREADS, {},
                           skip_resolution=True)
    return {m: res[m]["verdict"] for m in res}


def main():
    t0 = time.time()
    with Pool(4) as pool:
        parts = pool.map(null_chunk, [(903 * 1000 + i, 250) for i in range(4)])
    maxes = [m for p in parts for m in p]
    thr = {}
    for key in (*MECHS, "GLOBAL"):
        vals = sorted(m[key] for m in maxes)
        thr[key] = vals[int(0.95 * len(vals))]
    print(f"null: {len(maxes)} replicates ({time.time() - t0:.0f}s)")
    for key, t in thr.items():
        print(f"  95th percentile of the family maximum, {key:6s}: {t:+.3f}")
    with Pool(4) as pool:
        verdicts = pool.map(placebo_one, [(k, thr) for k in range(200)])
    n = len(verdicts)
    any_pass = sum(1 for v in verdicts if any(x == "PASS" for x in v.values()))
    any_weak = sum(1 for v in verdicts
                   if any(x in ("PASS", "WEAK PASS") for x in v.values()))
    print(f"\npipeline placebo: {n} permuted datasets ({time.time() - t0:.0f}s)")
    print(f"  any mechanism PASS:              {any_pass:3d}  "
          f"({100 * any_pass / n:.1f}%)   rule: <= 5%")
    print(f"  any mechanism PASS or WEAK PASS: {any_weak:3d}  "
          f"({100 * any_weak / n:.1f}%)")
    for m in MECHS:
        p = sum(1 for v in verdicts if v[m] == "PASS")
        w = sum(1 for v in verdicts if v[m] == "WEAK PASS")
        print(f"  {m}: PASS {p:3d}  WEAK PASS {w:3d}")
    pickle.dump({"maxes": maxes, "thresholds": thr, "placebo": verdicts,
                 "spreads": SPREADS},
                open(OUT / "stage_null.pkl", "wb"), protocol=5)


if __name__ == "__main__":
    main()
