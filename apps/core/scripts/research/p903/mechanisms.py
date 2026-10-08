"""P903 — forced-flow mechanisms: inventory, filter, scores, ranking.

No measurement is made in this milestone. Every probability is a stated
judgement; the research value and the ranking are computed from them.
Citations are from the literature as recalled and are marked for
verification before any of them is relied on in a result.

Data facts (verified in this milestone against Aurum's caches):
  * ES, NQ, GC, SI futures: 5-minute 2008-2026; 1-minute WITH VOLUME
    2016-2026.
  * SPY, QQQ, IWM, DIA, TQQQ, SOXL, TLT, GLD, SLV and 7 more ETFs:
    5-minute WITH VOLUME, 2008-2026 (19 years).
  * US2000/USD and US30/USD CFDs (the RTY and YM exposures; the vendor
    serves no RTY or YM futures, P817): 2016-2026.
  * One-second tape: 09:25-12:15 ET (P831) and 11:00-16:00 ET (P833)
    for subsets, 2025-2026.
  * NOT held: options open interest or volume, LETF shares outstanding
    or AUM, closing-auction imbalance feeds, earnings calendars, fund
    flow data, VIX futures.
"""

from __future__ import annotations

# --------------------------------------------------- Deliverable 1
# id: (name, description, rationale, forced participant, assets,
#      direction, timing, evidence quality, known criticisms, key refs)
INVENTORY = {
    "A1": ("Leveraged & inverse ETF daily rebalancing",
           "A fund with leverage L must trade AUM x L(L-1) x r_day of the "
           "underlying to restore its leverage. L(L-1) is positive for "
           "every L>1 AND every L<0 (an inverse -1x fund has (-1)(-2)=2), "
           "so long and inverse funds both trade WITH the day's move",
           "Daily-reset leverage is a contractual obligation, executed "
           "regardless of price",
           "LETF sponsors and their swap counterparties",
           "US equity indices (NQ largest relative to its index), sector "
           "indices; small in gold, silver, treasuries",
           "With the day's move: buy on up days, sell on down days",
           "Concentrated into the close (MOC / last 15-30 min)",
           "MEDIUM: arithmetic is exact; price impact estimates vary",
           "Ivanov & Lenkey (2018): capital flows into/out of LETFs "
           "partly offset rebalancing, shrinking net demand; impact "
           "small relative to closing volume in large indices",
           "Cheng & Madhavan 2009; Shum et al. 2016; Ivanov & Lenkey 2018"),
    "B1": ("Dealer gamma hedging (intraday)",
           "Dealers short gamma must buy rallies and sell declines to stay "
           "delta-neutral; long gamma does the opposite",
           "Hedging is mandated by risk limits, not by a view",
           "Options market makers and dealers",
           "SPX/NDX complex -> ES, NQ, SPY, QQQ",
           "Momentum when dealers short gamma; reversal when long",
           "Continuous, cumulating into the close; intensified for 0DTE "
           "options since 2022",
           "MEDIUM-HIGH where gamma is measured from open interest; "
           "LOW where it is inferred",
           "Sign depends on dealer positioning, which is not observed "
           "without options data; estimates of net gamma rely on "
           "assumptions about who is long",
           "Baltussen, Da, Lammers & Martens 2021; Barbon & Buraschi 2021"),
    "B2": ("0DTE gamma (post-2022)",
           "Daily-expiring SPX options concentrate gamma intraday",
           "As B1, compressed into one session",
           "Dealers in 0DTE SPX options",
           "ES, SPY",
           "As B1; sign contested",
           "Intraday, strongest in the final hours",
           "LOW: young market, contested practitioner claims",
           "Several studies find 0DTE dealer positioning roughly balanced",
           "practitioner and working papers; to verify"),
    "C1": ("Dealer delta hedging: vanna and charm flows",
           "As implied vol falls or expiry approaches, dealer deltas "
           "change and must be re-hedged",
           "Mechanical re-hedging",
           "Dealers",
           "Index futures/ETFs",
           "Usually supportive after vol crushes and into expiry",
           "Days into monthly expiry",
           "LOW: mostly sell-side commentary",
           "Requires dealer position estimates; little peer review",
           "practitioner"),
    "D1": ("Volatility-control / target-vol funds",
           "Exposure is set to target_vol / realised_vol, so a rise in "
           "realised vol forces selling and a fall forces buying",
           "Mandated by fund rules",
           "Target-vol funds, variable-annuity hedging programmes",
           "Equity indices (S&P mainly)",
           "Sell after realised vol rises, buy after it falls",
           "Daily, usually at the close, spread over days by smoothing "
           "windows",
           "LOW-MEDIUM: mechanism exact, AUM estimates are sell-side",
           "AUM unobserved; flows overlap with LETF and CTA flows",
           "practitioner; volatility-managed portfolio literature"),
    "E1": ("Risk-parity rebalancing",
           "Allocation set by inverse volatility across equities and "
           "bonds; correlation shocks force cross-asset rebalancing",
           "Mandate-driven",
           "Risk-parity funds",
           "Equity index futures, bond futures",
           "Sell the asset whose risk rose",
           "Weekly to monthly",
           "LOW: AUM and rebalancing rules opaque",
           "Overlaps with vol-control; low frequency",
           "practitioner"),
    "F1": ("CTA trend-following flows",
           "Trend models add or cut exposure when standard trend signals "
           "cross thresholds",
           "Systematic rules followed regardless of price",
           "CTAs / managed futures",
           "All liquid futures",
           "With the trend at signal crossings",
           "Days around signal flips",
           "LOW for flow; HIGH for the trend premium itself",
           "Signal crossings are model-dependent; crowding claims "
           "rarely tested",
           "Moskowitz, Ooi & Pedersen 2012 (premium, not flow)"),
    "G1": ("Index reconstitution and rebalancing",
           "Index funds must trade constituents on the effective date, "
           "usually at the close",
           "Passive mandates track the index",
           "Index funds and ETFs",
           "Constituents most; index level marginally",
           "Buy additions and weight increases, sell deletions",
           "Into the effective-date close",
           "HIGH for volume; DECAYING for price",
           "Price effect largely arbitraged away (Greenwood & Sammon "
           "2022); index-level effect small",
           "Harris & Gurel 1986; Greenwood & Sammon 2022"),
    "H1": ("Quarter-end (and month-end) balanced-fund rebalancing",
           "Funds with fixed equity/bond weights sell the asset that "
           "outperformed over the period",
           "Policy-weight rebalancing",
           "Pensions, balanced funds, target-date funds",
           "Equity vs bond indices",
           "Against the period's relative winner",
           "Final days of month/quarter",
           "MEDIUM: recent academic documentation",
           "Few events a year; timing varies by fund; front-running "
           "may have moved it earlier",
           "Harvey, Mazzoleni & Melone 2025 (to verify)"),
    "H2": ("Month-end liquidity demand ('dash for cash')",
           "Institutions sell to meet month-end cash needs, then markets "
           "recover at the turn of the month",
           "Payment obligations",
           "Mutual funds, pensions",
           "Equities, and via correlation, index futures",
           "Down before month-end, up after",
           "Last days of month / first days of next",
           "MEDIUM: peer-reviewed",
           "Turn-of-month effect has been data-mined for decades",
           "Etula, Rinne, Suominen & Vaittinen 2020; Lakonishok & Smidt 1988"),
    "I1": ("Option expiration effects",
           "Pinning of prices near heavy strikes into expiry; returns "
           "and volatility differ in expiration week",
           "Hedging of expiring positions",
           "Dealers, structured-product hedgers",
           "SPX/NDX complex",
           "Pinning (mean reversion) into expiry; drift in expiry week",
           "Monthly expiry (3rd Friday), quarterly 'witching'",
           "MEDIUM for single stocks; LOW at index level",
           "Index pinning weak; calendar effects prone to mining",
           "Ni, Pearson & Poteshman 2005; Stivers & Sun 2013 (to verify)"),
    "J1": ("Index futures quarterly roll",
           "Positions roll from front to next contract in roll week",
           "Contract expiry", "Futures holders", "ES, NQ calendar spread",
           "Spread, not outright direction", "Roll week",
           "HIGH for spread flows", "No outright directional prediction",
           "market structure"),
    "J2": ("Closing-auction imbalance (MOC)",
           "Published imbalances before the close signal net passive flow",
           "Passive funds trade at the close", "Index and passive funds",
           "Cash equities", "Toward the imbalance", "15:50-16:00 ET",
           "MEDIUM", "Requires the exchange imbalance feed",
           "market structure"),
    "J3": ("VIX ETP rebalancing", "Daily rebalancing of VIX futures ETPs",
           "Contractual", "VIX ETP sponsors", "VIX futures",
           "With the VIX move", "Close", "MEDIUM",
           "VIX futures not tradeable at any registered firm",
           "practitioner"),
    "J4": ("Buyback blackout windows",
           "Corporate buybacks pause before earnings",
           "Regulatory practice", "Issuers", "Equities",
           "Less support in blackout", "Earnings season",
           "LOW", "Needs an earnings calendar; diffuse at index level",
           "practitioner"),
    "J5": ("Margin-call / forced liquidation cascades",
           "Leveraged holders forced to sell on losses",
           "Margin rules", "Leveraged investors", "All",
           "With the decline", "Unpredictable onset",
           "HIGH ex post", "No ex-ante trigger", "Brunnermeier & Pedersen 2009"),
}

