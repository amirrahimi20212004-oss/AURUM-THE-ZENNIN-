"""P902 — the strategy universe, the prop-firm filter and the scores.

Kakushadze & Serur's "151 Trading Strategies" (2018) is read as a
catalogue of MECHANISMS, not of validated edges. Every score below is a
judgement, stated as one, made against declared criteria; the overall
score and the ranking are then computed mechanically from declared
weights so that no family is placed by hand.

Venue facts used throughout, all from P800's registry (2026-09-24):
  * the six CME futures prop firms (Topstep, Apex, MFFU, FundedNext
    Rapid/Flex, Tradeify) all FORBID overnight positions;
  * FTMO, the only CFD firm registered, ALLOWS overnight holding;
  * no registered firm trades options, single-stock futures, VIX
    futures, rates futures or ETFs (P816).
Data facts, from P817/P831/P834: Aurum holds intraday tape for ES, NQ,
GC, SI futures (5-minute from 2008, 1-minute from 2016), 15+ US ETFs
(5-minute from 2008), and CFDs on indices, 11 FX pairs, metals, energy
and agriculture (from 2016). No single-stock cross-section, no
fundamentals, no options, no futures curves (back months), no rates,
no earnings calendar.
"""

from __future__ import annotations

# ------------------------------------------------------------ Phase 1
# name: (class, mechanism, rationale, holding, data, exec complexity,
#        friction sensitivity)
INVENTORY = {
    "Equity price momentum": ("Equities", "buy past 12-1m winners, sell losers (cross-section)", "under-reaction to news; herding", "1-12 months", "single-stock daily prices, ~1000 names", "medium", "medium"),
    "Earnings momentum (PEAD)": ("Equities", "trade drift after earnings surprises", "slow incorporation of earnings news", "1-3 months", "earnings dates, estimates, actuals", "medium", "medium"),
    "Residual momentum": ("Equities", "momentum on factor-model residuals", "removes factor crashes from momentum", "1-12 months", "stock returns + factor returns", "high", "medium"),
    "Equity value": ("Equities", "long cheap, short expensive on B/M, E/P", "distress risk premium or mispricing", "6-60 months", "fundamentals, prices", "medium", "low"),
    "Low volatility": ("Equities", "long low-beta/low-vol, short high (BAB)", "leverage constraints push demand to high-beta", "monthly", "stock returns; leverage", "medium", "low"),
    "Equity mean reversion": ("Equities", "fade 1-day to 1-week moves", "paid liquidity provision", "1-5 days", "daily or intraday prices", "low", "high"),
    "Pairs trading": ("Equities", "trade spread between cointegrated pair", "temporary relative mispricing", "days-weeks", "paired price series", "medium", "high"),
    "Statistical arbitrage": ("Equities", "residual reversal across many names", "liquidity provision at scale", "hours-days", "large cross-section, factor model", "high", "very high"),
    "Market making": ("Equities", "quote both sides, earn spread", "compensation for inventory risk", "seconds-minutes", "order book, rebates, colocation", "very high", "extreme"),
    "Moving average systems": ("Equities", "long above MA, short/flat below", "trend persistence", "weeks-months", "daily prices", "low", "low"),
    "Support & resistance": ("Equities", "trade reactions at prior highs/lows/round numbers", "clustered resting orders", "hours-days", "intraday prices", "low", "high"),
    "Channel breakouts": ("Equities", "Donchian N-day high/low breakout", "trend persistence", "weeks-months", "daily prices", "low", "low"),
    "Multifactor models": ("Equities", "combine value, momentum, quality, low-vol", "diversified premia", "monthly", "fundamentals, broad cross-section", "high", "medium"),
    "Sector rotation": ("ETF", "hold top-momentum sector ETFs", "sector momentum", "monthly", "sector ETF prices", "low", "low"),
    "Dual momentum": ("ETF", "absolute + relative momentum across asset classes", "TS + XS momentum", "monthly", "ETF/index prices", "low", "low"),
    "Relative strength rotation": ("ETF", "rotate into strongest of N ETFs", "XS momentum", "monthly", "ETF prices", "low", "low"),
    "ETF mean reversion": ("ETF", "buy short-term oversold index ETF", "liquidity provision", "1-5 days", "daily ETF prices", "low", "high"),
    "Leveraged ETF systems": ("ETF", "trade LETF decay or rebalancing flow", "LETFs must rebalance with the day's move at the close", "intraday-days", "intraday index + LETF AUM", "medium", "medium"),
    "FX carry": ("FX", "long high-rate, short low-rate currencies", "crash-risk premium; UIP failure", "monthly", "FX spot + interest rates/swap points", "low", "medium (swaps)"),
    "Dollar carry": ("FX", "long/short USD vs basket by average rate differential", "US-specific risk premium", "monthly", "FX + rates", "low", "medium"),
    "FX momentum": ("FX", "XS momentum across currencies", "under-reaction", "monthly", "FX spot", "low", "medium"),
    "FX trend following": ("FX", "TS trend per pair", "persistent macro flows", "weeks-months", "FX daily", "low", "low"),
    "FX momentum + carry": ("FX", "combine both signals", "low correlation between them", "monthly", "FX + rates", "medium", "medium"),
    "Triangular arbitrage": ("FX", "exploit cross-rate inconsistencies", "momentary mispricing", "milliseconds", "tick data, direct feeds", "very high", "extreme"),
    "Futures trend following": ("Futures", "diversified TS momentum across futures", "under/over-reaction; hedging demand; crisis convexity", "weeks-months", "daily futures across classes", "medium", "low"),
    "Calendar spreads": ("Futures", "trade near vs far contract of same future", "term-structure risk premia", "weeks", "full futures curves", "medium", "medium"),
    "Futures mean reversion": ("Futures", "fade short-horizon moves in index futures", "liquidity provision; overreaction", "intraday-days", "intraday futures", "low", "high"),
    "Cross-hedging": ("Futures", "hedge exposure with correlated contract", "risk management, not alpha", "n/a", "n/a", "n/a", "n/a"),
    "Roll yield": ("Commodity", "long backwardated, short contango", "convenience yield / storage", "monthly", "futures curves", "medium", "medium"),
    "Hedging pressure": ("Commodity", "trade against hedger net positions (COT)", "hedgers pay speculators for insurance", "weeks-months", "CFTC COT (public, weekly)", "medium", "low"),
    "Commodity carry": ("Commodity", "long high-carry, short low-carry", "basis premium", "monthly", "futures curves", "medium", "medium"),
    "Commodity value": ("Commodity", "5-year reversal in commodity prices", "long-horizon mean reversion", "months-years", "long daily history", "low", "low"),
    "Commodity momentum": ("Commodity", "TS/XS momentum in commodities", "under-reaction; inventory shocks", "monthly", "commodity prices", "low", "low"),
    "Variance risk premium": ("Volatility", "sell implied vs realised volatility", "insurance premium", "monthly", "options or VIX futures", "high", "high"),
    "Volatility carry": ("Volatility", "short front VIX futures in contango", "roll-down of vol term structure", "monthly", "VIX futures curve", "medium", "medium"),
    "Volatility arbitrage": ("Volatility", "trade implied vs forecast vol, delta-hedged", "mispriced options", "days-weeks", "options chains", "very high", "high"),
    "Interest rate differentials": ("Macro", "position on rate spreads", "carry", "monthly", "rates", "medium", "medium"),
    "Macro momentum": ("Macro", "trade trends in macro fundamentals", "slow price reaction to fundamentals", "monthly", "macro releases (vault)", "high", "low"),
    "Relative value (macro)": ("Macro", "curve/cross-country rate RV", "temporary dislocations", "weeks", "rates curves", "high", "medium"),
    "Macro factor models": ("Macro", "multi-factor macro asset allocation", "diversified premia", "monthly", "broad macro data", "high", "low"),
    "Crypto momentum": ("Crypto", "XS/TS momentum in coins", "retail herding", "days-weeks", "coin prices", "low", "high"),
    "Crypto trend following": ("Crypto", "TS trend on BTC/ETH", "retail herding, flows", "days-weeks", "coin prices", "low", "high"),
    "Crypto relative value": ("Crypto", "BTC/ETH spread", "temporary mispricing", "days", "coin prices", "medium", "high"),
    "Crypto cross-sectional ranking": ("Crypto", "rank many coins on factors", "small-cap inefficiency", "weekly", "100+ coin universe", "medium", "very high"),
    "KNN": ("ML", "nearest-neighbour return forecast", "none of its own", "any", "features", "medium", "depends"),
    "Naive Bayes": ("ML", "probabilistic classifier", "none of its own", "any", "features", "medium", "depends"),
    "Neural networks": ("ML", "nonlinear forecast", "none of its own", "any", "features, lots of data", "high", "depends"),
    "Predictive classification models": ("ML", "up/down classifier", "none of its own", "any", "features", "medium", "depends"),
}

