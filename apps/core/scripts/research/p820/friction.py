"""P820 Phase 3 — friction measured from the tape instead of assumed.

P819's verdict turned on a cost figure that was never measured. The
burden identity gives the R lost per basis point of round-trip cost,
but the basis points themselves came from an assumption, and the whole
of verdict C rests on whether that assumption is right.

The vendor serves no quotes, so an effective spread cannot be read off
the book. It can still be *estimated* from trades alone, and this
module does three things that need no quote:

**Roll's estimator.** If a traded price is a true value plus a
bid-ask bounce of +/- s/2 with independent signs, then consecutive
price changes carry a negative serial covariance of exactly -s^2/4, and
so s = 2*sqrt(-cov). Every part of that comes from trade prices. It
breaks when the covariance is positive -- which happens whenever the
true value is trending inside the window, because then the bounce is
swamped by drift -- and that case is reported as unmeasurable rather
than clamped to zero, because a clamped Roll estimate is biased
downward exactly when the market is moving, which is when trades
happen.

**The stop gap.** A stop order becomes a market order at a level. The
cost is how far past the level price is when it fills. At one-second
resolution that is directly observable: find the second in which price
first crosses a level, and measure the distance from the level to
where that second ends. This is the component a spread estimate cannot
capture and the one that a stop-heavy strategy actually pays.

**Latency sensitivity.** Rather than assume a latency, the entry is
delayed by k seconds and the outcome is recomputed. The slope of R
against k is what latency costs, in the units the rest of the
programme uses.

Queue position and market impact are NOT estimated. Both are defined
over the order book, no book is served, and a proxy for them would be
a number with a name it had not earned.
"""

from __future__ import annotations

from math import sqrt

UNMEASURABLE = ("queue_position", "market_impact")


def roll_spread(prices, *, min_n: int = 60) -> dict:
    """Effective spread from the serial covariance of price changes.

    Returns the estimate in price units alongside the covariance it came
    from, so a caller can see *why* an estimate is missing rather than
    only that it is.
    """
    d = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    n = len(d) - 1
    if n < min_n:
        return {"ran": False, "why": "too few changes", "n": n}
    m = sum(d) / len(d)
    cov = sum((d[i] - m) * (d[i - 1] - m) for i in range(1, len(d))) / n
    if cov >= 0:
        # Trending window: the bounce is dominated by drift and Roll's
        # identity does not hold. Reported, not clamped.
        return {"ran": False, "why": "positive serial covariance",
                "cov": cov, "n": n}
    return {"ran": True, "spread": 2.0 * sqrt(-cov), "cov": cov, "n": n}


def stop_gap(secs, cols, start: int, end: int, level: float, side: int):
    """How far past `level` the first crossing second goes — two bounds.

    `side` is +1 for a level crossed from below (a buy stop) and -1 for
    one crossed from above.

    Without a quote or a print-by-print tape, the fill price inside the
    crossing second is not observable, so a single number here would be
    a guess dressed as a measurement. Two are returned instead and the
    truth is between them:

    * **to_close** — the distance from the level to that second's
      close. Optimistic: it assumes the fill came at the end of the
      second, after any spike had already reverted.
    * **to_extreme** — the distance to that second's high (for a buy
      stop) or low (for a sell stop). Pessimistic: it assumes the fill
      came at the worst price printed in the second.

    A strategy is only worth deploying if it survives `to_extreme`, so
    that is the figure the verdict should use and `to_close` is the
    bound that says how much of the cost is resolution rather than
    reality.
    """
    h, low, c = cols["h"], cols["l"], cols["c"]
    for i in range(start, end):
        if side > 0 and h[i] >= level:
            return {"to_close": max(0.0, c[i] - level),
                    "to_extreme": max(0.0, h[i] - level)}, i
        if side < 0 and low[i] <= level:
            return {"to_close": max(0.0, level - c[i]),
                    "to_extreme": max(0.0, level - low[i])}, i
    return None, None


def session_spread(secs, cols, start: int, end: int, *,
                   window: int = 300) -> dict:
    """Roll's estimate over consecutive windows, then the median.

    One window can fall inside a trend and return nothing; the median
    over many windows is robust to that, and the share of windows that
    failed is reported because a series where most windows trend is a
    series whose spread this method cannot measure.
    """
    c = cols["c"]
    est, tried = [], 0
    i = start
    while i + window <= end:
        tried += 1
        r = roll_spread([c[k] for k in range(i, i + window)])
        if r.get("ran"):
            est.append(r["spread"])
        i += window
    if not est:
        return {"ran": False, "windows": tried, "measured": 0}
    est.sort()
    return {"ran": True, "windows": tried, "measured": len(est),
            "measured_frac": len(est) / tried if tried else None,
            "spread": est[len(est) // 2],
            "spread_p25": est[len(est) // 4],
            "spread_p75": est[3 * len(est) // 4]}


def burden_r(price: float, stop_width: float) -> float | None:
    """R lost per basis point of round-trip cost: price / stop / 1e4."""
    if stop_width <= 0 or price <= 0:
        return None
    return price / stop_width / 1e4


def bps(cost_price: float, price: float) -> float | None:
    """A cost expressed in price units, converted to basis points."""
    return (cost_price / price) * 1e4 if price > 0 else None
