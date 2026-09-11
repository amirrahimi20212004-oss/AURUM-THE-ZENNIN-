"""M83 Phases 1, 4, 5, 6 on XAU/USD (the reference instrument)."""

import json
import time

from lib import SC, ic_on, load_corpus, retention, verdict

t0 = time.time()
print("loading regimes...", flush=True)
with open(f"{SC}/regimes.json") as fh:
    RM = json.load(fh)["regimes"]
print(f"  {len(RM):,} reconstructed regime records", flush=True)
print("loading XAU corpus...", flush=True)
C = load_corpus(f"{SC}/m81_corpus.json", regime_map=RM)
print(f"  {C['n']:,} rows in {time.time()-t0:.0f}s", flush=True)

FEATS = ("distance_from_prev_low", "distance_from_prev_high", "candle_return")
HS = ("3", "12")
out = {"instrument": "XAU/USD", "n": C["n"], "phases": {}}

# ATR-normalised variant of the survivor: same feature, volatility scale removed.
# Not a new feature -- a robustness check that the effect is not a scale artifact.
atr = C["F"]["atr"]
dl = C["F"]["distance_from_prev_low"]
dh = C["F"]["distance_from_prev_high"]
C["F"]["distance_from_prev_low_atr"] = [
    (dl[i] / atr[i]) if (atr[i] not in (None, 0.0) and dl[i] is not None) else None
    for i in range(C["n"])
]
C["F"]["distance_from_prev_high_atr"] = [
    (dh[i] / atr[i]) if (atr[i] not in (None, 0.0) and dh[i] is not None) else None
    for i in range(C["n"])
]


def rows_for(h, feat):
    Y = C["Y"][h]
    X = C["F"][feat]
    return [i for i in range(C["n"]) if Y[i] is not None and X[i] is not None]


REF = {}
for feat in (*FEATS, "distance_from_prev_low_atr", "distance_from_prev_high_atr"):
    for h in HS:
        idx = rows_for(h, feat)
        REF[(feat, h)] = (ic_on(idx, C["F"][feat], C["Y"][h]), len(idx))
        print(
            f"  REF {feat:32} h={h:>2} n={len(idx):,} IC={REF[(feat,h)][0]:+.5f}",
            flush=True,
        )
out["reference"] = {f"{f}|{h}": {"ic": v[0], "n": v[1]} for (f, h), v in REF.items()}


def partition_table(keyfn, groups, feats, label):
    tab = {}
    for g in groups:
        for feat in feats:
            for h in HS:
                base = rows_for(h, feat)
                idx = [i for i in base if keyfn(i, g)]
                ic = ic_on(idx, C["F"][feat], C["Y"][h]) if len(idx) >= 30 else None
                ref = REF[(feat, h)][0]
                tab[f"{g}|{feat}|{h}"] = {
                    "n": len(idx),
                    "ic": ic,
                    "retention": retention(ic, ref),
                    "verdict": verdict(ic, ref, len(idx)),
                }
                r = tab[f"{g}|{feat}|{h}"]
                print(
                    f"  {label} {g:22} {feat:26} h={h:>2} n={len(idx):>7,} "
                    f"IC={(f'{ic:+.5f}') if ic is not None else '   n/a  '} "
                    f"ret={('%5.1f%%'%(100*r['retention'])) if r['retention'] is not None else '  n/a'} "
                    f"{r['verdict']}",
                    flush=True,
                )
    return tab


# ---- PHASE 1: session dependency -------------------------------------------
S = C["session"]
NY = {"new_york"}
NYH = {"new_york", "london_ny_overlap"}


def sess_key(i, g):
    s = S[i]
    if g == "ALL":
        return True
    if g == "ny_hours":
        return s in NYH
    if g == "non_ny_label":
        return s not in NY
    if g == "non_ny_hours":
        return s not in NYH
    return s == g


GROUPS = [
    "ALL",
    "asia",
    "london",
    "london_ny_overlap",
    "new_york",
    "none",
    "ny_hours",
    "non_ny_label",
    "non_ny_hours",
]
print("\n=== PHASE 1 — SESSION DEPENDENCY (XAU/USD) ===", flush=True)
out["phases"]["1_session"] = partition_table(sess_key, GROUPS, FEATS, "P1")

# ---- PHASE 4: directional symmetry (already in FEATS) + ATR-normalised ------
print("\n=== PHASE 4 — ATR-NORMALISED ROBUSTNESS (XAU/USD) ===", flush=True)
out["phases"]["4_atr_norm"] = partition_table(
    sess_key,
    ["ALL", "new_york", "non_ny_hours"],
    ("distance_from_prev_low_atr", "distance_from_prev_high_atr"),
    "P4",
)

# ---- PHASE 5: regime independence (survivor only) --------------------------
R = C["regime"]
regimes = sorted(set(R))
print("\n=== PHASE 5 — REGIME INDEPENDENCE (XAU/USD, survivor only) ===", flush=True)
out["phases"]["5_regime"] = partition_table(
    lambda i, g: (g == "ALL" or R[i] == g),
    ["ALL", *regimes],
    ("distance_from_prev_low",),
    "P5",
)

# ---- PHASE 6: out-of-time replication --------------------------------------
YR = C["year"]
print("\n=== PHASE 6 — OUT-OF-TIME (XAU/USD, no pooling) ===", flush=True)
out["phases"]["6_year"] = partition_table(
    lambda i, g: (g == "ALL" or YR[i] == int(g)),
    ["ALL", "2021", "2022", "2023", "2024"],
    FEATS,
    "P6",
)

# year x session for the survivor: is NY dominance itself stable?
print("\n=== PHASE 6b — YEAR x SESSION (survivor only) ===", flush=True)
tab = {}
for y in ("2021", "2022", "2023", "2024"):
    for g in ("new_york", "non_ny_hours"):
        for h in HS:
            base = rows_for(h, "distance_from_prev_low")
            idx = [i for i in base if YR[i] == int(y) and sess_key(i, g)]
            ic = (
                ic_on(idx, C["F"]["distance_from_prev_low"], C["Y"][h])
                if len(idx) >= 30
                else None
            )
            ref = REF[("distance_from_prev_low", h)][0]
            tab[f"{y}|{g}|{h}"] = {
                "n": len(idx),
                "ic": ic,
                "retention": retention(ic, ref),
                "verdict": verdict(ic, ref, len(idx)),
            }
            print(
                f"  P6b {y} {g:14} h={h:>2} n={len(idx):>7,} "
                f"IC={(f'{ic:+.5f}') if ic is not None else 'n/a'} {tab[f'{y}|{g}|{h}']['verdict']}",
                flush=True,
            )
out["phases"]["6b_year_session"] = tab

with open(f"{SC}/m83_xau.json", "w") as fh:
    json.dump(out, fh, indent=1)
print(f"\nXAU PHASES COMPLETE in {time.time()-t0:.0f}s", flush=True)