# ------------------------------------------------------------ Phase 2
FILTERED = {
    "Equity price momentum": "no single-stock cross-section at any registered prop firm and none in Aurum's data; the index-level version survives as dual momentum / RS rotation",
    "Earnings momentum (PEAD)": "needs an earnings calendar and estimates; P804 established Aurum holds none; single stocks",
    "Residual momentum": "single-stock cross-section and a factor model; not tradeable at prop",
    "Equity value": "single-stock fundamentals; the index-level form is too slow for any 90-day objective",
    "Statistical arbitrage": "needs a large cross-section and sub-bp costs; prop CFD/futures universes are a few dozen instruments",
    "Market making": "institutional only: exchange rebates, colocation, queue priority; prop firms prohibit it",
    "Triangular arbitrage": "latency arbitrage, institutional only, and prohibited by prop firms' trading rules",
    "Calendar spreads": "no futures curves in Aurum's data; futures firms forbid the overnight holding spreads need",
    "Cross-hedging": "a hedging technique, not a return source",
    "Roll yield": "requires futures curves; CFD wrappers net roll into financing",
    "Commodity carry": "requires futures curves; same reason",
    "Variance risk premium": "options- or VIX-futures-dependent; neither tradeable at any registered firm",
    "Volatility carry": "VIX futures, not at any registered firm",
    "Volatility arbitrage": "options-dependent",
    "Interest rate differentials": "merged into FX carry: the only tradeable form at prop is currency carry",
    "Relative value (macro)": "rates curves: no rates instruments at any registered firm or in Aurum's data (P817)",
    "Crypto cross-sectional ranking": "needs 100+ coins; prop crypto CFD lists are a handful",
    "Sector rotation": "ETF-only: no registered firm trades ETFs; retail-only and monthly",
    "ETF mean reversion": "ETF-only; its prop-tradeable form is index futures/CFD mean reversion, kept separately",
    "KNN": "a method, not a mechanism; P827-P829 showed method searches on Aurum's data add multiplicity, not edge",
    "Naive Bayes": "a method, not a mechanism",
    "Neural networks": "a method, not a mechanism",
    "Predictive classification models": "a method, not a mechanism",
}

