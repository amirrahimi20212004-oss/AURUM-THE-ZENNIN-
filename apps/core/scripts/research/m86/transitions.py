"""M86 Tier 0 — regime transition framework (R-1, R-2). No new data required.

R-2 is descriptive: the empirical transition matrix and dwell distribution.

R-1 asks what changes BEFORE a regime changes. The contamination hazard here is
specific and was recorded before the measurement: `RegimeEngine.classify`
consumes close_price, atr, true_range, rolling_range, ema_close_1h and
rolling_data_availability. A "predictor" built from those features predicts the
CLASSIFIER, not the market -- M80's error in a new costume. R-1 therefore draws
only on quantities OUTSIDE that set: volume, session, and the candle
body/wick geometry the classifier never sees.

Controls are matched on regime: pre-transition windows are compared against
windows preceding a randomly chosen NON-transition bar in the SAME regime, so
the comparison cannot be driven by regime composition.
"""

import json
import os
import pathlib
import statistics
import sys
from collections import Counter, defaultdict

import psycopg

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))
from lib import spearman  # noqa: F401

from aurum_core.common.rng import SeededRng

SC = os.environ.get("AURUM_M86_WORKDIR", "/tmp/m86")
CORPUS = os.environ.get("AURUM_M83_WORKDIR", SC)
DSN = os.environ.get("AURUM_DSN", "postgresql://postgres:postgres@localhost:5432/aurum")
LOOKBACK = 12  # bars examined before a transition (1 hour)
SEED = 79079
OUTSIDE = ("candle_body", "candle_upper_wick", "candle_lower_wick")

with open(f"{CORPUS}/regimes.json") as fh:
    RM = json.load(fh)["regimes"]
with open(f"{CORPUS}/m81_corpus.json") as fh:
    rows = json.load(fh)["rows"]
print(f"{len(rows):,} states, {len(RM):,} regime records", flush=True)

with psycopg.connect(DSN) as conn:
    vol = {
        ct.isoformat(): float(v)
        for ct, v in conn.execute(
            "SELECT close_time, volume FROM marketdata.candles "
            "WHERE instrument='XAU/USD' AND timeframe='5m' AND volume IS NOT NULL"
        ).fetchall()
    }

R = [(RM.get(r["t"]) or [None])[0] for r in rows]
S = [r["session"] or "none" for r in rows]
V = [vol.get(r["t"]) for r in rows]
F = {k: [float(r["f"].get(k, "nan")) for r in rows] for k in OUTSIDE}
n = len(rows)

# ---- R-2: transition matrix and dwell ---------------------------------------
trans = Counter()
dwell = defaultdict(list)
cur, run = R[0], 1
tpoints = []
for i in range(1, n):
    if R[i] == cur:
        run += 1
        continue
    if cur is not None and R[i] is not None:
        trans[(cur, R[i])] += 1
        dwell[cur].append(run)
        tpoints.append(i)
    cur, run = R[i], 1

print(
    f"\n=== R-2 — TRANSITIONS ===\n  {sum(trans.values()):,} transitions, "
    f"{len(set(R))-1} regimes"
)
regimes = sorted({r for r in R if r})
print(f"\n  {'from':16} {'n':>7} {'median dwell':>13} {'top destination':>28}")
r2 = {}
for g in regimes:
    outs = {b: c for (a, b), c in trans.items() if a == g}
    tot = sum(outs.values())
    if not tot:
        continue
    top = max(outs, key=outs.get)
    md = statistics.median(dwell[g]) if dwell[g] else 0
    r2[g] = {
        "exits": tot,
        "median_dwell_bars": md,
        "destinations": {
            k: v / tot for k, v in sorted(outs.items(), key=lambda t: -t[1])
        },
    }
    print(f"  {g:16} {tot:>7,} {md:>13.0f} {top:>20} {100*outs[top]/tot:>6.1f}%")

# ---- R-1: what changes before a transition, from OUTSIDE the classifier -----
print(f"\n=== R-1 — PRE-TRANSITION BEHAVIOUR ({LOOKBACK} bars, regime-matched) ===")
rng = SeededRng(seed=SEED)
by_regime_idx = defaultdict(list)
for i in range(LOOKBACK, n):
    if R[i] is not None:
        by_regime_idx[R[i]].append(i)
tset = set(tpoints)
controls = []
for i in tpoints:
    pool = [
        j for j in by_regime_idx.get(R[i - 1], []) if j not in tset and j >= LOOKBACK
    ]
    if pool:
        controls.append(
            pool[rng.below(len(pool))]
            if hasattr(rng, "below")
            else rng.shuffled(pool)[0]
        )
print(f"  {len(tpoints):,} transitions vs {len(controls):,} regime-matched controls")


def window_stat(at, series):
    vals = [series[j] for j in range(at - LOOKBACK, at) if series[j] is not None]
    return sum(vals) / len(vals) if vals else None


r1 = {}
for name, series in [("volume", V)] + [(k, F[k]) for k in OUTSIDE]:
    t_vals, c_vals = [], []
    for i0 in tpoints:
        v = window_stat(i0, series)
        if v is not None:
            t_vals.append(v)
    for i0 in controls:
        v = window_stat(i0, series)
        if v is not None:
            c_vals.append(v)
    if len(t_vals) < 100 or len(c_vals) < 100:
        continue
    mt, mc = statistics.mean(t_vals), statistics.mean(c_vals)
    sd = statistics.pstdev(t_vals + c_vals)
    d = (mt - mc) / sd if sd else 0.0
    r1[name] = {
        "n_transition": len(t_vals),
        "n_control": len(c_vals),
        "mean_pre_transition": mt,
        "mean_control": mc,
        "cohens_d": d,
    }
    print(f"  {name:20} pre-transition {mt:>12.4f}  control {mc:>12.4f}  d={d:+.4f}")

# session composition before transitions vs overall
sess_t = Counter(S[i] for i in tpoints)
sess_all = Counter(S)
print("\n  session share, pre-transition vs corpus:")
r1_sess = {}
for k in sorted(sess_all):
    a = 100 * sess_t[k] / max(1, sum(sess_t.values()))
    b = 100 * sess_all[k] / len(S)
    r1_sess[k] = {"transition_pct": a, "corpus_pct": b, "lift": a - b}
    print(f"    {k:20} {a:>6.2f}%  vs  {b:>6.2f}%   lift {a-b:+6.2f}pp")

os.makedirs(SC, exist_ok=True)
with open(f"{SC}/transitions.json", "w") as fh:
    json.dump(
        {
            "r2": r2,
            "r1": r1,
            "r1_session": r1_sess,
            "n_transitions": len(tpoints),
            "lookback": LOOKBACK,
        },
        fh,
        indent=1,
    )
print("\nTRANSITION FRAMEWORK COMPLETE")
