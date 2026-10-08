"""P906 Phase 2 — conduct-rule attack on the P905 profile.

The probabilities are JUDGEMENT, not measurement: no firm publishes how
often a given risk level is reviewed, denied or closed. Each number is
anchored to a quoted rule (registry.py, `conduct`) and is used only as a
stress input. They are the probability that an account trading at that
per-trade risk -- as a share of the account's maximum drawdown, with the
P905 pattern of 1-3 trades a day and immediate rebuy after a breach --
reaches and keeps its payouts through review.

Anchors
-------
FTMO     drawdown is 10% of balance, so 10/20/25/33/50% of drawdown is
         1/2/2.5/3.3/5% of balance. FTMO recommends 1-1.5% and lists
         overleveraging, one-sided bets, account rolling and "all-in" as
         forbidden; 3.3% is above the 1-Step's 3% daily limit (mechanical
         breach), 5% equals the 2-Step daily limit (all-in by definition).
FundedNext "Account Flipping: Maximum-risk activity to grow or blow
         accounts quickly" and "Account Rolling: Buying multiple
         Challenges to pass by chance rather than skill" are both named.
         The P905 sprint is both. The CFD definition of all-in is risking
         the full or near-full daily loss limit (Direct: $1,000 = 50% of
         drawdown).
Topstep  "Account Stacking: repeatedly trading aggressively, hitting the
         MLL in one account" then switching and repeating -- not
         permitted; "We retain the right to reject profit claims if abuse
         is suspected." Responsible Trading Program for multiple MLL hits
         in a day or maxing position: Consistency path only (40%), a
         $1,000 DLL, standard XFAs unavailable.
Apex     2026 product advertises "NO MAE Rule" and "NO Payout Denials";
         legacy accounts cap open loss at 30% of profit balance.
MFFU     no per-trade risk clause; coordinated identical trades across
         unconnected accounts prohibited; profits from prohibited
         practices confiscated.
"""

RISK_LEVELS = (0.10, 0.20, 0.25, 0.33, 0.50)

# P(account survives review | per-trade risk as share of drawdown)
SURVIVE = {
    "FTMO": {0.10: 0.97, 0.20: 0.85, 0.25: 0.75, 0.33: 0.45, 0.50: 0.15},
    "FundedNext": {0.10: 0.96, 0.20: 0.88, 0.25: 0.80, 0.33: 0.55, 0.50: 0.30},
    "Topstep": {0.10: 0.97, 0.20: 0.92, 0.25: 0.88, 0.33: 0.70, 0.50: 0.50},
    "Apex": {0.10: 0.98, 0.20: 0.95, 0.25: 0.93, 0.33: 0.85, 0.50: 0.75},
    "MyFundedFutures": {0.10: 0.97, 0.20: 0.93, 0.25: 0.90, 0.33: 0.80, 0.50: 0.70},
}
MECHANICAL = {
    ("FTMO 1-Step", 0.33): "breach: 3.3% risk exceeds the 3% daily limit",
    ("FTMO 1-Step", 0.50): "breach: 5% risk exceeds the 3% daily limit",
    ("FTMO 2-Step", 0.50): "one loss = the 5% daily limit (all-in)",
    ("FN Direct", 0.50): "one loss = the $1,000 DLL (FN's CFD all-in definition)",
    ("Topstep RTP", 0.50): "one loss = the RTP $1,000 DLL",
}
# Which trigger dominates at each firm for the P905 profile
TRIGGERS = {
    "FTMO": "gambling / all-in review, account rolling; reward forfeiture",
    "FundedNext": "Account Flipping and Account Rolling named; reward denial",
    "Topstep": "Account Stacking named; RTP restriction more likely than denial",
    "Apex": "no MAE rule on 2026 accounts; consistency 50% the binding gate",
    "MyFundedFutures": "no risk clause; buffer the binding gate",
}

# Firm weights for the overall estimate: the P906 shortlist's share of the
# deployable set (equal weight across the five firms).
P905_RISK = 0.33


def per_claim_deny(firm, risk, claims=2.0):
    """Turn an account-life survival probability into a per-claim denial
    probability, assuming ~2 claims per paid account (P905 median)."""
    s = SURVIVE[firm][min(RISK_LEVELS, key=lambda r: abs(r - risk))]
    return 1 - s ** (1 / claims)


def summary():
    rows = {f: {f"{int(r * 100)}%": v for r, v in d.items()}
            for f, d in SURVIVE.items()}
    p905 = {f: SURVIVE[f][P905_RISK] for f in SURVIVE}
    overall = sum(p905.values()) / len(p905)
    return {"table": rows, "p905_profile": p905, "overall_mean": overall,
            "mechanical": {f"{k[0]} @ {int(k[1] * 100)}%": v
                           for k, v in MECHANICAL.items()},
            "triggers": TRIGGERS}
