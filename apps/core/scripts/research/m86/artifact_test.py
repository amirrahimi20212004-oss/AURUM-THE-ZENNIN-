"""M86 — Measurement Audit (Pillar 8 #3) on V-3's result.

V-3 found volume percentile correlates NEGATIVELY with |forward_return_atr|
(-0.052 at h=12), and ATR percentile more strongly so (-0.142). Both would be
read as "high participation precedes smaller moves".

The suspicion, stated before this test: `forward_return_atr` divides the
forward return by ATR AT THE STATE. Any feature correlated with ATR therefore
inherits a spurious negative correlation with the normalised |return| through
the DENOMINATOR alone. This is M80's artifact class E.

Decisive test: recompute the same correlations against the RAW forward return,
which has no ATR in it. If the effect is real it survives; if it is the
denominator it inverts or vanishes.
"""

import json
import os
import pathlib
import sys
from collections import deque
from datetime import UTC, datetime

import psycopg

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))
from lib import spearman

from aurum_core.research_runner.state_sampler import sample_states

SC = os.environ.get("AURUM_M86_WORKDIR", "/tmp/m86")
DSN = os.environ.get("AURUM_DSN", "postgresql://postgres:postgres@localhost:5432/aurum")
HOLDOUT = datetime(2024, 7, 1, tzinfo=UTC)
FROM = datetime(2021, 1, 1, tzinfo=UTC)


def quarters(a, b):
    cur = a
    while cur < b:
        y, m = cur.year, cur.month + 3
        while m > 12:
            m -= 12
            y += 1
        nxt = min(cur.replace(year=y, month=m), b)
        yield cur, nxt
        cur = nxt


def trailing_pct(values, window=5760):
    out = [None] * len(values)
    buf: deque = deque()
    for i, v in enumerate(values):
        if len(buf) >= 200:
            out[i] = sum(1 for x in buf if x < v) / len(buf)
        buf.append(v)
        if len(buf) > window:
            buf.popleft()
    return out


print("sampling with BOTH raw and ATR-normalised labels...", flush=True)
states = []
for a, b in quarters(FROM, HOLDOUT):
    states.extend(
        sample_states(
            instrument="XAU/USD",
            timeframe="5m",
            start=a,
            end=b,
            holdout_start=HOLDOUT,
            label_start_offset=1,
        )
    )
print(f"  {len(states):,} states", flush=True)

with psycopg.connect(DSN) as conn:
    vol = {
        ct.isoformat(): v
        for ct, v in conn.execute(
            "SELECT close_time, volume FROM marketdata.candles "
            "WHERE instrument='XAU/USD' AND timeframe='5m' AND volume IS NOT NULL"
        ).fetchall()
    }

S = [s for s in states if s.evaluation_time.isoformat() in vol]
atr = [float(s.features["atr"]) for s in S]
vpct = trailing_pct([float(vol[s.evaluation_time.isoformat()]) for s in S])
apct = trailing_pct(atr)

out = {}
print(
    f"\n{'feature':12} {'h':>3} {'n':>8} "
    f"{'IC vs |raw|':>13} {'IC vs |ATR-norm|':>18}  verdict"
)
for h in (3, 12):
    idx = [
        i
        for i, s in enumerate(S)
        if h in s.outcomes and s.outcomes[h].forward_return_atr is not None
    ]
    raw_abs = [abs(float(S[i].outcomes[h].forward_return)) for i in idx]
    nrm_abs = [abs(float(S[i].outcomes[h].forward_return_atr)) for i in idx]
    for name, series in (("volume_pct", vpct), ("atr_pct", apct)):
        sub = [i for i in idx if series[i] is not None]
        xs = [series[i] for i in sub]
        pos = {v: k for k, v in enumerate(idx)}
        ra = [raw_abs[pos[i]] for i in sub]
        na = [nrm_abs[pos[i]] for i in sub]
        ic_raw, ic_nrm = spearman(xs, ra), spearman(xs, na)
        flipped = (ic_raw > 0) != (ic_nrm > 0)
        out[f"{name}|{h}"] = {
            "n": len(sub),
            "ic_vs_raw_abs": ic_raw,
            "ic_vs_norm_abs": ic_nrm,
            "sign_flipped": flipped,
        }
        print(
            f"{name:12} {h:>3} {len(sub):>8,} {ic_raw:>+13.5f} {ic_nrm:>+18.5f}  "
            f"{'SIGN FLIPS — artifact confirmed' if flipped else 'same sign'}"
        )

os.makedirs(SC, exist_ok=True)
with open(f"{SC}/artifact_test.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nARTIFACT TEST COMPLETE")
