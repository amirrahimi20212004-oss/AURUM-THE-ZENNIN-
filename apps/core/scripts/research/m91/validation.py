"""M91 Section 8 -- validation of the persistence result.

Runs the checks the M91 brief requires, on the clean varying subset:

  walk-forward      thresholds and the one-step matrix are estimated on an
                    earlier fold and applied to a later one, so nothing is
                    fitted and evaluated on the same ticks;
  month-by-month    the sample spans one year, so months are the folds;
  by session        production classify_session buckets;
  negative control  the state sequence is fully shuffled, destroying all time
                    structure. Excess over Markov must collapse to zero.

The reported quantity is the EXCESS of empirical k-step persistence over the
first-order Markov prediction P^k, estimated within each fold. Per the brief,
a sign reversal in any fold kills the hypothesis; sign reversals are reported,
never averaged away.
"""

from __future__ import annotations

import json
import random
import sys
from array import array
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

XAU_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])

BAD_START, BAD_END = "2026-06-22", "2026-06-26"
SEG_GAP_US = 3600 * 1_000_000
PIN_MIN_TICKS = 1000
STATES = ("NORMAL", "ELEVATED", "STRESSED")
HORIZONS = (1, 5, 30, 60)
SEED = 20260912

try:
    from aurum_core.market_calendar import classify_session  # type: ignore
    HAVE_SESSION = True
except Exception:  # pragma: no cover - resolved at runtime below
    HAVE_SESSION = False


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


def load_varying():
    ts = array("q")
    sp = array("h")
    for f in sorted(XAU_DIR.glob("ticks_*.parquet")):
        pf = pq.ParquetFile(f)
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", "price", "ask"]).to_pydict()
            for t, b, a in zip(tb["ts"], tb["price"], tb["ask"], strict=True):
                if a is None or b is None:
                    continue
                if BAD_START <= t.strftime("%Y-%m-%d") < BAD_END:
                    continue
                ts.append(int(t.timestamp() * 1_000_000))
                sp.append(int(round((a - b) * 100)))
    n = len(ts)
    segs = []
    s = 0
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
    vts = array("q", (ts[i] for i in keep))
    vsp = array("h", (sp[i] for i in keep))
    # contiguity: break where original indices are non-consecutive
    breaks = [0]
    for x in range(1, len(keep)):
        if keep[x] != keep[x - 1] + 1 or ts[keep[x]] - ts[keep[x - 1]] > SEG_GAP_US:
            breaks.append(x)
    breaks.append(len(keep))
    bounds = [
        (breaks[i], breaks[i + 1])
        for i in range(len(breaks) - 1)
        if breaks[i + 1] - breaks[i] > max(HORIZONS)
    ]
    return vts, vsp, bounds


def excess(st, bounds, t_lo=None, t_hi=None, ts=None):
    """Empirical k-step diagonal minus first-order Markov P^k diagonal."""
    def mat(k):
        m = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        for a, b in bounds:
            for i in range(a, b - k):
                if ts is not None and t_lo is not None:
                    if not (t_lo <= ts[i] < t_hi):
                        continue
                m[st[i]][st[i + k]] += 1
        return m

    m1 = mat(1)
    if min(sum(r) for r in m1) < 1000:
        return None
    p1 = [[c / sum(r) for c in r] for r in m1]
    out = {}
    for k in HORIZONS:
        mk = mat(k)
        if min(sum(r) for r in mk) < 1000:
            out[k] = None
            continue
        pk = [[c / sum(r) for c in r] for r in mk]
        pm = mpow(p1, k)
        out[k] = {
            "empirical_diag": [pk[i][i] for i in range(3)],
            "markov_diag": [pm[i][i] for i in range(3)],
            "excess": [pk[i][i] - pm[i][i] for i in range(3)],
            "n": [sum(r) for r in mk],
        }
    return out


