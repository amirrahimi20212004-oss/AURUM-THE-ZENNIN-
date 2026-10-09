"""P823 Q0 prerequisite — what execution quantities can actually be measured.

The brief names about thirty execution quantities and asks for a
simulator built on "measured distributions, not assumptions". That
instruction only means something if the line between the two is drawn
first, in public, before any number is produced.

The tape available here is ONE-SECOND OHLCV: open, high, low, close
and volume, for six instruments, 1,194 instrument-days, 11.7 million
bars. There is no order book, no quote stream, and no trade print with
an aggressor flag. That single fact decides most of the table below,
and it cannot be worked around by cleverness: a quantity defined on
the book is not recoverable from bars at any resolution.

Three grades, and the middle one is the honest one:

  MEASURABLE   computable from one-second OHLCV with no assumption
               about anything the tape does not show.
  PROXY        a bar-level quantity that correlates with the named
               book-level quantity and is reported under its own name
               with the substitution stated. A proxy is evidence about
               the proxy, never about the thing it stands in for.
  UNAVAILABLE  defined on data this programme does not have. Reported
               as unavailable, never as "no effect" -- the distinction
               P817 had to be corrected on and P819 enforced since.

QUEUE POSITION IS THE IMPORTANT ONE
-----------------------------------
Q6 asks for queue depth, queue advancement, expected wait and partial
fill probability. All four are defined on the book. None is
recoverable. Fabricating a queue model and calling its output a
measurement would be the single worst thing this milestone could do,
because every downstream number -- limit viability, maker execution,
spread reduction -- would inherit the fabrication while looking
measured.

What IS recoverable is a BRACKET. A resting limit order at a level
fills for certain if price trades decisively through that level, and
fills only if the queue ahead of it clears when price merely touches
it. So:

    optimistic (front of queue)   filled when the level is touched
    pessimistic (back of queue)   filled only when price trades
                                  through the level by a full tick

The truth is between them, and where the bracket is narrow the
conclusion holds regardless of queue position. That is a real answer
to Q5 and the only defensible one to Q6.
"""

from __future__ import annotations

MEASURABLE, PROXY, UNAVAILABLE = "MEASURABLE", "PROXY", "UNAVAILABLE"

GRADE: dict[str, tuple[str, str]] = {
    # --- entry and exit prices -------------------------------------
    "effective_spread": (
        PROXY,
        "Roll's estimator on one-second returns: s = 2*sqrt(-cov) of "
        "consecutive price changes. It recovers the effective spread "
        "only under its own assumptions (no drift, order flow "
        "serially uncorrelated); windows with positive covariance are "
        "reported unmeasurable rather than clamped to zero"),
    "market_order_fill": (
        MEASURABLE,
        "the next one-second bar's open after the decision second"),
    "stop_trigger_second": (
        MEASURABLE,
        "the first one-second bar whose high or low crosses the level"),
    "stop_overrun": (
        MEASURABLE,
        "distance from the stop level to the realised fill, in ticks "
        "and in R, at a stated latency"),
    "target_overrun": (
        MEASURABLE,
        "the same measurement on the profit side, where it is a "
        "credit rather than a cost"),
    "gap_slippage": (
        MEASURABLE,
        "the jump from one second's close to the next second's open "
        "when the level sits between them"),
    "realised_slippage": (
        MEASURABLE,
        "idealised fill at the level minus the realised fill under a "
        "stated latency; this is a difference of two prices and needs "
        "no book"),
    "latency_cost": (
        MEASURABLE,
        "re-resolve the same trade with the fill delayed by k seconds "
        "and difference the outcomes; the tape has one-second "
        "granularity so k >= 1 is honest and k = 0 is a fiction"),

    # --- limit orders ----------------------------------------------
    "limit_fill_optimistic": (
        MEASURABLE,
        "price touched the level: the front-of-queue bound"),
    "limit_fill_pessimistic": (
        MEASURABLE,
        "price traded through the level by at least one tick: the "
        "back-of-queue bound"),
    "missed_fill_cost": (
        MEASURABLE,
        "the outcome the limit order would have had, minus what it got "
        "by not being filled, which is zero; counted in the "
        "denominator rather than dropped"),

    # --- order book: none of this exists ---------------------------
    "queue_depth": (UNAVAILABLE, "defined on the book"),
    "queue_advancement": (UNAVAILABLE, "defined on the book"),
    "expected_queue_wait": (UNAVAILABLE, "defined on the book"),
    "partial_fill_probability": (
        UNAVAILABLE,
        "requires per-order fill events; bars show no order identity"),
    "iceberg_activity": (UNAVAILABLE, "requires order-level data"),
    "bid_ask_pressure": (UNAVAILABLE, "requires quotes"),
    "delta_imbalance": (
        UNAVAILABLE,
        "requires the aggressor side of each print"),
    "true_aggressor_side": (
        UNAVAILABLE,
        "requires trade-by-trade data with a buy/sell flag"),

    # --- bar-level stand-ins, named as such ------------------------
    "signed_volume_proxy": (
        PROXY,
        "volume signed by where the second closed in its own range; "
        "the tick rule applied to a bar, which is not order flow"),
    "absorption_proxy": (
        PROXY,
        "high volume in a small one-second range; consistent with "
        "absorption and also with a quiet auction at a busy time"),
    "initiative_proxy": (
        PROXY,
        "large one-second range on high volume"),
    "liquidity_vacuum": (
        MEASURABLE,
        "large one-second range on low volume; a statement about the "
        "bars themselves, which is all it claims"),
    "sweep_run": (
        MEASURABLE,
        "consecutive one-second bars extending one way with rising "
        "volume"),
    "replenishment": (
        PROXY,
        "range contraction with volume sustained after a sweep; the "
        "book refilling is the inference, not the observation"),

    # --- session-level, from the five-minute panel -----------------
    "opportunity_cost": (
        MEASURABLE,
        "the outcome of trades a rule declined, measured on the same "
        "sessions"),
    "execution_delay_cost": (
        MEASURABLE,
        "net difference between deciding at the break second and "
        "acting k seconds later"),
}

COVERAGE = {
    "instruments": ("ESF", "GCF", "NQF", "QQQ", "SIF", "SPY"),
    "instrument_days": 1194,
    "one_second_bars": 11703506,
    "span": "2025-09-22 to 2026-09-29 (QQQ and SPY from 2026-04-27)",
    "panel_instruments_without_sub_5m_tape": 22,
    "consequence":
        "execution leakage is measured on six instruments and the "
        "result is then TESTED for transfer to the wider panel, "
        "rather than assumed to hold there",
}


def summary() -> dict:
    out: dict[str, list[str]] = {MEASURABLE: [], PROXY: [], UNAVAILABLE: []}
    for name, (grade, _why) in GRADE.items():
        out[grade].append(name)
    return {
        "counts": {k: len(v) for k, v in out.items()},
        "by_grade": out,
        "total": len(GRADE),
        "queue_note":
            "every quantity Q6 asks for is UNAVAILABLE; Q5 and Q6 are "
            "answered with a front-of-queue / back-of-queue bracket "
            "instead of a fabricated queue model",
    }