# Survivors, some restated in their prop-tradeable form.
RESTATED = {
    "Leveraged ETF systems": "LETF/dealer-gamma rebalancing flow traded in index FUTURES: end-of-day intraday momentum on ES/NQ",
    "Low volatility": "volatility-managed exposure overlay at asset level (scale position by inverse recent volatility)",
    "Multifactor models": "cross-asset value + momentum + carry on FTMO CFDs",
    "Equity mean reversion": "index-level short-term reversal (daily) on index CFDs",
    "Futures mean reversion": "intraday reversal in index futures (overnight-gap and extreme-move fades)",
    "Pairs trading": "intraday/daily spread trading on related index futures/CFDs (ES/NQ, GC/SI)",
    "Moving average systems": "MA trend filter on index, FX and commodity CFDs",
    "Channel breakouts": "multi-day Donchian breakouts on CFDs",
    "Support & resistance": "FX/index reactions at round numbers and prior extremes",
    "Dual momentum": "equity index vs gold vs cash (FX) on FTMO",
    "Relative strength rotation": "rotation across global index CFDs",
    "Futures trend following": "diversified time-series momentum on the FTMO CFD universe",
}

# ------------------------------------------------------------ Phase 3
# who pays, why it exists, why it persists, why not competed away,
# most likely failure mode
MECHANISM = {
    "Leveraged ETF systems": ("LETF sponsors and short-gamma dealers, forced to buy into up-days and sell into down-days near the close", "rebalancing to a fixed daily leverage and delta-hedging negative gamma are mechanical and pro-cyclical", "it is a by-product of products and hedging books whose owners are not optimising against it", "the flow is known and timed, but capacity is limited and it is uncomfortable to front-run on volatile days", "flow sign flips when dealers are long gamma; edge concentrated in high-volatility days and may have decayed post-publication (2018)"),
    "Futures trend following": ("hedgers and slow-moving institutional rebalancers who trade against trends; investors who pay for crisis convexity", "under-reaction to information, then herding; hedging demand", "behavioural and institutional; documented across a century and 67 markets", "it is a well-known, capacity-heavy premium with long, painful drawdowns that clear out competitors", "multi-year flat periods (2010s); whipsaw in range-bound markets; small CFD universe limits diversification"),
    "FX trend following": ("central banks and corporate hedgers with non-profit motives", "policy-driven persistent flows", "non-profit-maximising participants persist", "low Sharpe deters capital", "regime-dependent; long dead periods"),
    "FX momentum": ("same as FX trend", "under-reaction across currencies", "documented in long samples", "crash risk", "momentum crashes; 11-pair universe is thin for a cross-section"),
    "FX carry": ("borrowers of low-rate currency vs funding-constrained arbitrageurs", "UIP fails; compensation for crash risk", "a risk premium, not an inefficiency", "it is compensation for crash risk, so it should persist", "crash days (2008), and CFD swap markups that consume most of the rate differential"),
    "Dollar carry": ("same as carry, US-specific", "dollar risk premium conditional on average rate differential", "risk premium", "few instruments, slow", "few independent observations; regime changes in Fed policy"),
    "FX momentum + carry": ("combination of the above", "two low-correlated premia", "as above", "as above", "complexity and swap cost; crash correlation in crises"),
    "Commodity momentum": ("producers' hedgers and index rebalancers", "inventory shocks propagate slowly", "documented in long samples", "capacity-limited in small markets", "few commodities at FTMO; CFD financing"),
    "Hedging pressure": ("commercial hedgers paying for insurance", "Keynesian normal backwardation", "hedgers are not profit maximisers on the hedge", "weekly, public data; slow", "COT reported with a 3-day lag; sparse signals on a few CFDs"),
    "Commodity value": ("long-horizon over-extrapolators", "mean reversion over 5 years", "behavioural", "too slow for most", "far too slow for prop windows"),
    "Equity mean reversion": ("liquidity demanders after shocks", "short-term overreaction, compensation for liquidity provision", "liquidity demand recurs", "HFT and market makers have compressed it", "decay; loses heavily in trending crashes"),
    "Futures mean reversion": ("overnight liquidity demanders", "gaps overshoot when liquidity is thin", "as above", "heavily competed in index futures", "trend days; P834 found ORB breaks lose on whipsaw days, which is the mirror"),
    "Pairs trading": ("temporary relative liquidity demand", "cointegration between related contracts", "structural links (index overlap, metal substitution)", "simple and crowded", "regime breaks in the relationship; two legs double friction"),
    "Moving average systems": ("as trend following", "trend persistence", "as trend", "as trend", "the same edge as TSMOM, cruder; parameter mining risk"),
    "Channel breakouts": ("as trend following", "trend persistence", "as trend", "as trend", "same; breakout look-ahead on bar data (P834's lesson)"),
    "Support & resistance": ("traders with resting orders at salient levels", "order clustering at round numbers and prior extremes", "behavioural focal points", "small, short-lived", "tiny effect relative to friction; hard to define without mining"),
    "Dual momentum": ("as momentum", "TS + XS momentum at asset-class level", "as momentum", "simple, widely known", "very few rebalances; whipsaw"),
    "Relative strength rotation": ("as momentum", "XS momentum across country indices", "as momentum", "known", "few rebalances, few markets"),
    "Macro momentum": ("investors slow to price fundamental trends", "prices lag fundamentals", "documented post-2000 in index/FX/bond markets", "requires macro data engineering", "release-revision leakage; slow"),
    "Macro factor models": ("diversified premia", "as components", "as components", "complex", "overfitting; complexity"),
    "Crypto momentum": ("retail flows", "herding, attention", "young market", "capital is entering fast", "regime and venue risk; CFD costs; short history"),
    "Crypto trend following": ("retail flows", "herding", "young market", "as above", "as above; firm limits on crypto leverage"),
    "Crypto relative value": ("liquidity demand", "BTC/ETH linkage", "weak", "crowded", "relationship breaks"),
    "Low volatility": ("investors who chase volatility; leverage-constrained", "volatility clusters and is forecastable while returns are not", "volatility forecastability is structural", "it is a risk transform, not an inefficiency", "it is an overlay, not a return source: improves Sharpe of a book only if the book has one"),
    "Multifactor models": ("several premia payers", "value, momentum and carry are weakly correlated", "as components", "complexity", "complexity, data, CFD universe too small to diversify"),
}

