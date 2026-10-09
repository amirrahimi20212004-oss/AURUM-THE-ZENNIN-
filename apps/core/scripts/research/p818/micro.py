"""P818 Phase 4 — microstructure, measured inside the opening range only.

Eleven variables, every one computed from the opening range and the
sessions before it. That boundary is not a stylistic choice: for an
opening range of length L with an entry allowed any time up to the
cutoff, the only bars guaranteed to precede every possible entry are
the ones inside the range itself. P815 established this and P812 was
caught by the opposite assumption, so the rule here is mechanical —
these functions are handed `nb` bars and cannot see bar `nb`.

The question the phase exists to answer is whether opening-range
profitability is fundamentally a microstructure phenomenon: whether how
the auction *behaved* in its first minutes says more about the trade
than where the range's edges happen to sit.
"""

from __future__ import annotations


def features(s, nb: int, hist: dict) -> dict:
    """Eleven microstructure variables for one session's opening range.

    `hist` carries the rolling priors this session is judged against —
    all of them built from strictly earlier sessions by the caller.
    """
    o, h, low, c, v = s.o, s.h, s.l, s.c, s.v
    or_open, or_close = o[0], c[nb - 1]
    or_high = max(h[i] for i in range(nb))
    or_low = min(low[i] for i in range(nb))
    rng = or_high - or_low
    vol = sum(v[i] for i in range(nb))
    body = or_close - or_open

    # 1. Relative volume: this opening range against its own recent past.
    med_v = hist.get("median_or_volume")
    rel_volume = vol / med_v if med_v else None

    # 2. Opening volume shock: the very first bar, which is where an
    #    imbalance shows up before the range has had time to form.
    mean_v0 = hist.get("mean_first_bar_volume")
    volume_shock = v[0] / mean_v0 if mean_v0 else None

    # 3. Participation: how much of a normal whole day traded in the open.
    prev_day_v = hist.get("prev_session_volume")
    participation = vol / prev_day_v if prev_day_v else None

    # 4. Auction efficiency: of the range the auction built, how much
    #    was net travel rather than churn.
    auction_efficiency = abs(body) / rng if rng > 0 else None

    # 5. Price-discovery efficiency: net travel over gross travel. A
    #    value near one is a directional discovery; near zero is a
    #    two-sided auction that went nowhere.
    path = sum(abs(c[i] - c[i - 1]) for i in range(1, nb))
    path += abs(c[0] - o[0])
    discovery_efficiency = abs(or_close - or_open) / path if path > 0 else None

    # 6. Opening aggression: the same quantity, signed. Direction is
    #    information the unsigned version throws away.
    aggression = body / rng if rng > 0 else None

    # 7. Range efficiency: is this open unusually wide for this
    #    instrument, measured against its own recent true range.
    atr = hist.get("atr14")
    range_efficiency = rng / atr if atr else None

    # 8. Close location value, the classic: where in its own range the
    #    opening auction finished.
    clv = (or_close - or_low) / rng if rng > 0 else None

    # 9. Wick asymmetry on the opening range treated as one candle.
    #    Positive means rejection from above.
    if rng > 0:
        upper = or_high - max(or_open, or_close)
        lower = min(or_open, or_close) - or_low
        wick_asymmetry = (upper - lower) / rng
    else:
        wick_asymmetry = None

    # 10. Rotation factor: how many times the auction changed its mind.
    #     Normalised by the most changes the bar count allows.
    turns = 0
    if nb >= 3:
        prev = c[1] - c[0]
        for i in range(2, nb):
            d = c[i] - c[i - 1]
            if d * prev < 0:
                turns += 1
            if d != 0:
                prev = d
    rotation = turns / (nb - 2) if nb >= 3 else None

    # 11. Opening imbalance proxy: volume signed by each bar's own
    #     direction. Real order-flow imbalance needs a book; this is
    #     the closest a candle can come, and it is named a proxy
    #     because it is one.
    tv = sum(v[i] for i in range(nb))
    if tv > 0:
        imb = sum(v[i] * (1 if c[i] > o[i] else (-1 if c[i] < o[i] else 0))
                  for i in range(nb)) / tv
    else:
        imb = None

    return {
        "mic_rel_volume": rel_volume,
        "mic_volume_shock": volume_shock,
        "mic_participation": participation,
        "mic_auction_efficiency": auction_efficiency,
        "mic_discovery_efficiency": discovery_efficiency,
        "mic_aggression": aggression,
        "mic_range_efficiency": range_efficiency,
        "mic_clv": clv,
        "mic_wick_asymmetry": wick_asymmetry,
        "mic_rotation": rotation,
        "mic_imbalance": imb,
    }


NAMES = ("mic_rel_volume", "mic_volume_shock", "mic_participation",
         "mic_auction_efficiency", "mic_discovery_efficiency",
         "mic_aggression", "mic_range_efficiency", "mic_clv",
         "mic_wick_asymmetry", "mic_rotation", "mic_imbalance")
