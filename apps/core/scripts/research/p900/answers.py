"""P900 — Capital acquisition optimisation. The figures, as constants.

Every number is produced by `sim.py` on validated P800-P834 inputs and
stored raw in docs/evidence/p900/p900_atlas.json. The model behind the
headlines is the ADVERSE-EXCURSION model: 2,556 ES 30-minute ORB
sessions rebuilt from the tape with their measured intraday MAE, so a
winning day that dips to the floor is a breach.
"""

from __future__ import annotations

EDGE = {
    "validated": None,
    "statement": "no ORB configuration in P800-P834 has a validated "
                 "edge (P834 verdict A: +0.00140 R, t +0.36). Gross "
                 "edge is set by scenario at 0 and +/-0.0077 R, the "
                 "population's 95% interval",
}

CHOICE = {
    "firm": "FundedNext Futures Rapid Pro 50K",
    "instrument": "MES",
    "range_minutes": 30,
    "session": "09:30 ET US cash open",
    "entry": "resting stop-market at each range edge, OCO",
    "stop": "1.5 x range width from the fill",
    "target": "1.0 R",
    "exit": "15:55 ET",
    "risk_per_trade": 0.02,
    "median_contracts": 5,
    "realised_risk_mean": 0.0179,
    "trades_per_day": 1,
    "fee_budget_usd": 500,
}

SIZING = {  # share of sessions sizeable in whole MES, realised risk
    0.0025: (0.268, 0.0020), 0.005: (0.716, 0.0038),
    0.0075: (0.890, 0.0060), 0.01: (0.960, 0.0082),
    0.015: (0.991, 0.0129), 0.02: (0.996, 0.0179),
    0.025: (0.997, 0.0229), 0.03: (0.998, 0.0279),
}

WINNER_MAE = {"median_r": 0.31, "share_at_0_33r": 0.464,
              "share_at_0_5r": 0.236, "trades": 2556,
              "exit_mix": {"target": 0.300, "stop": 0.285,
                           "close": 0.415}}

PART2_PER_ATTEMPT = {  # edge 0, no consistency cap
    # risk: (pass eval, first payout, eval breach, funded breach)
    0.0025: (0.138, 0.102, 0.609, 0.013),
    0.005: (0.131, 0.108, 0.869, 0.023),
    0.0075: (0.190, 0.150, 0.810, 0.040),
    0.01: (0.199, 0.159, 0.801, 0.040),
}
PART2_ONE_ACCOUNT_90D = {  # (low, central, high edge)
    0.0025: (0.000, 0.000, 0.000), 0.005: (0.001, 0.001, 0.001),
    0.0075: (0.038, 0.043, 0.048), 0.01: (0.106, 0.119, 0.133),
}
DAILY_DD_VIOLATION = 0.0

PART3_RISK_90D_500 = {  # edge 0: (no cap, 50% cap, 40% cap)
    0.0075: (0.048, 0.027, 0.020), 0.01: (0.176, 0.095, 0.082),
    0.015: (0.497, 0.282, 0.230), 0.02: (0.639, 0.374, 0.306),
    0.025: (0.660, 0.366, 0.314), 0.03: (0.617, 0.314, 0.265),
}
RULES_AT_2PCT = {  # (no cap, 40% cap)
    "constant": (0.632, 0.300), "ratchet_70": (0.637, 0.237),
    "weekly_stop_2r": (0.630, 0.300), "monthly_stop_4r": (0.632, 0.300),
    "abandon_at_floor": (0.423, 0.152),
}
STACKING_2PCT = {  # (N, stagger days): (P no cap, P 40% cap, mean fees)
    (1, 0): (0.703, 0.326, 372), (3, 0): (0.703, 0.326, 1115),
    (5, 0): (0.703, 0.326, 1859), (10, 0): (0.703, 0.326, 3718),
    (3, 5): (0.720, 0.341, 1077), (5, 5): (0.732, 0.349, 1720),
    (10, 5): (0.753, 0.367, 2959),
}
FTMO_90D_AT_1PCT = {"US500/30": 0.002, "US2000/60": 0.000}

HEADLINE = {
    "p_first_payout_90d": {"no_cap": 0.639, "cap_50": 0.374,
                           "cap_40": 0.306},
    "edge_band": 0.02,
    "median_day": 25,
    "mean_fees": 319,
    "biggest_unknown": "FundedNext's funded-account consistency "
                       "percentage, not located in P800",
}

UNRESOLVED = (
    "funded-account consistency cap at FundedNext Rapid Pro",
    "gross edge: zero is the central case, +/-0.0077 R the band",
    "micro commission, assumed $1.00 round turn (0.0054 R at median)",
    "max position size at FundedNext 50K (2% needs 5-7 MES)",
    "firm rules last retrieved 2026-09-24",
    "evaluation-to-funded activation delay, modelled as zero",
)