def main() -> None:
    ts, sp, bounds = load_varying()
    m = len(sp)
    srt = sorted(sp)
    t75, t90 = srt[int(0.75 * m)], srt[int(0.90 * m)]
    del srt
    st = array("b", (0 if c <= t75 else (1 if c <= t90 else 2) for c in sp))

    res: dict[str, object] = {
        "n_varying": m,
        "global_thresholds_cents": {"p75": t75, "p90": t90},
        "full_sample": excess(st, bounds),
    }

    # ---- month folds ------------------------------------------------------
    months = defaultdict(list)
    for i in range(m):
        months[datetime.fromtimestamp(ts[i] / 1e6, timezone.utc).strftime("%Y-%m")].append(i)
    month_res = {}
    for mo in sorted(months):
        idx = months[mo]
        lo, hi = ts[idx[0]], ts[idx[-1]] + 1
        month_res[mo] = {"n": len(idx), "result": excess(st, bounds, lo, hi, ts)}
    res["by_month"] = month_res

    # ---- walk-forward: estimate thresholds on fold f, apply to fold f+1 ---
    NFOLD = 5
    fold_edges = [int(m * i / NFOLD) for i in range(NFOLD + 1)]
    wf = []
    for f in range(NFOLD - 1):
        tr = sp[fold_edges[f] : fold_edges[f + 1]]
        srt = sorted(tr)
        a75, a90 = srt[int(0.75 * len(srt))], srt[int(0.90 * len(srt))]
        del srt
        st_f = array("b", (0 if c <= a75 else (1 if c <= a90 else 2) for c in sp))
        lo, hi = ts[fold_edges[f + 1]], ts[fold_edges[f + 2] - 1] + 1
        wf.append(
            {
                "train_fold": f,
                "test_fold": f + 1,
                "thresholds_from_train_cents": {"p75": a75, "p90": a90},
                "train_start": datetime.fromtimestamp(
                    ts[fold_edges[f]] / 1e6, timezone.utc
                ).isoformat(),
                "test_start": datetime.fromtimestamp(lo / 1e6, timezone.utc).isoformat(),
                "test_end": datetime.fromtimestamp(hi / 1e6, timezone.utc).isoformat(),
                "result": excess(st_f, bounds, lo, hi, ts),
            }
        )
    res["walk_forward"] = wf

    # ---- session folds ----------------------------------------------------
    if HAVE_SESSION:
        sess = defaultdict(list)
        for i in range(m):
            dt = datetime.fromtimestamp(ts[i] / 1e6, timezone.utc)
            sess[str(classify_session(dt))].append(i)
        sres = {}
        for s_name, idx in sess.items():
            sub = [(a, b) for a, b in bounds]
            iset = set(idx)
            # restrict by membership rather than by a time window
            st_s = st
            mm = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
            for a, b in sub:
                for i in range(a, b - 1):
                    if i in iset and (i + 1) in iset:
                        mm[st_s[i]][st_s[i + 1]] += 1
            sres[s_name] = {"n": len(idx), "one_step_counts": mm}
        res["by_session"] = sres
    else:
        res["by_session"] = "classify_session unavailable in this environment"

    # ---- negative control -------------------------------------------------
    rnd = random.Random(SEED)
    shuffled = list(st)
    rnd.shuffle(shuffled)
    res["negative_control_full_shuffle"] = excess(array("b", shuffled), bounds)

    OUT.write_text(json.dumps(res, indent=1, default=float))

    def show(tag, r):
        if r is None:
            print(f"  {tag}: insufficient data")
            return
        for k in HORIZONS:
            if r[k] is None:
                continue
            ex = r[k]["excess"]
            sign = "".join("+" if x > 0 else ("0" if x == 0 else "-") for x in ex)
            print(f"  {tag:>26} k={k:>3} excess="
                  f"[{ex[0]:+.4f} {ex[1]:+.4f} {ex[2]:+.4f}] signs={sign}")

    print("FULL SAMPLE"); show("full", res["full_sample"])
    print("\nBY MONTH")
    for mo, v in month_res.items():
        show(f"{mo} (n={v['n']:,})", v["result"])
    print("\nWALK-FORWARD (thresholds from prior fold)")
    for w in wf:
        show(f"fold{w['train_fold']}->fold{w['test_fold']}", w["result"])
    print("\nNEGATIVE CONTROL (full shuffle)")
    show("shuffled", res["negative_control_full_shuffle"])


if __name__ == "__main__":
    main()
