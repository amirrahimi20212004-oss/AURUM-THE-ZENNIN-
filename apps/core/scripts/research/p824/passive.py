"""P824 Q3 — passive execution, and the cost P823 did not charge for it.

P823 found a resting stop-limit at the break level beats a stop-market
by +0.00579 R at the front of the queue, and loses by 0.00838 R at the
back. It then reported the question undetermined. That framing misses
the thing that actually decides it.

WHY A PASSIVE FILL IS NOT THE SAME TRADE
----------------------------------------
Consider an upside break of the opening-range high at L. Price is
below L and rising into it.

  A buy STOP at L triggers on the touch, turns into a market order,
  and fills at L plus whatever the next print is. It fills on every
  break, including the ones that run.

  A buy STOP-LIMIT at L triggers on the touch and then rests as a bid
  at L. It fills only when somebody sells to it at L. If the break is
  strong nobody sells at L -- the offers are being lifted, the bid
  never trades -- and the order misses the entire move. If the break
  is weak, sellers appear at L and the order fills.

So the passive order does not merely get a better price on the same
trade. It systematically gets a DIFFERENT AND WORSE SET of trades: the
ones where the breakout hesitated. That is adverse selection, it is
the central cost of passive execution, and P823 charged nothing for
it.

THE DECOMPOSITION THAT SEPARATES THE TWO
----------------------------------------
Let A be the aggressive rule's net over all breaks, P_f the passive
rule's net over the subset it filled, and A_f the AGGRESSIVE rule's
net over that same filled subset. Then

    P_f - A  =  (P_f - A_f)  +  (A_f - A)
                 fill saving      selection effect

The first term is the price improvement on identical trades and is
what P823 measured. The second is adverse selection: the same
aggressive rule, measured only on the trades the passive order would
have caught. It needs no order book, because it is a statement about
which SESSIONS fill, not about where an order sat in a queue.

POST-FILL DRIFT
---------------
The textbook adverse-selection measure is also reported: the drift
from the fill price over the following seconds. A passive buy that is
immediately followed by a falling market was picked off, and the size
of that drift is the per-fill cost of providing liquidity.
"""

from __future__ import annotations

DRIFT_HORIZONS_S = (1, 5, 10, 30, 60)


def fill_window(d, i_trigger: int, level: float, direction: int,
                live_s: int, index_at, first_cross):
    """When a resting order at `level` fills, if it fills at all.

    The order is placed at the trigger second and lives `live_s`
    seconds. For a long it is a bid at `level`, so it fills when price
    trades back down to `level`; the cross is therefore sought in the
    direction OPPOSITE to the break.
    """
    i_cut = index_at(d.ts, d.ts[i_trigger] + live_s, i_trigger)
    i = first_cross(d, i_trigger + 1, min(i_cut, len(d)), level,
                    direction < 0)
    return i


def post_fill_drift(d, i_fill: int, level: float, direction: int,
                    stop_px: float, index_at) -> dict:
    """Drift from the fill price, in R, signed so negative is adverse.

    A liquidity provider who is filled and then watches the market
    walk away from them has been picked off. Positive means the fill
    was followed by the move the trade wanted.
    """
    out = {}
    for h in DRIFT_HORIZONS_S:
        j = index_at(d.ts, d.ts[i_fill] + h, i_fill)
        if j >= len(d):
            out[h] = None
            continue
        out[h] = (d.c[j] - level) * direction / stop_px
    return out


def decompose(agg_all, agg_filled, pas_filled) -> dict:
    """Split passive-minus-aggressive into price and selection.

    Every argument is a mean net R: the aggressive rule over all
    breaks, the aggressive rule over the subset the passive order
    filled, and the passive rule over that same subset.
    """
    fill_saving = pas_filled - agg_filled
    selection = agg_filled - agg_all
    return {
        "aggressive_all": agg_all,
        "aggressive_on_filled": agg_filled,
        "passive_on_filled": pas_filled,
        "fill_saving": fill_saving,
        "selection_effect": selection,
        "total": pas_filled - agg_all,
        "check": abs((fill_saving + selection) - (pas_filled - agg_all)),
        "verdict":
            "adverse selection outweighs the price improvement"
            if selection < -fill_saving else
            "price improvement survives adverse selection",
    }


def opportunity_cost(agg_on_missed: float, n_missed: int,
                     n_total: int) -> dict:
    """What the passive rule gave up by not being filled.

    Counted as the aggressive rule's outcome on the sessions the
    passive order missed, weighted by how often that happened. A
    passive rule that misses only losers has a NEGATIVE opportunity
    cost, which is a benefit, and the sign is kept rather than
    assumed.
    """
    share = (n_missed / n_total) if n_total else 0.0
    return {"missed_share": share, "aggressive_on_missed": agg_on_missed,
            "opportunity_cost_r": share * agg_on_missed,
            "note": "negative means the passive rule missed trades that "
                    "would have lost money, which is a benefit"}
