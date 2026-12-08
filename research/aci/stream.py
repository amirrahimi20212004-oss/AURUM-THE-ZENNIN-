"""Derived-stream contract and the reference stream used to exercise the incremental invariant (GR-36 draft).

A stream emits, at every evaluation time t (a time at which the visible state of at least one datum changes; see
FactStore.changes_at), records computed from as_of(t) for the affected entities. A change is a datum becoming visible,
being replaced by a correction, or being withdrawn (CONFLICTED). Two implementations must agree byte-for-byte:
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
    closes = [v[0] for _, v in items]
    n = len(closes)
    mean = sum(closes) / n
    sd = math.sqrt(sum((c - mean) ** 2 for c in closes) / n)
    high = max(v[1] for _, v in items)
    low = min(v[2] for _, v in items)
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

    def _emit(self, s: str, summ: dict | None, ewma) -> dict:
        if summ is None:
            return dict(session=s, n_bars=0, withdrawn=True, ewma_range=ewma)
        return dict(session=s, **summ, ewma_range=ewma)

    def apply(self, state: dict, changes: list, t: int):
        """changes: [(base, Fact | None, signature)] from FactStore.changes_at(t)."""
        affected = set()
        for base, f, _sig in changes:
            if base[1] != "bar":
                continue
            s, et = base[2], str(base[3])
            bars = state["bars"].setdefault(s, {})
            if f is None:
                bars.pop(et, None)
            else:
                bars[et] = [f.payload["close"], f.payload["high"], f.payload["low"]]
            affected.add(s)
        if affected:
            lo = min(affected)
            for s in affected:
                if state["bars"][s]:
                    state["summary"][s] = session_summary(state["bars"][s])
                else:
                    state["summary"].pop(s, None)
            for k in [k for k in state["ewma"] if k >= lo]:
                del state["ewma"][k]
        out = [self._emit(s, state["summary"].get(s), self._ewma_upto(state, s)) for s in sorted(affected)]
        return state, out

    # ---------------------------------------------------------------- full-recomputation oracle
    def recompute(self, view: list, changes: list, t: int) -> list:
        bars: dict = {}
        for f in view:
            if f.series == "bar":
                bars.setdefault(f.key, {})[str(f.source_event_time)] = [f.payload["close"], f.payload["high"],
                                                                        f.payload["low"]]
        affected = sorted({b[2] for b, _f, _s in changes if b[1] == "bar"})
        summ = {s: session_summary(b) for s, b in bars.items()}
        out = []
        for s in affected:
            prev = None
            for x in sorted(k for k in summ if k <= s):
                r = summ[x]["range_rel"]
                prev = r if prev is None else self.alpha * r + (1 - self.alpha) * prev
            out.append(self._emit(s, summ.get(s), prev))
        return out
