"""M83 Phases 2, 3, 7: cross-asset replication, market-type partition, economics."""

import json
import math
import time

from lib import MIN_N, SC, ic_on, load_corpus, retention, spearman, verdict

t0 = time.time()
HS = ("3", "12")
FEATS = ("distance_from_prev_low", "distance_from_prev_high", "candle_return")
NYH = {"new_york", "london_ny_overlap"}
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


def med(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def sd(v):
    if len(v) < 2:
        return 0.0
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


with open(f"{SC}/m83_xau.json") as fh:
    XAU_REF = json.load(fh)["reference"]

CORP = {}
for inst, path in (
    ("XAU/USD", "m81_corpus.json"),
    ("EUR/USD", "m83_eur.json"),
    ("NAS100", "m83_nas.json"),
):
    print(f"loading {inst}...", flush=True)
    C = load_corpus(f"{SC}/{path}")
    atr = C["F"]["atr"]
    for base in ("distance_from_prev_low", "distance_from_prev_high", "candle_return"):
        b = C["F"][base]
        C["F"][base + "_atr"] = [
            (
                (b[i] / atr[i])
                if (atr[i] not in (None, 0.0) and b[i] is not None)
                else None
            )
            for i in range(C["n"])
        ]
    CORP[inst] = C
    print(f"  {inst}: {C['n']:,} rows", flush=True)


def rows_for(C, h, feat):
    Y = C["Y"][h]
    X = C["F"][feat]
    return [i for i in range(C["n"]) if Y[i] is not None and X[i] is not None]


out = {"phases": {}}

# ---- PHASE 2: cross-asset session replication ------------------------------
print("\n=== PHASE 2 — CROSS-ASSET SESSION REPLICATION ===", flush=True)
p2 = {}
for inst, C in CORP.items():
    S = C["session"]
    own = {}
    for feat in FEATS:
        for h in HS:
            idx = rows_for(C, h, feat)
            own[(feat, h)] = ic_on(idx, C["F"][feat], C["Y"][h])
    for g in GROUPS:
        for feat in FEATS:
            for h in HS:
                base = rows_for(C, h, feat)
                if g == "ALL":
                    idx = base
                elif g == "ny_hours":
                    idx = [i for i in base if S[i] in NYH]
                elif g == "non_ny_label":
                    idx = [i for i in base if S[i] != "new_york"]
                elif g == "non_ny_hours":
                    idx = [i for i in base if S[i] not in NYH]
                else:
                    idx = [i for i in base if S[i] == g]
                ic = ic_on(idx, C["F"][feat], C["Y"][h]) if len(idx) >= 30 else None
                xref = XAU_REF[f"{feat}|{h}"]["ic"]
                rec = {
                    "n": len(idx),
                    "ic": ic,
                    "ret_own": retention(ic, own[(feat, h)]),
                    "ret_xau": retention(ic, xref),
                    "verdict_vs_xau": verdict(ic, xref, len(idx)),
                }
                p2[f"{inst}|{g}|{feat}|{h}"] = rec
                if feat == "distance_from_prev_low" or g == "ALL":
                    print(
                        f"  P2 {inst:8} {g:18} {feat:24} h={h:>2} n={len(idx):>7,} "
                        f"IC={(f'{ic:+.5f}') if ic is not None else '   n/a  '} "
                        f"ret_own={('%6.1f%%'%(100*rec['ret_own'])) if rec['ret_own'] is not None else '   n/a'} "
                        f"{rec['verdict_vs_xau']}",
                        flush=True,
                    )
out["phases"]["2_cross_asset_session"] = p2

# ---- PHASE 3: market-type partition ---------------------------------------
# 24h OTC (XAU, EUR) vs exchange-traded, session-limited (NAS100).
# Pooling uses the ATR-normalised feature so the two price scales are
# commensurable; per-instrument ICs are scale-free and reported unpooled too.
print("\n=== PHASE 3 — MARKET-TYPE PARTITION ===", flush=True)
p3 = {}
for feat in ("distance_from_prev_low", "distance_from_prev_high", "candle_return"):
    fa = feat + "_atr"
    for h in HS:
        pooled_x, pooled_y = [], []
        for inst in ("XAU/USD", "EUR/USD"):
            C = CORP[inst]
            for i in rows_for(C, h, fa):
                pooled_x.append(C["F"][fa][i])
                pooled_y.append(C["Y"][h][i])
        ic_otc = spearman(pooled_x, pooled_y)
        C = CORP["NAS100"]
        ix = rows_for(C, h, fa)
        ic_exch = ic_on(ix, C["F"][fa], C["Y"][h])
        xref = XAU_REF[f"{feat}|{h}"]["ic"]
        p3[f"otc|{feat}|{h}"] = {
            "n": len(pooled_x),
            "ic": ic_otc,
            "verdict_vs_xau": verdict(ic_otc, xref, len(pooled_x)),
        }
        p3[f"exchange|{feat}|{h}"] = {
            "n": len(ix),
            "ic": ic_exch,
            "verdict_vs_xau": verdict(ic_exch, xref, len(ix)),
        }
        print(
            f"  P3 {feat:24} h={h:>2}  OTC(XAU+EUR) n={len(pooled_x):>7,} IC={ic_otc:+.5f} "
            f"{p3[f'otc|{feat}|{h}']['verdict_vs_xau']:14} | "
            f"EXCH(NAS) n={len(ix):>6,} IC={ic_exch:+.5f} "
            f"{p3[f'exchange|{feat}|{h}']['verdict_vs_xau']}",
            flush=True,
        )
out["phases"]["3_market_type"] = p3

# ---- PHASE 7: economics, directly measured (no model) ----------------------
print("\n=== PHASE 7 — ECONOMIC REALITY (directly measured deciles) ===", flush=True)
FRICTION = 0.25  # CONFIGURED, not measured (DOC-11 section 5/11, B-03 open)
p7 = {}
for inst, C in CORP.items():
    S = C["session"]
    atr_med = med([a for a in C["F"]["atr"] if a not in (None, 0.0)])
    for scope in ("ALL", "new_york"):
        for h in HS:
            feat = "distance_from_prev_low"
            base = rows_for(C, h, feat)
            idx = base if scope == "ALL" else [i for i in base if S[i] == "new_york"]
            if len(idx) < MIN_N:
                continue
            xs = sorted(idx, key=lambda i: C["F"][feat][i])
            k = max(1, len(xs) // 10)
            lo, hi = xs[:k], xs[-k:]
            ylo = [C["Y"][h][i] for i in lo]
            yhi = [C["Y"][h][i] for i in hi]
            m_lo = sum(ylo) / len(ylo)
            m_hi = sum(yhi) / len(yhi)
            spread_atr = m_lo - m_hi  # long bottom decile / short top decile
            one_side = max(abs(m_lo), abs(m_hi))
            rec = {
                "n": len(idx),
                "atr_median": atr_med,
                "mean_y_bottom_decile_atr": m_lo,
                "mean_y_top_decile_atr": m_hi,
                "decile_spread_atr": spread_atr,
                "decile_spread_price": spread_atr * atr_med,
                "one_sided_price": one_side * atr_med,
                "friction": FRICTION,
                "friction_over_spread": (
                    FRICTION / abs(spread_atr * atr_med) if spread_atr else None
                ),
                "friction_over_one_side": (
                    FRICTION / (one_side * atr_med) if one_side else None
                ),
            }
            p7[f"{inst}|{scope}|{h}"] = rec
            print(
                f"  P7 {inst:8} {scope:9} h={h:>2} n={len(idx):>7,} ATRmed={atr_med:.4f} "
                f"botDec={m_lo:+.4f} topDec={m_hi:+.4f} spread={spread_atr*atr_med:+.4f}px "
                f"1side={one_side*atr_med:.4f}px  f/e(spread)={rec['friction_over_spread']:.1f}x "
                f"f/e(1side)={rec['friction_over_one_side']:.1f}x",
                flush=True,
            )
out["phases"]["7_economics"] = p7

with open(f"{SC}/m83_cross.json", "w") as fh:
    json.dump(out, fh, indent=1)
print(f"\nCROSS/ECON COMPLETE in {time.time()-t0:.0f}s", flush=True)
