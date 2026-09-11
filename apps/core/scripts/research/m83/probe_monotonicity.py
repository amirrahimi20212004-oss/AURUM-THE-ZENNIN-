"""M83 addendum: decile monotonicity + per-instrument ATR-normalised IC.

Triggered by two anomalies in the Phase 2/3/7 output that must be resolved
before any grade is assigned:
  (a) NAS100's IC changes sign under ATR normalisation;
  (b) XAU/USD h=3 top/bottom deciles are ordered opposite to the IC sign.
"""

import json
import time

from lib import SC, ic_on, load_corpus

t0 = time.time()
HS = ("3", "12")
out = {}
for inst, path in (
    ("XAU/USD", "m81_corpus.json"),
    ("EUR/USD", "m83_eur.json"),
    ("NAS100", "m83_nas.json"),
):
    C = load_corpus(f"{SC}/{path}")
    atr = C["F"]["atr"]
    f = "distance_from_prev_low"
    C["F"]["dl_atr"] = [
        (C["F"][f][i] / atr[i]) if (atr[i] not in (None, 0.0)) else None
        for i in range(C["n"])
    ]
    S = C["session"]
    print(f"\n### {inst}  n={C['n']:,}", flush=True)
    for h in HS:
        Y = C["Y"][h]
        for feat in (f, "dl_atr"):
            X = C["F"][feat]
            idx = [i for i in range(C["n"]) if Y[i] is not None and X[i] is not None]
            ic = ic_on(idx, X, Y)
            out[f"{inst}|{feat}|{h}|IC"] = {"n": len(idx), "ic": ic}
            print(f"  IC {feat:10} h={h:>2} n={len(idx):,} IC={ic:+.5f}", flush=True)
    # decile profile of the raw survivor, whole corpus and NY only
    for scope in ("ALL", "new_york"):
        for h in HS:
            Y = C["Y"][h]
            X = C["F"][f]
            base = [i for i in range(C["n"]) if Y[i] is not None and X[i] is not None]
            idx = base if scope == "ALL" else [i for i in base if S[i] == "new_york"]
            if len(idx) < 5000:
                continue
            xs = sorted(idx, key=lambda i: X[i])
            k = len(xs) // 10
            prof = []
            for d in range(10):
                seg = xs[d * k : (d + 1) * k] if d < 9 else xs[9 * k :]
                ys = [Y[i] for i in seg]
                prof.append(sum(ys) / len(ys))
            out[f"{inst}|{scope}|{h}|deciles"] = {"n": len(idx), "means": prof}
            # is the profile monotone decreasing (as a negative IC implies)?
            desc = sum(1 for d in range(9) if prof[d + 1] < prof[d])
            print(
                f"  DEC {scope:9} h={h:>2} n={len(idx):>7,} "
                + " ".join(f"{v:+.4f}" for v in prof)
                + f"   descending_steps={desc}/9",
                flush=True,
            )
with open(f"{SC}/m83_add.json", "w") as fh:
    json.dump(out, fh, indent=1)
print(f"\nADDENDUM COMPLETE in {time.time()-t0:.0f}s", flush=True)