# --------------------------------------------------- Deliverable 2
FILTERED = {
    "C1": "needs dealer position estimates from options data Aurum does not hold; evidence is sell-side commentary",
    "J1": "a calendar-spread flow with no outright directional prediction; futures firms forbid the overnight spread holding",
    "J2": "requires the exchange closing-imbalance feed, not held",
    "J3": "VIX futures are not tradeable at any registered firm",
    "J4": "requires a constituent earnings calendar, not held (P804)",
    "J5": "no ex-ante trigger: a forced flow that cannot be predicted is not a testable mechanism",
    "E1": "testable in principle, but weekly-to-monthly flows on two asset classes give roughly 200 events in 18 years and require overnight holding the futures firms forbid; kept in the ranking, below the cut",
}
# B2 (0DTE) is folded into B1 as a regime prediction: it has four
# years of history, too little to stand alone.
FOLDED = {"B2": "B1"}

# --------------------------------------------------- Deliverable 5
# P(edge), P(survives friction | edge), P(survives validation | edge),
# P(fits futures prop firms), P(repeat payouts | validated),
# P(testable immediately with owned data)
P = {
    "A1": (0.50, 0.60, 0.45, 0.95, 0.55, 0.95),
    "B1": (0.40, 0.55, 0.30, 0.95, 0.40, 0.80),
    "D1": (0.40, 0.60, 0.30, 0.80, 0.40, 0.90),
    "H2": (0.45, 0.70, 0.20, 0.70, 0.25, 0.95),
    "I1": (0.30, 0.70, 0.20, 0.60, 0.25, 1.00),
    "F1": (0.30, 0.60, 0.20, 0.50, 0.30, 0.90),
    "H1": (0.45, 0.75, 0.12, 0.60, 0.15, 0.90),
    "G1": (0.35, 0.50, 0.10, 0.80, 0.10, 0.85),
    "E1": (0.25, 0.70, 0.08, 0.40, 0.15, 0.70),
}
LABELS = ("edge", "friction", "validation", "prop_fit", "repeat", "immediate")


def research_value(k: str) -> float:
    """The brief's formula: P(edge) x P(validation) x P(tradeability)
    x P(capital-acquisition fit), with tradeability = P(survives
    friction) x P(fits futures prop firms) and fit = P(repeat payouts)."""
    e, f, v, pf, rep, _ = P[k]
    return e * v * (f * pf) * rep


def research_value_now(k: str) -> float:
    """The same, discounted by whether it can be tested today."""
    return research_value(k) * P[k][5]


RANKED = sorted(P, key=lambda k: -research_value(k))

if __name__ == "__main__":
    for i, k in enumerate(RANKED, 1):
        print(f"{i}. {k} {INVENTORY[k][0]:52s} RV {research_value(k):.4f}"
              f"  now {research_value_now(k):.4f}")
