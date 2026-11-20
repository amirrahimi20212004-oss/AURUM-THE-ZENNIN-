"""Derived-stream contract and the reference stream used to exercise the incremental invariant (GR-36 draft).

A stream emits, at every evaluation time t (each distinct effective_available_at), records computed from as_of(t) for the
entities touched by the facts that became available at t. Two implementations must agree byte-for-byte:
* apply()     : incremental, with carried state, cached per-session summaries and a cross-session EWMA cache that is
                invalidated from the earliest changed session onward;
* recompute() : the full-recomputation oracle, from the as_of(t) view only.

SessionStatsStream is a synthetic reference stream (session statistics, a session-local 2-evaluation confirmation and
a cross-session EWMA). It is infrastructure for tests, not a market model, and makes no prediction.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

from .canon import chash

_CODE_HASH = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def session_summary(bars: dict) -> dict:
    items = sorted(((int(k), v) for k, v in bars.items()), key=lambda kv: kv[0])
    closes = [v[1] for _, v in items]
    n = len(closes)
    mean = sum(closes) / n
    sd = math.sqrt(sum((c - mean) ** 2 for c in closes) / n)
    high = max(v[2] for _, v in items)
    low = min(v[3] for _, v in items)
    raw = ["up" if b > a else ("down" if b < a else "flat") for a, b in zip(closes, closes[1:])]
    conf = "insufficient_data"
    for i in range(1, len(raw)):
        if raw[i] == raw[i - 1]:
            conf = raw[i]
    return dict(n_bars=n, mean_close=mean, sd_close=sd, high=high, low=low, last_close=closes[-1],
                confirmed_dir=conf, range_rel=(high - low) / closes[-1])


class SessionStatsStream:
    name = "session_stats"

    def __init__(self, alpha: float = 0.2):
        self.alpha = alpha
        self.version = chash(dict(name=self.name, alpha=alpha, code=_CODE_HASH))[:16]

    # ---------------------------------------------------------------- incremental
    def init_state(self) -> dict:
        return dict(bars={}, summary={}, ewma={})

    def _ewma_upto(self, state: dict, s: str) -> float:
        prev = None
        for x in sorted(k for k in state["summary"] if k <= s):
            if x in state["ewma"]:
                prev = state["ewma"][x]
                continue
            r = state["summary"][x]["range_rel"]
            prev = r if prev is None else self.alpha * r + (1 - self.alpha) * prev
            state["ewma"][x] = prev
        return prev

    def apply(self, state: dict, facts: list, t: int):
        affected = set()
        for f in facts:
            if f.series != "bar":
                continue
            s, et = f.key, str(f.source_event_time)
            cur = state["bars"].setdefault(s, {}).get(et)
            if cur is None or f.vintage > cur[0]:
                state["bars"][s][et] = [f.vintage, f.payload["close"], f.payload["high"], f.payload["low"]]
            affected.add(s)
        if affected:
            lo = min(affected)
            for s in affected:
                state["summary"][s] = session_summary(state["bars"][s])
            for k in [k for k in state["ewma"] if k >= lo]:
                del state["ewma"][k]
        out = [dict(session=s, **state["summary"][s], ewma_range=self._ewma_upto(state, s)) for s in sorted(affected)]
        return state, out

    # ---------------------------------------------------------------- full-recomputation oracle
    def recompute(self, view: list, trigger: list, t: int) -> list:
        bars: dict = {}
        for f in view:
            if f.series == "bar":
                bars.setdefault(f.key, {})[str(f.source_event_time)] = [f.vintage, f.payload["close"], f.payload["high"],
                                                                f.payload["low"]]
        affected = sorted({f.key for f in trigger if f.series == "bar"})
        summ = {s: session_summary(b) for s, b in bars.items()}
        out = []
        for s in affected:
            prev = None
            for x in sorted(k for k in summ if k <= s):
                r = summ[x]["range_rel"]
                prev = r if prev is None else self.alpha * r + (1 - self.alpha) * prev
            out.append(dict(session=s, **summ[s], ewma_range=prev))
        return out
