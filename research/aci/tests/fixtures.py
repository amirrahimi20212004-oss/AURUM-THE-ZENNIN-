"""Synthetic, seeded fixtures (no market data). Times are 2019 UTC ns (outside the protected period)."""
from __future__ import annotations

import random

from aci.schemas import Fact

T0 = 1_546_300_800 * 10**9          # 2019-01-01T00:00:00Z
MIN = 60 * 10**9
DAY = 86_400 * 10**9


def bars(seed=1, n_sessions=6, n_bars=12, delay_ns=10**9):
    rng = random.Random(seed)
    out = []
    for s in range(n_sessions):
        px = 100.0 + rng.uniform(-5, 5)
        for b in range(n_bars):
            et = T0 + s * DAY + b * MIN
            px += rng.gauss(0, 1)
            out.append(Fact("synthetic", "bar", f"S{s:04d}", et, et + delay_ns, 1, "MEASUREMENT",
                            dict(close=round(px, 4), high=round(px + abs(rng.gauss(0, 1)), 4),
                                 low=round(px - abs(rng.gauss(0, 1)), 4))))
    return out


def revisions(facts, seed=2, frac=0.2, lag_ns=30 * MIN):
    rng = random.Random(seed)
    out = []
    for f in facts:
        if rng.random() < frac:
            p = dict(f.payload, close=round(f.payload["close"] + rng.gauss(0, 0.5), 4))
            p["high"], p["low"] = max(p["high"], p["close"]), min(p["low"], p["close"])
            out.append(Fact(f.source, f.series, f.key, f.source_event_time, f.source_available_time + lag_ns, 2, f.kind, p,
                            revision_of=f.content_id()))
    return out


def end_time(facts):
    return max(f.source_available_time for f in facts) + MIN
