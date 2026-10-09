"""P819 Phase 1 — every auction variable the brief names, and whether it exists.

This module is written first and governs everything after it, because
the brief asks for a class of measurement this data source cannot make.
The vendor serves candles. It does not serve quotes, the national best
bid and offer, trade direction, the order book at any depth, or the
exchange opening-auction imbalance feed — each was probed and each
returns 404.

That has a specific consequence worth stating plainly rather than
working around. **Order-flow imbalance, the aggressive-to-passive
ratio, delta in any of its forms, absorption, iceberg behaviour, queue
depletion and bid-ask imbalance are all definitions over signed trades
or over the book.** Without a quote to compare a print against, a trade
cannot be classified as buyer- or seller-initiated, and every one of
those variables is undefined. They are not approximated here and then
reported as though measured; they are marked UNAVAILABLE.

What did arrive is better than P818 had: a one-second archive, so
volume and price can be resolved inside the opening range rather than
averaged over it; and an options flow feed with greeks, which makes the
dealer-hedging hypothesis testable for the first time in this
programme. Both carry short histories, recorded against each entry.

Three verdicts are used and they mean different things:

* ``MEASURED``   the variable's definition is satisfied by data in hand.
* ``PROXY``      something related is computable; the entry says what the
                 proxy actually measures and how it differs from the
                 named variable. A proxy result is never reported under
                 the name of the thing it proxies.
* ``UNAVAILABLE`` the data required does not exist here. No number is
                 produced.
"""

from __future__ import annotations

# Probed 2026-09-30. Endpoint, HTTP status, and what it means for us.
API_SURFACE = {
    "served": {
        "/candles": "OHLCV at 1s, 5s, 15s, 30s, 1m, 3m, 5m, 15m, 30m, "
                    "1h, 4h, 1d, 1w, 1mo",
        "/options/flow": "per-print options flow with full greeks, "
                         "underlying price, premium, volume; supports a "
                         "server-side min_premium filter",
        "/options/chain": "option chain snapshots with greeks",
        "/catalog": "22,966 instruments with first and last tick",
        "/reference": "an index of reference datasets and their row counts",
        "/meta": "datasets, timeframes and access rights",
    },
    "absent": {
        "/quotes, /nbbo": "no quote data, so no spread and no trade "
                          "classification",
        "/trades, /ticks, /tape": "no per-trade prints with direction",
        "/book, /depth, /level2, /orderbook": "no book at any depth",
        "/auction, /imbalance, /opening_auction": "no exchange "
                                                  "opening-auction imbalance",
    },
    "listed_but_no_reachable_data_endpoint": {
        "cot": "34,427 rows, 2015-01-06 to 2026-09-22, listed by "
               "/reference; no path found that returns the rows",
        "economic_calendar": "140,896 rows, 2015-01-01 to 2026-12-29; "
                             "same",
    },
}

# Where each archive actually starts. The gap between these and the
# five-minute panel's 2016 start is the binding constraint on this
# milestone.
COVERAGE = {
    "candles_5m": {"first": "2016-01", "last": "2026-09",
                   "sessions_per_instrument": "~2,700"},
    "candles_1s_futures": {"first": "2025-09-19", "last": "2026-09-29",
                           "sessions_per_instrument": "~250"},
    "candles_1s_etf": {"first": "2026-04-27", "last": "2026-09-29",
                       "sessions_per_instrument": "~105"},
    "options_flow": {"first": "2026-06-26", "last": "2026-09-29",
                     "sessions": "~65"},
    "options_flow_1m": {"first": "2026-01-02", "last": "2026-09-29",
                        "note": "listed by /reference; no reachable endpoint, "
                                "so the per-print feed is used instead"},
}

M, P, U = "MEASURED", "PROXY", "UNAVAILABLE"

