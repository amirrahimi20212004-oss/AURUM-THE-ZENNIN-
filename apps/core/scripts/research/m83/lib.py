"""M83 primitives. Replication-first: no p-values, no significance tests.

Per the user's M82 directive, significance statistics are excluded from every
verdict in M83. What is reported is: the effect (Spearman IC), the sample size
behind it, and whether it reproduces. `MIN_N` is the pre-registered floor below
which a partition is UNDERPOWERED and cannot trigger a sign-reversal verdict.
"""

import json
import math
import os

SC = os.environ.get("AURUM_M83_WORKDIR") or os.path.expanduser("~/.aurum/m83")
MIN_N = 5000  # pre-registered: below this a partition is UNDERPOWERED
RETAIN_STRONG = 0.70  # pre-registered: "survives" / "no dependency"
RETAIN_DEAD = 0.30  # pre-registered: "disappears"


def rank(v):
    """Average ranks, ties shared."""
    idx = sorted(range(len(v)), key=lambda i: v[i])
    out = [0.0] * len(v)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and v[idx[j + 1]] == v[idx[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[idx[k]] = avg
        i = j + 1
    return out


def pearson(a, b):
    n = len(a)
    if n < 3:
        return None
    ma = sum(a) / n
    mb = sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    if sa == 0 or sb == 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b, strict=True)) / (sa * sb)


def spearman(x, y):
    """IC as used throughout EDC-01..M82: Spearman rank correlation."""
    if len(x) < 3:
        return None
    return pearson(rank(x), rank(y))


def ic_on(idx, X, Y):
    """IC over a subset of row indices."""
    xs = [X[i] for i in idx]
    ys = [Y[i] for i in idx]
    return spearman(xs, ys)


def retention(ic, ref):
    if ic is None or ref in (None, 0.0):
        return None
    return abs(ic) / abs(ref)


def verdict(ic, ref, n):
    """Pre-registered classification of one partition."""
    if ic is None:
        return "NO-DATA"
    if n < MIN_N:
        return "UNDERPOWERED"
    if (ic > 0) != (ref > 0):
        return "SIGN-REVERSAL"
    r = retention(ic, ref)
    if r < RETAIN_DEAD:
        return "DISAPPEARS"
    if r < RETAIN_STRONG:
        return "WEAKENED"
    return "HOLDS"


def load_corpus(path, regime_map=None):
    """-> dict of parallel arrays. `regime_map`: t -> [regime, prev, dwell, _]."""
    with open(path) as fh:
        D = json.load(fh)
    rows = D["rows"]
    n = len(rows)
    feats = sorted({k for r in rows[:200] for k in r["f"]})
    out = {
        "n": n,
        "t": [r["t"] for r in rows],
        "year": [int(r["t"][:4]) for r in rows],
        "session": [r["session"] or "none" for r in rows],
        "F": {
            f: [float(r["f"][f]) if f in r["f"] else None for r in rows] for f in feats
        },
        "Y": {
            h: [float(r["y"][h]) if h in r["y"] else None for r in rows]
            for h in ("1", "3", "6", "12", "24", "72")
        },
        "mfe": [float(r["mfe"]) for r in rows],
        "mae": [float(r["mae"]) for r in rows],
        "meta": {k: D[k] for k in ("counts", "regimes", "years", "sessions") if k in D},
    }
    if regime_map is not None:
        out["regime"] = [
            (regime_map.get(r["t"]) or [None])[0] or "UNRECONSTRUCTED" for r in rows
        ]
    else:
        out["regime"] = [r["regime"] or "UNRECORDED" for r in rows]
    return out


def valid_idx(C, h):
    """Row indices where the horizon label exists."""
    Y = C["Y"][h]
    return [i for i in range(C["n"]) if Y[i] is not None]


def write(name, text):
    with open(f"{SC}/reports/{name}", "w") as fh:
        fh.write(text)
    print(f"  wrote {name} ({len(text.splitlines())} lines)")
