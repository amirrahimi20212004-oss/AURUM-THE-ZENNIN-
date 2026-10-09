"""M91 completion: out-of-sample persistence, and cross-market propagation.

Two things M91 could not do when it was written, both now possible because the
post-encoding-change sample has grown from 16 days to ~52.

OUT OF SAMPLE. M91's long-memory result was established on 2026-07-22..08-07.
The extension (2026-08-07..09-12) was pulled afterwards and has never been
looked at. Thresholds are taken from the ORIGINAL window and applied unchanged
to the extension, so nothing is fitted on the data it is scored against.

CROSS-MARKET (Section 4b). XAU/USD, EUR/USD and NAS100/USD all carry a live
spread field from 2026-07-22. States are aligned on a common one-minute grid
and tested for contemporaneous association and for lead/lag.
"""

from __future__ import annotations

import json
import math
import sys
from array import array
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

OUT = Path(sys.argv[1])
BASE_DIR = Path(sys.argv[2])  # original window (ticks_*.parquet)
EXT_FILES = [Path(p) for p in sys.argv[3].split(",") if p]
XM_FILES = [Path(p) for p in sys.argv[4].split(",") if p]

SEG_GAP_US = 3600 * 1_000_000
PIN_MIN_TICKS = 1000
STATES = ("NORMAL", "ELEVATED", "STRESSED")
HORIZONS = (1, 5, 30, 60)
LIVE_FROM = "2026-07-22"


def load(paths, *, only_from=None):
    ts, sp = array("q"), array("d")
    for f in sorted(paths):
        pf = pq.ParquetFile(f)
        names = set(pf.schema_arrow.names)
        bid = "bid" if "bid" in names else "price"
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", bid, "ask"]).to_pydict()
            for t, b, a in zip(tb["ts"], tb[bid], tb["ask"], strict=True):
                if a is None or b is None:
                    continue
                if only_from and t.strftime("%Y-%m-%d") < only_from:
                    continue
                ts.append(int(t.timestamp() * 1_000_000))
                sp.append(a - b)
    return ts, sp


def varying(ts, sp):
    """Drop pinned stretches; return index list and segment bounds."""
    n = len(ts)
    segs, s = [], 0
    for i in range(1, n):
        if ts[i] - ts[i - 1] > SEG_GAP_US:
            segs.append((s, i))
            s = i
    segs.append((s, n))
    pinned = bytearray(n)
    for a, b in segs:
        i = a
        while i < b:
            j = i + 1
            while j < b and sp[j] == sp[i]:
                j += 1
            if j - i >= PIN_MIN_TICKS:
                for t in range(i, j):
                    pinned[t] = 1
            i = j
    keep = [i for i in range(n) if not pinned[i]]
    bounds, s = [], 0
    for x in range(1, len(keep)):
        if keep[x] != keep[x - 1] + 1 or ts[keep[x]] - ts[keep[x - 1]] > SEG_GAP_US:
            bounds.append((s, x))
            s = x
    bounds.append((s, len(keep)))
    return keep, [(a, b) for a, b in bounds if b - a > max(HORIZONS)]


def matmul(a, b):
    return [
        [sum(a[i][t] * b[t][j] for t in range(3)) for j in range(3)] for i in range(3)
    ]


def mpow(p, k):
    r = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    base = [row[:] for row in p]
    while k:
        if k & 1:
            r = matmul(r, base)
        base = matmul(base, base)
        k >>= 1
    return r


def excess_table(st, bounds):
    def mat(k):
        m = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        for a, b in bounds:
            for i in range(a, b - k):
                m[st[i]][st[i + k]] += 1
        return m

    m1 = mat(1)
    p1 = [[c / sum(r) if sum(r) else 0.0 for c in r] for r in m1]
    out = {}
    for k in HORIZONS:
        mk = mat(k)
        pk = [[c / sum(r) if sum(r) else 0.0 for c in r] for r in mk]
        pm = mpow(p1, k)
        out[k] = {
            "empirical_diag": [pk[i][i] for i in range(3)],
            "markov_diag": [pm[i][i] for i in range(3)],
            "excess": [pk[i][i] - pm[i][i] for i in range(3)],
            "n": [sum(r) for r in mk],
        }
    return out, p1


def classify(v, t75, t90):
    return 0 if v <= t75 else (1 if v <= t90 else 2)