# (name, phase, verdict, what is needed, note)
VARIABLES: list[tuple[str, str, str, str, str]] = [
    # ---------------------------------------------------------- PRE-OPEN
    ("Overnight return", "pre_open", M, "overnight bars",
     "close of the last overnight bar against the prior session close"),
    ("Overnight inventory", "pre_open", M, "overnight bars",
     "where the regular open sits inside the overnight range"),
    ("Overnight imbalance", "pre_open", P, "signed overnight volume",
     "PROXY: overnight volume signed by each bar's own direction. The "
     "named variable is an order imbalance; this is a candle-direction "
     "sum and cannot distinguish an aggressive buyer from a passive one"),
    ("Overnight trend persistence", "pre_open", M, "overnight bars",
     "lag-1 autocorrelation of overnight bar returns"),
    ("Gap magnitude", "pre_open", M, "prior close, session open", ""),
    ("Gap efficiency", "pre_open", M, "overnight bars",
     "net gap over the overnight path length"),
    ("Gap fill tendency", "pre_open", M, "prior sessions",
     "empirical prior from same-signed gaps of similar size, "
     "backward-looking only"),
    ("Prior-day profile shape", "pre_open", M, "prior session 1m bars",
     "volume-at-price profile; a volume profile, not a TPO profile, "
     "because the vendor gives volume and not time-at-price ticks"),
    ("Prior-day value migration", "pre_open", M, "two prior sessions",
     "shift in the volume-weighted value area between sessions"),
    ("Prior-day auction efficiency", "pre_open", M, "prior session bars",
     "net travel over gross travel"),
    ("Prior-day directional efficiency", "pre_open", M, "prior session bars",
     "signed version of the same"),
    ("Overnight volatility", "pre_open", M, "overnight bars", ""),
    ("Overnight volume", "pre_open", M, "overnight bars", ""),
    ("Overnight range location", "pre_open", M, "overnight bars", ""),
    # -------------------------------------------------------------- OPEN
    ("Opening auction volume", "open", U, "exchange opening cross feed",
     "the opening auction is a single cross print on the primary "
     "exchange. The vendor's first bar is consolidated trading after "
     "the cross, which is a different quantity. Not proxied"),
    ("Opening auction imbalance", "open", U, "exchange imbalance feed",
     "published pre-open by the primary exchange; absent here"),
    ("Opening drive", "open", M, "1s bars",
     "sustained directional travel from the open with little retracement"),
    ("Opening test-drive", "open", M, "1s bars",
     "a probe against the open's direction that fails, then the drive"),
    ("Opening rejection", "open", M, "1s bars",
     "excursion that returns through its origin inside the range"),
    ("Opening rotation", "open", M, "1s bars",
     "count of direction changes, normalised by the bar count"),
    ("Opening trend", "open", M, "1s bars", ""),
    ("Opening gap-and-go", "open", M, "gap plus 1s bars",
     "gap continued rather than retraced inside the range"),
    ("Opening gap-and-fade", "open", M, "gap plus 1s bars", ""),
    ("Opening range expansion rate", "open", M, "1s bars",
     "how fast the range reached its final width"),
    ("Opening delta behaviour", "open", U, "signed trades",
     "delta is the running sum of buyer-initiated minus seller-initiated "
     "volume. Without quotes no print can be classified. A tick-rule "
     "proxy is computed in Phase 2 and is reported as a tick-rule "
     "proxy, never as delta"),
    # --------------------------------------------------------- POST-OPEN
    ("First pullback behaviour", "post_open", M, "1s bars",
     "depth and duration of the first counter-move after the range"),
    ("First retest behaviour", "post_open", M, "1s bars", ""),
    ("First VWAP interaction", "post_open", M, "1s bars",
     "session VWAP from the open, which one-second bars support "
     "properly and five-minute bars do not"),
    ("First liquidity sweep", "post_open", M, "1s bars plus prior levels", ""),
    ("First value-area interaction", "post_open", M,
     "prior-session profile plus 1s bars", ""),
    # ------------------------------------------- Phase 2 microstructure
    ("Order-flow imbalance", "microstructure", U, "signed trades or quotes",
     "undefined without trade classification"),
    ("Aggressive/passive ratio", "microstructure", U, "quotes",
     "requires knowing whether a print crossed the spread"),
    ("Delta acceleration", "microstructure", U, "signed trades",
     "second derivative of a quantity that cannot be computed"),
    ("Delta exhaustion", "microstructure", U, "signed trades", ""),
    ("Volume concentration", "microstructure", M, "1s bars",
     "share of the range's volume in its busiest seconds"),
    ("Volume clustering", "microstructure", M, "1s bars",
     "autocorrelation and burstiness of one-second volume"),
    ("Absorption", "microstructure", P, "book or signed trades",
     "PROXY: high volume with small net price change over a one-second "
     "window. Real absorption is size resting at a level being consumed "
     "without the level breaking, which needs the book. The proxy "
     "cannot distinguish absorption from two-sided churn"),
    ("Iceberg behaviour", "microstructure", U, "order book",
     "a hidden-size order is invisible in candles by construction"),
    ("Queue depletion", "microstructure", U, "order book", ""),
    ("Bid-ask imbalance", "microstructure", U, "quotes", ""),
    ("VWAP interaction", "microstructure", M, "1s bars", ""),
    ("Price acceptance", "microstructure", M, "1s bars",
     "volume-at-price dwell inside the range"),
    ("Price rejection", "microstructure", M, "1s bars",
     "price levels visited with little volume and not revisited"),
]


def summary() -> dict:
    counts: dict[str, int] = {}
    for _n, _p, v, _r, _note in VARIABLES:
        counts[v] = counts.get(v, 0) + 1
    return counts


def build() -> dict:
    return {
        "milestone": "P819",
        "phase": "1 - auction inventory",
        "purpose": "catalogue every auction variable the brief names and "
                   "record, before any analysis, whether this data source "
                   "can measure it",
        "api_surface": API_SURFACE,
        "coverage": COVERAGE,
        "verdict_meanings": {
            "MEASURED": "the variable's definition is satisfied by data "
                        "in hand",
            "PROXY": "something related is computable; the entry says what "
                     "the proxy measures and how it differs. A proxy is "
                     "never reported under the name of the thing it "
                     "proxies",
            "UNAVAILABLE": "the required data does not exist here; no "
                           "number is produced",
        },
        "counts": summary(),
        "variables": [
            {"name": n, "phase": ph, "verdict": v, "requires": r,
             "note": note}
            for n, ph, v, r, note in VARIABLES
        ],
    }
