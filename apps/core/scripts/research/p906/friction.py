"""P906 Phase 4 — friction in R per trade for a micro E-mini (MES) stream.

Friction in R is a dollar cost per contract divided by the stop's dollar
width per contract, so it does not depend on position size. It depends on
the stop width, which the P905 profile pins: small winners (b 0.43-1 R),
1-3 intraday trades a day, flat by the close.

Inputs and grades
-----------------
commission + exchange + NFA, MES round turn
    $1.22  PRIMARY (Topstep TopstepX fee table, 2026)
    best $1.00 / worst $1.60 (other firms' tables, ASSUMED range)
entry half-spread
    0.3209 bp  MEASURED (P833: mean gap+half-spread 0.7546 bp minus mean
    gap 0.4337 bp). Best case: limit entry, 0.
loser exit (stop)
    0.7546 bp mean / 0.2856 median / 2.7543 p90  MEASURED (P833)
winner exit (limit target)
    best 0; base 0.3 tick of missed-fill drift ASSUMED; worst a market
    exit at the half-spread
MES price 6,500 (ASSUMED level; bp-to-dollar scales with it, and so does
a typical stop in points, so the ratio is insensitive to it).
"""

from __future__ import annotations

PRICE = 6_500.0
PT = 5.0                     # $ per MES point
TICK = 0.25 * PT             # $1.25


def bp(x):
    return x * 1e-4 * PRICE * PT


CASES = {
    "best": {"comm": 1.00, "entry": 0.0, "loser": bp(0.2856), "winner": 0.0},
    "base": {"comm": 1.22, "entry": bp(0.3209), "loser": bp(0.7546),
             "winner": 0.3 * TICK},
    "worst": {"comm": 1.60, "entry": bp(0.3209) + TICK, "loser": bp(2.7543),
              "winner": bp(0.3209)},
}
STOPS = (4, 8, 12, 20, 40)   # MES points


def friction_r(case, stop_pts, w=0.5):
    c = CASES[case]
    cost = c["comm"] + c["entry"] + (1 - w) * c["loser"] + w * c["winner"]
    return cost / (stop_pts * PT)


def table():
    out = {}
    for case in CASES:
        for s in STOPS:
            for w in (0.5, 0.7):
                out[f"{case}|stop{s}|w{w}"] = round(friction_r(case, s, w), 4)
    return out


# The scenario friction used by the stress test, R per trade, for the
# P905 profile (w 0.5-0.7, 8-12 point MES stops, 3 trades a day).
SCENARIO = {
    "best": (0.010, 0.030),          # 20-40 pt stops, limit entries
    "base": (0.040, 0.080),          # 12 pt stop, market entry, P833 exits
    "worst": (0.080, 0.140),         # 8 pt stop, p90 exits
    "catastrophic": (0.120, 0.220),  # 4-8 pt stops, worst costs
}

if __name__ == "__main__":
    for k, v in table().items():
        print(k, v)
