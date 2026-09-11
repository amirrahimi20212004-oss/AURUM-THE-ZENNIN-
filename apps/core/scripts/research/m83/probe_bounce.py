"""M83 integrity probe: is the surviving effect the Roll (1984) bid-ask bounce?

Prediction, stated before measurement: if the effect is microstructural rather
than a market property, its magnitude per session must track the lag-1
autocorrelation of returns in that session -- most negative autocorrelation
(largest bounce) where the IC is largest. If the effect is a market property,
the two should be unrelated.
"""

import json

from lib import SC, ic_on, load_corpus, pearson, spearman

out = {}
for inst, path in (
    ("XAU/USD", "m81_corpus.json"),
    ("EUR/USD", "m83_eur.json"),
    ("NAS100", "m83_nas.json"),
):
    C = load_corpus(f"{SC}/{path}")
    S = C["session"]
    T = C["t"]
    ret = C["F"]["candle_return"]
    atr = C["F"]["atr"]
    # ATR-normalised return so the autocorrelation is scale-free within session
    rn = [
        (ret[i] / atr[i]) if atr[i] not in (None, 0.0) else None for i in range(C["n"])
    ]
    print(f"\n### {inst}", flush=True)
    rows = []
    for g in sorted(set(S)):
        idx = [i for i in range(C["n"]) if S[i] == g and rn[i] is not None]
        if len(idx) < 5000:
            continue
        # consecutive pairs only (5m apart, same session, no gap across the join)
        a, b = [], []
        for j in range(len(idx) - 1):
            i0, i1 = idx[j], idx[j + 1]
            if i1 == i0 + 1:
                a.append(rn[i0])
                b.append(rn[i1])
        ac = pearson(a, b) if len(a) > 100 else None
        Y3, Y12 = C["Y"]["3"], C["Y"]["12"]
        X = C["F"]["distance_from_prev_low"]
        i3 = [i for i in idx if Y3[i] is not None]
        i12 = [i for i in idx if Y12[i] is not None]
        ic3 = ic_on(i3, X, Y3)
        ic12 = ic_on(i12, X, Y12)
        rows.append((g, len(idx), len(a), ac, ic3, ic12))
        print(
            f"  {g:20} n={len(idx):>7,} pairs={len(a):>7,} "
            f"lag1_autocorr={ac:+.5f}  IC(h=3)={ic3:+.5f}  IC(h=12)={ic12:+.5f}",
            flush=True,
        )
    # does bounce magnitude explain IC magnitude across sessions?
    usable = [r for r in rows if r[3] is not None]
    if len(usable) >= 3:
        ac_v = [r[3] for r in usable]
        for lbl, k in (("h=3", 4), ("h=12", 5)):
            ic_v = [r[k] for r in usable]
            c = pearson(ac_v, ic_v)
            s = spearman(ac_v, ic_v)
            print(
                f"  across-session corr(lag1_autocorr, IC {lbl}): "
                f"pearson={c:+.3f} spearman={s:+.3f}  (k={len(usable)} sessions)",
                flush=True,
            )
            out[f"{inst}|{lbl}|corr"] = {"pearson": c, "spearman": s, "k": len(usable)}
    out[f"{inst}|rows"] = [
        {
            "session": r[0],
            "n": r[1],
            "pairs": r[2],
            "lag1_autocorr": r[3],
            "ic_h3": r[4],
            "ic_h12": r[5],
        }
        for r in rows
    ]
with open(f"{SC}/m83_roll.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nROLL PROBE COMPLETE", flush=True)
