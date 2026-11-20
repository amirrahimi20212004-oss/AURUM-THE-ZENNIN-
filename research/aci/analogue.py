"""Descriptive historical analogue retrieval (EME; WS-A §4; proposal §6.2). AR-5: DESCRIPTIVE ONLY.

Given a query signature at time T, it returns comparable past episodes and the OBSERVED statistics of what followed
them, under the following rules:
* episodes must be anchored at least `embargo_ns` before T (no overlap with the query's own horizon);
* an outcome is used only if its available_time <= T (forbidden edge F-7);
* continuous features are standardised with means / sds over the visible episodes only (as of T);
* the result carries effective N, dispersion, a base summary over all visible episodes and an out-of-distribution flag
  (nearest distance above the frozen quantile of leave-one-out nearest distances among visible episodes);
* if fewer than `min_visible` visible episodes exist, or the query is out of distribution, the status is
  NO_COMPARABLE_HISTORY.

The result never contains a forecast, probability, signal or trade field. predictive_status is always
NOT_ESTABLISHED: similarity is not demonstrated predictive value.
"""
from __future__ import annotations

import math

from .schemas import AnalogueResult, EpisodeIndexEntry

OOD_QUANTILE = 0.95            # frozen a priori


def _summ(vals: list[float]) -> dict:
    if not vals:
        return dict(n=0)
    v = sorted(vals)
    n = len(v)
    mean = sum(v) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in v) / (n - 1)) if n > 1 else 0.0
    q = lambda p: v[min(n - 1, max(0, int(math.floor(p * (n - 1) + 0.5))))]
    return dict(n=n, mean=mean, sd=sd, q10=q(0.10), q50=q(0.50), q90=q(0.90))


class EpisodeIndex:
    def __init__(self, entries: list[EpisodeIndexEntry]):
        self.entries = sorted((e.validate() for e in entries), key=lambda e: (e.anchor_time, e.episode_id))

    def _visible(self, t: int, embargo: int):
        return [e for e in self.entries if e.anchor_time <= t - embargo]

    @staticmethod
    def _scales(eps, keys):
        sc = {}
        for k in keys:
            xs = [e.signature_num[k] for e in eps if k in e.signature_num]
            m = sum(xs) / len(xs) if xs else 0.0
            s = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else 0.0
            sc[k] = (m, s if s > 0 else 1.0)
        return sc

    @staticmethod
    def _dist(a: dict, b: dict, sc: dict) -> float:
        return math.sqrt(sum(((a[k] - sc[k][0]) / sc[k][1] - (b[k] - sc[k][0]) / sc[k][1]) ** 2 for k in sc))

    def query(self, t: int, signature_cat: dict, signature_num: dict, k: int = 10, embargo_ns: int = 0,
              min_visible: int = 20) -> AnalogueResult:
        vis = [e for e in self._visible(t, embargo_ns) if e.signature_cat == signature_cat]
        keys = sorted(signature_num)
        names = sorted({o["name"] for e in vis for o in e.outcomes})

        def known(e):
            return {o["name"]: o["value"] for o in e.outcomes if o["available_time"] <= t}

        base = {n: _summ([known(e)[n] for e in vis if n in known(e)]) for n in names}
        if len(vis) < min_visible:
            return AnalogueResult(query_time=t, status="NO_COMPARABLE_HISTORY", neighbours=(), effective_n=0.0,
                                  outcome_summary={}, base_summary=base, ood=False, nearest_distance=None,
                                  ood_threshold=None, n_visible=len(vis)).validate()
        sc = self._scales(vis, keys)
        d = sorted(((self._dist(signature_num, e.signature_num, sc), e.episode_id, e) for e in vis), key=lambda x: (x[0], x[1]))
        loo = sorted(min(self._dist(a.signature_num, b.signature_num, sc) for b in vis if b is not a) for a in vis)
        thr = loo[min(len(loo) - 1, int(math.floor(OOD_QUANTILE * (len(loo) - 1) + 0.5)))]
        ood = d[0][0] > thr
        nb = d[:k]
        outs = {n: _summ([known(e)[n] for _, _, e in nb if n in known(e)]) for n in names}
        status = "NO_COMPARABLE_HISTORY" if ood else "OK"
        return AnalogueResult(query_time=t, status=status,
                              neighbours=tuple(dict(episode_id=i, distance=round(x, 12)) for x, i, _ in nb),
                              effective_n=float(len(nb)), outcome_summary=outs, base_summary=base, ood=ood,
                              nearest_distance=d[0][0], ood_threshold=thr, n_visible=len(vis)).validate()