# ------------------------------------------------------------ Phase 4
# Scores 0-10: evidence, plausibility, robustness, friction tolerance,
# simplicity, transferability, prop compatibility, capital-acquisition
# potential. Judgements; the anchors are in the evidence document.
SCORES = {
    "Leveraged ETF systems": (6, 8, 5, 6, 8, 6, 9, 7),
    "Futures trend following": (9, 7, 6, 7, 7, 8, 5, 5),
    "FX trend following": (7, 6, 5, 7, 8, 6, 6, 4),
    "FX momentum": (6, 6, 4, 6, 6, 5, 6, 4),
    "FX carry": (8, 8, 5, 3, 7, 6, 5, 3),
    "Dollar carry": (6, 7, 5, 5, 6, 4, 5, 3),
    "FX momentum + carry": (7, 7, 6, 4, 6, 6, 5, 4),
    "Commodity momentum": (7, 6, 5, 6, 7, 6, 5, 4),
    "Hedging pressure": (5, 7, 4, 6, 5, 4, 4, 3),
    "Commodity value": (4, 5, 4, 7, 6, 5, 4, 2),
    "Equity mean reversion": (5, 5, 4, 5, 8, 5, 7, 6),
    "Futures mean reversion": (4, 5, 3, 4, 7, 5, 8, 6),
    "Pairs trading": (5, 5, 3, 4, 6, 4, 6, 4),
    "Moving average systems": (6, 5, 5, 7, 9, 7, 6, 4),
    "Channel breakouts": (6, 5, 5, 7, 9, 7, 5, 4),
    "Support & resistance": (4, 5, 3, 4, 6, 4, 7, 4),
    "Dual momentum": (6, 6, 5, 7, 9, 6, 5, 3),
    "Relative strength rotation": (5, 5, 4, 7, 8, 5, 5, 3),
    "Macro momentum": (5, 7, 5, 7, 4, 5, 5, 3),
    "Macro factor models": (4, 6, 4, 6, 3, 4, 4, 2),
    "Crypto momentum": (4, 5, 3, 3, 6, 3, 4, 3),
    "Crypto trend following": (5, 5, 3, 3, 7, 4, 4, 4),
    "Crypto relative value": (3, 4, 3, 3, 6, 3, 4, 3),
    "Low volatility": (6, 6, 5, 6, 8, 7, 7, 5),
    "Multifactor models": (7, 7, 6, 5, 3, 6, 4, 4),
}
CRITERIA = ("evidence", "plausibility", "robustness", "friction",
            "simplicity", "transferability", "prop", "capital")
