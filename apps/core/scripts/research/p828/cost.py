"""P828 — costing an action grid without rigging the stop axis.

The bug this module exists to prevent
--------------------------------------
Every cost the programme has measured is quoted in R: the spread is
0.01513 R, entry slippage 0.00407 R, stop slippage 0.00122 R. R is
not a unit. It is a ratio whose denominator is the stop width, and
this milestone varies the stop width by a factor of six.

Carry those constants into a stop sweep unchanged and a six-times
wider stop pays the same cost in R as a narrow one, when in truth it
pays a sixth. The sweep would then show wide stops as free and the
"optimal stop policy" would be an artefact of the accounting.

So every cost is converted to BASIS POINTS OF PRICE first, at the
stop width it was measured on, and converted back at the stop width
actually being simulated.

    incumbent median stop width   42.61 bp of price
    entry slippage  0.00407 R  ->  0.1734 bp
    stop  slippage  0.00122 R  ->  0.0520 bp

P827 established that the panel's spread is itself a per-instrument
constant in basis points -- measured by P820 for six instruments and
set to their median, 0.3312 bp, for the other twenty-two. That is a
weakness of the data, not of this module, and it is the one cost term
that was already in the right units.

The round trip
--------------
P823 proved P822 double-counted the spread: Roll's estimator returns
the FULL bid-ask spread, so a round trip costs one spread, not two.
One half-spread in and one half-spread out, which is one spread.
"""

from __future__ import annotations

import json
from pathlib import Path

L = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
         "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")

# The stop width P823's slippage was measured at, in bp of price.
REF_STOP_BP = 42.61
ENTRY_SLIP_BP = 0.00407 * REF_STOP_BP
STOP_SLIP_BP = 0.00122 * REF_STOP_BP


def spread_bp() -> tuple[dict[str, float], float]:
    """Per-instrument spread in bp, and the default for the rest."""
    with open(L / "p820" / "friction.json") as fh:
        fr = json.load(fh)
    meas = {s: v["spread_bp"] for s, v in fr["instruments"].items()}
    default = sorted(meas.values())[len(meas) // 2]
    return meas, default


def cost_r(sb: float, entry_px: float, risk: float) -> float:
    """Round-trip cost in R for a trade with this stop width.

    sb is the instrument's spread in basis points of price. All three
    terms are basis-point quantities divided by the stop width in
    basis points, so a wider stop genuinely costs less per R -- which
    is P820's burden identity and the real reason the stop axis
    matters economically rather than only statistically.
    """
    if risk <= 0 or entry_px <= 0:
        return 0.0
    stop_bp = risk / entry_px * 1e4
    if stop_bp <= 0:
        return 0.0
    return (sb + ENTRY_SLIP_BP + STOP_SLIP_BP) / stop_bp


def slug(symbol: str) -> str:
    return symbol.replace("/", "").replace(".", "")