def main() -> None:
    res: dict[str, object] = {}

    # ---- in-sample thresholds, from the ORIGINAL window only --------------
    b_ts, b_sp = load(BASE_DIR.glob("ticks_*.parquet"), only_from=LIVE_FROM)
    b_keep, b_bounds = varying(b_ts, b_sp)
    b_v = [b_sp[i] for i in b_keep]
    srt = sorted(b_v)
    t75, t90 = srt[int(0.75 * len(srt))], srt[int(0.90 * len(srt))]
    del srt
    b_st = array("b", (classify(v, t75, t90) for v in b_v))
    b_tab, _ = excess_table(b_st, b_bounds)
    res["in_sample"] = {
        "ticks": len(b_v),
        "thresholds": {"p75": t75, "p90": t90},
        "occupancy": {STATES[i]: Counter(b_st)[i] / len(b_st) for i in range(3)},
        "table": b_tab,
    }
    print(f"IN-SAMPLE   n={len(b_v):,} t75={t75:.4f} t90={t90:.4f}")

    # ---- out of sample: extension, SAME thresholds ------------------------
    e_ts, e_sp = load(EXT_FILES)
    e_keep, e_bounds = varying(e_ts, e_sp)
    e_v = [e_sp[i] for i in e_keep]
    e_st = array("b", (classify(v, t75, t90) for v in e_v))
    e_tab, _ = excess_table(e_st, e_bounds)
    res["out_of_sample"] = {
        "ticks": len(e_v),
        "thresholds_from": "in_sample window, unchanged",
        "occupancy": {STATES[i]: Counter(e_st)[i] / len(e_st) for i in range(3)},
        "table": e_tab,
    }
    print(f"OUT-OF-SAMPLE n={len(e_v):,} (thresholds unchanged)")
    print(
        f"\n{'k':>4} {'state':>9} {'in-sample':>10} {'out-of-sample':>14} "
        f"{'sign':>6}"
    )
    reversals = 0
    for k in HORIZONS:
        for i, s in enumerate(STATES):
            a = b_tab[k]["excess"][i]
            c = e_tab[k]["excess"][i]
            same = (a > 0) == (c > 0)
            if not same:
                reversals += 1
            print(
                f"{k:>4} {s:>9} {a:>+10.4f} {c:>+14.4f} "
                f"{'ok' if same else 'REVERSAL':>6}"
            )
    res["sign_reversals_in_sample_vs_oos"] = reversals

    # ---- cross-market propagation (Section 4b) ----------------------------
    # Each instrument's spread state on a shared one-minute grid: the state of
    # the last tick in each minute. Only minutes present in all instruments are
    # compared, so nothing is filled forward.
    grids: dict[str, dict[int, int]] = {}
    all_ts = list(b_ts) + list(e_ts)
    all_sp = list(b_sp) + list(e_sp)
    order = sorted(range(len(all_ts)), key=lambda i: all_ts[i])
    xa = array("q", (all_ts[i] for i in order))
    xs = array("d", (all_sp[i] for i in order))
    xk, _ = varying(xa, xs)
    xv = [xs[i] for i in xk]
    srt = sorted(xv)
    xt75, xt90 = srt[int(0.75 * len(srt))], srt[int(0.90 * len(srt))]
    del srt
    g: dict[int, int] = {}
    for idx, i in enumerate(xk):
        g[xa[i] // 60_000_000] = classify(xv[idx], xt75, xt90)
    grids["XAUUSD"] = g

    for f in XM_FILES:
        ts, sp = load([f], only_from=LIVE_FROM)
        if not ts:
            continue
        keep, _ = varying(ts, sp)
        v = [sp[i] for i in keep]
        if len(v) < 50_000:
            continue
        srt = sorted(v)
        a75, a90 = srt[int(0.75 * len(srt))], srt[int(0.90 * len(srt))]
        del srt
        gg: dict[int, int] = {}
        for idx, i in enumerate(keep):
            gg[ts[i] // 60_000_000] = classify(v[idx], a75, a90)
        grids[f.stem] = gg
        print(
            f"  cross-market {f.stem}: {len(v):,} varying ticks, "
            f"{len(gg):,} minutes"
        )

    xm: dict[str, object] = {}
    base = grids["XAUUSD"]
    for name, other in grids.items():
        if name == "XAUUSD":
            continue
        shared = sorted(set(base) & set(other))
        if len(shared) < 1000:
            xm[name] = {"shared_minutes": len(shared), "note": "insufficient overlap"}
            continue
        # contemporaneous association
        tab = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        for m in shared:
            tab[base[m]][other[m]] += 1
        n = sum(sum(r) for r in tab)
        rows = [sum(r) for r in tab]
        cols = [sum(tab[i][j] for i in range(3)) for j in range(3)]
        chi2 = sum(
            (tab[i][j] - rows[i] * cols[j] / n) ** 2 / (rows[i] * cols[j] / n)
            for i in range(3)
            for j in range(3)
            if rows[i] and cols[j]
        )
        cramers_v = math.sqrt(chi2 / (n * 2)) if n else float("nan")
        # lead/lag: does XAU's state at m predict the peer at m+lag, vs lag 0?
        lags = {}
        for lag in (-30, -10, -5, -1, 0, 1, 5, 10, 30):
            hit = tot = 0
            for m in shared:
                o = other.get(m + lag)
                if o is None:
                    continue
                tot += 1
                if base[m] == o:
                    hit += 1
            lags[lag] = {"n": tot, "agreement": hit / tot if tot else None}
        xm[name] = {
            "shared_minutes": len(shared),
            "contingency": tab,
            "cramers_v": cramers_v,
            "agreement_by_lag": lags,
        }
    res["cross_market"] = xm

    OUT.write_text(json.dumps(res, indent=1, default=float))
    print(f"\nwrote {OUT}")
    for name, v in xm.items():
        if "cramers_v" in v:
            best = max(
                (x for x in v["agreement_by_lag"].items() if x[1]["agreement"]),
                key=lambda kv: kv[1]["agreement"],
            )
            print(
                f"  {name}: shared={v['shared_minutes']:,} "
                f"cramers_v={v['cramers_v']:.4f} "
                f"best lag={best[0]} agreement={best[1]['agreement']:.4f} "
                f"(lag0={v['agreement_by_lag'][0]['agreement']:.4f})"
            )


if __name__ == "__main__":
    main()
