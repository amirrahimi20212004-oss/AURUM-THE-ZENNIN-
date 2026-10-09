# ruff: noqa: SIM115
"""P904 — engine self-test on SYNTHETIC targets (no real target read).

Every target column of a copy of the panel is replaced: r_close becomes
0.10 * r_day + noise for SPY only (a planted A1 effect), every other
target becomes pure noise. The engine must find SPY's A1 cell and no
other, and a permuted view must lose it.
"""
import copy
import pickle
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, "apps/core/scripts/research/p904")
import engine as E  # noqa: N812

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
P = pickle.load(open(SCRATCH / "p904" / "panel.pkl", "rb"))
rng = random.Random(1)
syn = copy.deepcopy(P["panel"])
for s, rows in syn.items():
    for r in rows:
        for t in E.TARGETS:
            if t in r and r[t] is not None:
                r[t] = rng.gauss(0, 0.002)
        if s == "SPY" and r.get("r_day") is not None:
            r["r_close"] = 0.10 * r["r_day"] + rng.gauss(0, 0.002)
t0 = time.time()
cache = {}
fam = E.family(E.View(syn), ("discovery",), cache)
dt = time.time() - t0
print(f"one family evaluation: {dt:.2f}s")
for m, cells in fam.items():
    top = sorted(((c, r["t"]) for c, r in cells.items() if r), key=lambda x: -x[1])[:2]
    print(f"  {m}: top oriented t {[(c, round(t, 2)) for c, t in top]}")
alld = sorted({r["day"] for rows in syn.values() for r in rows})
perm = E.make_perms(alld, random.Random(2))
famp = E.family(E.View(syn, perm), ("discovery",), cache)
print("permuted SPY A1 t:", round(famp["A1"]["SPY"]["t"], 2))