WEIGHTS = (0.20, 0.15, 0.15, 0.10, 0.10, 0.10, 0.10, 0.10)


def overall(name: str) -> float:
    return 10 * sum(w * s for w, s in zip(WEIGHTS, SCORES[name],
                                          strict=True))


RANKED = sorted(SCORES, key=lambda n: (-overall(n), n))
TOP20 = RANKED[:20]

# Families that test the SAME economic hypothesis are one research
# direction: testing trend persistence five times under five names is
# the multiplicity inflation P834 measured (a pipeline that "transfers"
# 23% of the time on pure noise). A group is represented in Tier 1 by
# its highest-scoring member, and its other members become variants
# inside that direction's single pre-registered family. A combination
# of two groups (multifactor) is not a distinct direction.
GROUP = {
    "Futures trend following": "trend", "FX trend following": "trend",
    "Moving average systems": "trend", "Channel breakouts": "trend",
    "Commodity momentum": "trend", "Dual momentum": "trend",
    "Relative strength rotation": "trend", "FX momentum": "trend",
    "Crypto trend following": "trend", "Crypto momentum": "trend",
    "Macro momentum": "macro momentum",
    "Leveraged ETF systems": "rebalancing flow",
    "Low volatility": "volatility management",
    "FX carry": "carry", "Dollar carry": "carry",
    "FX momentum + carry": "carry",
    "Multifactor models": "combination", "Macro factor models": "combination",
    "Equity mean reversion": "short-term reversal",
    "Futures mean reversion": "short-term reversal",
    "Pairs trading": "relative value", "Crypto relative value": "relative value",
    "Hedging pressure": "hedging pressure",
    "Commodity value": "long-horizon value",
    "Support & resistance": "order clustering",
}


def _tiers():
    t1, seen = [], set()
    for n in TOP20:
        g = GROUP[n]
        if g in seen or g == "combination":
            continue
        seen.add(g)
        t1.append(n)
        if len(t1) == 5:
            break
    rest = [n for n in TOP20 if n not in t1]
    return t1, rest[:10], rest[10:] + RANKED[20:]


TIER1, TIER2, TIER3 = _tiers()


def validation_years(sharpe: float, t_needed: float) -> float:
    """Years of data for a strategy with annual Sharpe S to reach t."""
    return (t_needed / sharpe) ** 2


if __name__ == "__main__":
    for i, n in enumerate(RANKED, 1):
        print(f"{i:2d}. {overall(n):5.1f}  {n}")
