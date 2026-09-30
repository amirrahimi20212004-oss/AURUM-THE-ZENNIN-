"""P818 Phase 7 — does the opening range need compression before expansion?

The folk theory of the breakout is that a quiet period stores energy
which the open releases. It is testable: if it is true, a measure of
prior compression should predict the trade, and a measure of prior
expansion should predict against it. P815 found a volatility-compression
effect that partially replicated in P817 and then failed a randomisation
control, so the theory arrives here already wounded, and this phase is
where it is either revived with better measurement or finished off.

Four estimators rather than one, because they disagree by design.
Close-to-close sees only settlement; Parkinson sees the range and is
roughly five times as efficient on the same sample; Garman-Klass adds
the open and the close and is more efficient still but assumes no gap;
true range is the only one that does not, which is why the stop models
use it. Where they disagree, the disagreement is itself a feature: a
day whose range volatility is high and whose close-to-close volatility
is low is a day of churn, and a breakout is not the same trade on it.
"""

from __future__ import annotations

from math import log, sqrt

LN2 = log(2.0)
GK_C = 2.0 * LN2 - 1.0


def parkinson(highs, lows) -> float | None:
    """Range-based volatility. Five times as sample-efficient as close-to-close."""
    acc, n = 0.0, 0
    for h, low in zip(highs, lows, strict=True):
        if h > 0 and low > 0:
            acc += log(h / low) ** 2
            n += 1
    return sqrt(acc / (4.0 * LN2 * n)) if n else None


def garman_klass(opens, highs, lows, closes) -> float | None:
    """Open-high-low-close volatility. Assumes no overnight gap, and so
    understates any instrument that has one — which is most of them, and
    is why it is reported beside Parkinson rather than instead of it."""
    acc, n = 0.0, 0
    for o, h, low, c in zip(opens, highs, lows, closes, strict=True):
        if min(o, h, low, c) <= 0:
            continue
        acc += 0.5 * log(h / low) ** 2 - GK_C * log(c / o) ** 2
        n += 1
    if not n:
        return None
    v = acc / n
    return sqrt(v) if v > 0 else 0.0


def realized(returns) -> float | None:
    n = len(returns)
    if n < 2:
        return None
    m = sum(returns) / n
    return sqrt(sum((r - m) ** 2 for r in returns) / (n - 1))


def features(s, nb: int, hist: dict) -> dict:
    """Eight volatility variables, all from sessions strictly before this one.

    The one exception is the opening range's own realised volatility,
    which is known the moment the range completes and so is causal for
    every entry that can follow it.
    """
    rets = hist.get("returns", [])
    rv20 = realized(rets[-20:]) if len(rets) >= 20 else None
    rv5 = realized(rets[-5:]) if len(rets) >= 5 else None
    rv60 = realized(rets[-60:]) if len(rets) >= 60 else None

    # Compression: the last week against the last month. Below one is a
    # market that has gone quiet relative to its own recent past, which
    # is the state the folk theory says a breakout needs.
    compression = rv5 / rv20 if (rv5 and rv20) else None

    # Expansion: today's opening range against its own recent median.
    # Known at the end of the range, so causal.
    or_rng = (max(s.h[i] for i in range(nb)) - min(s.l[i] for i in range(nb)))
    med_or = hist.get("median_or_range")
    expansion = or_rng / med_or if med_or else None

    # Persistence: does a volatile day follow a volatile day? The lag-1
    # autocorrelation of absolute returns, which is the standard
    # volatility-clustering statistic.
    persistence = None
    a = [abs(r) for r in rets[-60:]]
    if len(a) >= 20:
        m = sum(a) / len(a)
        num = sum((a[i] - m) * (a[i - 1] - m) for i in range(1, len(a)))
        den = sum((x - m) ** 2 for x in a)
        persistence = num / den if den > 0 else None

    # Volatility of volatility: how unstable the volatility estimate
    # itself has been. A high value means any regime label fitted to
    # this instrument is about to go stale.
    vov = None
    rolls = hist.get("rolling_rv5", [])
    if len(rolls) >= 20:
        w = rolls[-20:]
        mu = sum(w) / len(w)
        vov = sqrt(sum((x - mu) ** 2 for x in w) / (len(w) - 1)) / mu \
            if mu > 0 else None

    return {
        "vol_atr14": hist.get("atr14"),
        "vol_realized20": rv20,
        "vol_realized60": rv60,
        "vol_parkinson": hist.get("parkinson20"),
        "vol_garman_klass": hist.get("gk20"),
        "vol_compression": compression,
        "vol_expansion": expansion,
        "vol_persistence": persistence,
        "vol_of_vol": vov,
        # The disagreement between a range estimator and a settlement
        # estimator. High means churn inside wide bars.
        "vol_churn": (hist["parkinson20"] / rv20
                      if hist.get("parkinson20") and rv20 else None),
    }


NAMES = ("vol_atr14", "vol_realized20", "vol_realized60", "vol_parkinson",
         "vol_garman_klass", "vol_compression", "vol_expansion",
         "vol_persistence", "vol_of_vol", "vol_churn")
