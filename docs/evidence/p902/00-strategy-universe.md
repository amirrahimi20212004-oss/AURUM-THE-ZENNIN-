# P902 — Strategy Universe Expansion (Capital Acquisition Edition)

**Question.** Which strategy families from *151 Trading Strategies*
(Kakushadze & Serur, 2018), read as a catalogue of mechanisms, are most
likely to become a genuine funded-account payout engine?

**Answer, in one line.** Research **the end-of-day intraday momentum
created by leveraged-ETF and dealer-gamma rebalancing, traded in ES/NQ
futures** next. It is not the family with the strongest literature;
that is diversified trend following. It is the only family that has all
of the following at once:

- a mechanical, identifiable payer;
- a daily trade that fits the cheap intraday-only futures firms;
- data Aurum already owns;
- enough history to pass a P834-grade test if the published effect
  size is even half real.

Trend following ranks first on the mechanical score and is the right
*second* direction. It can only be traded at FTMO, it reaches a first
payout slowly, and Aurum's CFD data is too short to validate it without
acquiring longer history first.

No backtest was run. Nothing was optimised. Every score is a declared
judgement against declared criteria. The overall score, the ranking and
the tiers are computed by `apps/core/scripts/research/p902/universe.py`.
The two quantitative inputs are modelled rather than searched:

- `engine.py`: what Sharpe buys in first payouts and repeat payouts;
- validation power: years of data needed per Sharpe.

---

## Two facts that organise everything

### 1. The venue splits the universe in two

From P800's firm registry (retrieved 2026-09-24):

| Venue | Overnight holding | Instruments | Who can use it |
|---|---|---|---|
| Topstep, Apex, MFFU, FundedNext Rapid/Flex, Tradeify | **forbidden** | CME futures | **intraday-only** families |
| FTMO | allowed | FX, index, metal, energy CFDs (crypto and stock CFDs not verified in the registry) | multi-day families |
| Retail brokerage | allowed | ETFs, stocks, futures | anything, but **no external capital** |

**Every multi-day family — trend, carry, momentum, value, rotation —
can be funded only through FTMO-style CFD accounts.** Every
intraday family can use the cheaper futures firms, where P900/P901 built
the playbook.

### 2. Edge buys repeat payouts, not the first one

P901 measured that P(first payout) moves only 0.024 per 0.01 R of
expectancy; restarts and risk sizing dominate. `engine.py` extends that
to a held, multi-day book on FTMO's geometry (Student-t daily P&L,
net Sharpe S, 20,000 paths per cell):

| Daily vol | Sharpe | P(first payout in 90 days) | Funded payouts per year (% of size) | Funded account alive after 1 year |
|---|---|---|---|---|
| 0.75% | 0.0 | 0.003 | 5.7% | 0.403 |
| 0.75% | 0.5 | 0.005 | 8.4% | 0.554 |
| 0.75% | 1.0 | 0.008 | 11.6% | 0.676 |
| 0.75% | 2.0 | 0.028 | 19.3% | 0.836 |
| 1.00% | 0.0 | 0.015 | 6.9% | 0.203 |
| 1.00% | 0.5 | 0.027 | 10.1% | 0.319 |
| 1.00% | 1.0 | 0.047 | 13.8% | 0.434 |
| 1.00% | 2.0 | 0.117 | 23.4% | 0.623 |
| 1.50% | 0.0 | 0.072 | 7.4% | 0.035 |
| 1.50% | 0.5 | 0.113 | 10.4% | 0.066 |
| 1.50% | 1.0 | 0.163 | 14.2% | 0.109 |
| 1.50% | 2.0 | 0.304 | 24.2% | 0.210 |

Two readings:

* **First payout.** On FTMO's two-phase 10% + 5% path, a held book
  rarely pays inside 90 days. At 1% daily vol even a Sharpe-1 book pays
  4.7% of the time, against 1.5% with no edge. The futures firms'
  one-phase, intraday geometry is where first payouts are bought
  (P900: 0.64).
* **Engine.** Once funded, edge is decisive. At 0.75% daily vol, Sharpe
  0 → 1.0 doubles annual payouts (5.7% → 11.6% of account size) and
  lifts one-year survival from 0.40 to 0.68.

So **a payout engine needs both**: a cheap, fast, intraday route to the
first payout, and a genuine edge to keep the funded account alive.

### 3. What Aurum's data can validate

To reach a P834-grade t-statistic, years of data needed = (t ÷ annual
Sharpe)². This is exact arithmetic, independent of trade frequency:

| Net Sharpe | t = 2.0 | t ≈ 2.6 (≈10-cell family) | t = 3.1 (P834's 223-cell ceiling) |
|---|---|---|---|
| 0.3 | 44.4 y | 75.1 y | 106.8 y |
| 0.5 | 16.0 y | 27.0 y | 38.4 y |
| 0.8 | 6.2 y | 10.6 y | 15.0 y |
| 1.0 | 4.0 y | 6.8 y | 9.6 y |
| 1.5 | 1.8 y | 3.0 y | 4.3 y |

Aurum holds 18 years of ES/NQ/GC/SI 5-minute tape (2008–2026), 1-minute
from 2016, and **CFD history only from 2016 (~10 years)**. A family
whose realistic net Sharpe is 0.5, which is typical of published
trend and carry after McLean & Pontiff's post-publication decay, needs
**27 years** to clear a small pre-registered family. On Aurum's CFD data
it **cannot pass a P834-grade test however real it is**. That is a
data-acquisition problem, not a verdict on the family.

---

## Phase 1 — Strategy inventory (48 families)

| # | Family | Class | Core mechanism | Economic rationale | Holding | Data | Execution | Friction sensitivity |
|---|---|---|---|---|---|---|---|---|
| 1 | Equity price momentum | Equities | buy past 12-1m winners, sell losers (cross-section) | under-reaction to news; herding | 1-12 months | single-stock daily prices, ~1000 names | medium | medium |
| 2 | Earnings momentum (PEAD) | Equities | trade drift after earnings surprises | slow incorporation of earnings news | 1-3 months | earnings dates, estimates, actuals | medium | medium |
| 3 | Residual momentum | Equities | momentum on factor-model residuals | removes factor crashes from momentum | 1-12 months | stock returns + factor returns | high | medium |
| 4 | Equity value | Equities | long cheap, short expensive on B/M, E/P | distress risk premium or mispricing | 6-60 months | fundamentals, prices | medium | low |
| 5 | Low volatility | Equities | long low-beta/low-vol, short high (BAB) | leverage constraints push demand to high-beta | monthly | stock returns; leverage | medium | low |
| 6 | Equity mean reversion | Equities | fade 1-day to 1-week moves | paid liquidity provision | 1-5 days | daily or intraday prices | low | high |
| 7 | Pairs trading | Equities | trade spread between cointegrated pair | temporary relative mispricing | days-weeks | paired price series | medium | high |
| 8 | Statistical arbitrage | Equities | residual reversal across many names | liquidity provision at scale | hours-days | large cross-section, factor model | high | very high |
| 9 | Market making | Equities | quote both sides, earn spread | compensation for inventory risk | seconds-minutes | order book, rebates, colocation | very high | extreme |
| 10 | Moving average systems | Equities | long above MA, short/flat below | trend persistence | weeks-months | daily prices | low | low |
| 11 | Support & resistance | Equities | trade reactions at prior highs/lows/round numbers | clustered resting orders | hours-days | intraday prices | low | high |
| 12 | Channel breakouts | Equities | Donchian N-day high/low breakout | trend persistence | weeks-months | daily prices | low | low |
| 13 | Multifactor models | Equities | combine value, momentum, quality, low-vol | diversified premia | monthly | fundamentals, broad cross-section | high | medium |
| 14 | Sector rotation | ETF | hold top-momentum sector ETFs | sector momentum | monthly | sector ETF prices | low | low |
| 15 | Dual momentum | ETF | absolute + relative momentum across asset classes | TS + XS momentum | monthly | ETF/index prices | low | low |
| 16 | Relative strength rotation | ETF | rotate into strongest of N ETFs | XS momentum | monthly | ETF prices | low | low |
| 17 | ETF mean reversion | ETF | buy short-term oversold index ETF | liquidity provision | 1-5 days | daily ETF prices | low | high |
| 18 | Leveraged ETF systems | ETF | trade LETF decay or rebalancing flow | LETFs must rebalance with the day's move at the close | intraday-days | intraday index + LETF AUM | medium | medium |
| 19 | FX carry | FX | long high-rate, short low-rate currencies | crash-risk premium; UIP failure | monthly | FX spot + interest rates/swap points | low | medium (swaps) |
| 20 | Dollar carry | FX | long/short USD vs basket by average rate differential | US-specific risk premium | monthly | FX + rates | low | medium |
| 21 | FX momentum | FX | XS momentum across currencies | under-reaction | monthly | FX spot | low | medium |
| 22 | FX trend following | FX | TS trend per pair | persistent macro flows | weeks-months | FX daily | low | low |
| 23 | FX momentum + carry | FX | combine both signals | low correlation between them | monthly | FX + rates | medium | medium |
| 24 | Triangular arbitrage | FX | exploit cross-rate inconsistencies | momentary mispricing | milliseconds | tick data, direct feeds | very high | extreme |
| 25 | Futures trend following | Futures | diversified TS momentum across futures | under/over-reaction; hedging demand; crisis convexity | weeks-months | daily futures across classes | medium | low |
| 26 | Calendar spreads | Futures | trade near vs far contract of same future | term-structure risk premia | weeks | full futures curves | medium | medium |
| 27 | Futures mean reversion | Futures | fade short-horizon moves in index futures | liquidity provision; overreaction | intraday-days | intraday futures | low | high |
| 28 | Cross-hedging | Futures | hedge exposure with correlated contract | risk management, not alpha | n/a | n/a | n/a | n/a |
| 29 | Roll yield | Commodity | long backwardated, short contango | convenience yield / storage | monthly | futures curves | medium | medium |
| 30 | Hedging pressure | Commodity | trade against hedger net positions (COT) | hedgers pay speculators for insurance | weeks-months | CFTC COT (public, weekly) | medium | low |
| 31 | Commodity carry | Commodity | long high-carry, short low-carry | basis premium | monthly | futures curves | medium | medium |
| 32 | Commodity value | Commodity | 5-year reversal in commodity prices | long-horizon mean reversion | months-years | long daily history | low | low |
| 33 | Commodity momentum | Commodity | TS/XS momentum in commodities | under-reaction; inventory shocks | monthly | commodity prices | low | low |
| 34 | Variance risk premium | Volatility | sell implied vs realised volatility | insurance premium | monthly | options or VIX futures | high | high |
| 35 | Volatility carry | Volatility | short front VIX futures in contango | roll-down of vol term structure | monthly | VIX futures curve | medium | medium |
| 36 | Volatility arbitrage | Volatility | trade implied vs forecast vol, delta-hedged | mispriced options | days-weeks | options chains | very high | high |
| 37 | Interest rate differentials | Macro | position on rate spreads | carry | monthly | rates | medium | medium |
| 38 | Macro momentum | Macro | trade trends in macro fundamentals | slow price reaction to fundamentals | monthly | macro releases (vault) | high | low |
| 39 | Relative value (macro) | Macro | curve/cross-country rate RV | temporary dislocations | weeks | rates curves | high | medium |
| 40 | Macro factor models | Macro | multi-factor macro asset allocation | diversified premia | monthly | broad macro data | high | low |
| 41 | Crypto momentum | Crypto | XS/TS momentum in coins | retail herding | days-weeks | coin prices | low | high |
| 42 | Crypto trend following | Crypto | TS trend on BTC/ETH | retail herding, flows | days-weeks | coin prices | low | high |
| 43 | Crypto relative value | Crypto | BTC/ETH spread | temporary mispricing | days | coin prices | medium | high |
| 44 | Crypto cross-sectional ranking | Crypto | rank many coins on factors | small-cap inefficiency | weekly | 100+ coin universe | medium | very high |
| 45 | KNN | ML | nearest-neighbour return forecast | none of its own | any | features | medium | depends |
| 46 | Naive Bayes | ML | probabilistic classifier | none of its own | any | features | medium | depends |
| 47 | Neural networks | ML | nonlinear forecast | none of its own | any | features, lots of data | high | depends |
| 48 | Predictive classification models | ML | up/down classifier | none of its own | any | features | medium | depends |

---

## Phase 2 — Prop-firm filter

**23 of 48 removed.** Each removal names its disqualifier.

| Family | Removed because |
|---|---|
| Equity price momentum | no single-stock cross-section at any registered prop firm and none in Aurum's data; the index-level version survives as dual momentum / RS rotation |
| Earnings momentum (PEAD) | needs an earnings calendar and estimates; P804 established Aurum holds none; single stocks |
| Residual momentum | single-stock cross-section and a factor model; not tradeable at prop |
| Equity value | single-stock fundamentals; the index-level form is too slow for any 90-day objective |
| Statistical arbitrage | needs a large cross-section and sub-bp costs; prop CFD/futures universes are a few dozen instruments |
| Market making | institutional only: exchange rebates, colocation, queue priority; prop firms prohibit it |
| Triangular arbitrage | latency arbitrage, institutional only, and prohibited by prop firms' trading rules |
| Calendar spreads | no futures curves in Aurum's data; futures firms forbid the overnight holding spreads need |
| Cross-hedging | a hedging technique, not a return source |
| Roll yield | requires futures curves; CFD wrappers net roll into financing |
| Commodity carry | requires futures curves; same reason |
| Variance risk premium | options- or VIX-futures-dependent; neither tradeable at any registered firm |
| Volatility carry | VIX futures, not at any registered firm |
| Volatility arbitrage | options-dependent |
| Interest rate differentials | merged into FX carry: the only tradeable form at prop is currency carry |
| Relative value (macro) | rates curves: no rates instruments at any registered firm or in Aurum's data (P817) |
| Crypto cross-sectional ranking | needs 100+ coins; prop crypto CFD lists are a handful |
| Sector rotation | ETF-only: no registered firm trades ETFs; retail-only and monthly |
| ETF mean reversion | ETF-only; its prop-tradeable form is index futures/CFD mean reversion, kept separately |
| KNN | a method, not a mechanism; P827-P829 showed method searches on Aurum's data add multiplicity, not edge |
| Naive Bayes | a method, not a mechanism |
| Neural networks | a method, not a mechanism |
| Predictive classification models | a method, not a mechanism |

**Machine-learning families are removed as families, not as tools.**
KNN, Bayes, neural networks and classifiers have no economic payer of
their own. P827–P829 established on Aurum's own data that method and
feature searches add multiplicity faster than they add signal. A method
may be used *inside* a surviving family's pre-registered design; it is
not a research direction.

**25 survive.** Several survive only in a restated, prop-tradeable form:

| Family | Prop-tradeable form |
|---|---|
| Leveraged ETF systems | LETF/dealer-gamma rebalancing flow traded in index FUTURES: end-of-day intraday momentum on ES/NQ |
| Low volatility | volatility-managed exposure overlay at asset level (scale position by inverse recent volatility) |
| Multifactor models | cross-asset value + momentum + carry on FTMO CFDs |
| Equity mean reversion | index-level short-term reversal (daily) on index CFDs |
| Futures mean reversion | intraday reversal in index futures (overnight-gap and extreme-move fades) |
| Pairs trading | intraday/daily spread trading on related index futures/CFDs (ES/NQ, GC/SI) |
| Moving average systems | MA trend filter on index, FX and commodity CFDs |
| Channel breakouts | multi-day Donchian breakouts on CFDs |
| Support & resistance | FX/index reactions at round numbers and prior extremes |
| Dual momentum | equity index vs gold vs cash (FX) on FTMO |
| Relative strength rotation | rotation across global index CFDs |
| Futures trend following | diversified time-series momentum on the FTMO CFD universe |

---

## Phase 3 — Edge mechanism review

| Family | Who pays | Why it exists | Why it should persist | Why not competed away | Most likely failure mode |
|---|---|---|---|---|---|
| Futures trend following | hedgers and slow-moving institutional rebalancers who trade against trends; investors who pay for crisis convexity | under-reaction to information, then herding; hedging demand | behavioural and institutional; documented across a century and 67 markets | it is a well-known, capacity-heavy premium with long, painful drawdowns that clear out competitors | multi-year flat periods (2010s); whipsaw in range-bound markets; small CFD universe limits diversification |
| Leveraged ETF systems | LETF sponsors and short-gamma dealers, forced to buy into up-days and sell into down-days near the close | rebalancing to a fixed daily leverage and delta-hedging negative gamma are mechanical and pro-cyclical | it is a by-product of products and hedging books whose owners are not optimising against it | the flow is known and timed, but capacity is limited and it is uncomfortable to front-run on volatile days | flow sign flips when dealers are long gamma; edge concentrated in high-volatility days and may have decayed post-publication (2018) |
| FX trend following | central banks and corporate hedgers with non-profit motives | policy-driven persistent flows | non-profit-maximising participants persist | low Sharpe deters capital | regime-dependent; long dead periods |
| Low volatility | investors who chase volatility; leverage-constrained | volatility clusters and is forecastable while returns are not | volatility forecastability is structural | it is a risk transform, not an inefficiency | it is an overlay, not a return source: improves Sharpe of a book only if the book has one |
| Moving average systems | as trend following | trend persistence | as trend | as trend | the same edge as TSMOM, cruder; parameter mining risk |
| FX carry | borrowers of low-rate currency vs funding-constrained arbitrageurs | UIP fails; compensation for crash risk | a risk premium, not an inefficiency | it is compensation for crash risk, so it should persist | crash days (2008), and CFD swap markups that consume most of the rate differential |
| Channel breakouts | as trend following | trend persistence | as trend | as trend | same; breakout look-ahead on bar data (P834's lesson) |
| Dual momentum | as momentum | TS + XS momentum at asset-class level | as momentum | simple, widely known | very few rebalances; whipsaw |
| Commodity momentum | producers' hedgers and index rebalancers | inventory shocks propagate slowly | documented in long samples | capacity-limited in small markets | few commodities at FTMO; CFD financing |
| FX momentum + carry | combination of the above | two low-correlated premia | as above | as above | complexity and swap cost; crash correlation in crises |
| Multifactor models | several premia payers | value, momentum and carry are weakly correlated | as components | complexity | complexity, data, CFD universe too small to diversify |
| Equity mean reversion | liquidity demanders after shocks | short-term overreaction, compensation for liquidity provision | liquidity demand recurs | HFT and market makers have compressed it | decay; loses heavily in trending crashes |
| FX momentum | same as FX trend | under-reaction across currencies | documented in long samples | crash risk | momentum crashes; 11-pair universe is thin for a cross-section |
| Dollar carry | same as carry, US-specific | dollar risk premium conditional on average rate differential | risk premium | few instruments, slow | few independent observations; regime changes in Fed policy |
| Macro momentum | investors slow to price fundamental trends | prices lag fundamentals | documented post-2000 in index/FX/bond markets | requires macro data engineering | release-revision leakage; slow |
| Relative strength rotation | as momentum | XS momentum across country indices | as momentum | known | few rebalances, few markets |
| Futures mean reversion | overnight liquidity demanders | gaps overshoot when liquidity is thin | as above | heavily competed in index futures | trend days; P834 found ORB breaks lose on whipsaw days, which is the mirror |
| Hedging pressure | commercial hedgers paying for insurance | Keynesian normal backwardation | hedgers are not profit maximisers on the hedge | weekly, public data; slow | COT reported with a 3-day lag; sparse signals on a few CFDs |
| Pairs trading | temporary relative liquidity demand | cointegration between related contracts | structural links (index overlap, metal substitution) | simple and crowded | regime breaks in the relationship; two legs double friction |
| Commodity value | long-horizon over-extrapolators | mean reversion over 5 years | behavioural | too slow for most | far too slow for prop windows |
| Support & resistance | traders with resting orders at salient levels | order clustering at round numbers and prior extremes | behavioural focal points | small, short-lived | tiny effect relative to friction; hard to define without mining |
| Crypto trend following | retail flows | herding | young market | as above | as above; firm limits on crypto leverage |
| Macro factor models | diversified premia | as components | as components | complex | overfitting; complexity |
| Crypto momentum | retail flows | herding, attention | young market | capital is entering fast | regime and venue risk; CFD costs; short history |
| Crypto relative value | liquidity demand | BTC/ETH linkage | weak | crowded | relationship breaks |

---

## Phase 4 — Capital acquisition scoring

Weights: evidence 0.20, plausibility 0.15, robustness 0.15, friction
tolerance 0.10, simplicity 0.10, transferability 0.10, prop
compatibility 0.10, capital-acquisition potential 0.10. Overall =
weighted mean × 10.

**Score anchors.**

- *Evidence:* 9 = century-scale replication across asset classes; 6 =
  multiple independent papers with published challenges; 3 = practitioner
  lore only.
- *Prop compatibility:* 9 = intraday, CME futures, cheap one-phase firms;
  5 = FTMO only; 1 = no registered firm.
- *Capital acquisition:* combines trade frequency, how fast an attempt
  resolves, and the engine table above.

| Rank | Family | Evid | Plaus | Robust | Friction | Simple | Transfer | Prop | CapAcq | **Overall** |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Futures trend following | 9 | 7 | 6 | 7 | 7 | 8 | 5 | 5 | **69.5** |
| 2 | Leveraged ETF systems | 6 | 8 | 5 | 6 | 8 | 6 | 9 | 7 | **67.5** |
| 3 | FX trend following | 7 | 6 | 5 | 7 | 8 | 6 | 6 | 4 | **61.5** |
| 4 | Low volatility | 6 | 6 | 5 | 6 | 8 | 7 | 7 | 5 | **61.5** |
| 5 | Moving average systems | 6 | 5 | 5 | 7 | 9 | 7 | 6 | 4 | **60.0** |
| 6 | FX carry | 8 | 8 | 5 | 3 | 7 | 6 | 5 | 3 | **59.5** |
| 7 | Channel breakouts | 6 | 5 | 5 | 7 | 9 | 7 | 5 | 4 | **59.0** |
| 8 | Dual momentum | 6 | 6 | 5 | 7 | 9 | 6 | 5 | 3 | **58.5** |
| 9 | Commodity momentum | 7 | 6 | 5 | 6 | 7 | 6 | 5 | 4 | **58.5** |
| 10 | FX momentum + carry | 7 | 7 | 6 | 4 | 6 | 6 | 5 | 4 | **58.5** |
| 11 | Multifactor models | 7 | 7 | 6 | 5 | 3 | 6 | 4 | 4 | **55.5** |
| 12 | Equity mean reversion | 5 | 5 | 4 | 5 | 8 | 5 | 7 | 6 | **54.5** |
| 13 | FX momentum | 6 | 6 | 4 | 6 | 6 | 5 | 6 | 4 | **54.0** |
| 14 | Dollar carry | 6 | 7 | 5 | 5 | 6 | 4 | 5 | 3 | **53.0** |
| 15 | Macro momentum | 5 | 7 | 5 | 7 | 4 | 5 | 5 | 3 | **52.0** |
| 16 | Relative strength rotation | 5 | 5 | 4 | 7 | 8 | 5 | 5 | 3 | **51.5** |
| 17 | Futures mean reversion | 4 | 5 | 3 | 4 | 7 | 5 | 8 | 6 | **50.0** |
| 18 | Hedging pressure | 5 | 7 | 4 | 6 | 5 | 4 | 4 | 3 | **48.5** |
| 19 | Pairs trading | 5 | 5 | 3 | 4 | 6 | 4 | 6 | 4 | **46.0** |
| 20 | Commodity value | 4 | 5 | 4 | 7 | 6 | 5 | 4 | 2 | **45.5** |
| 21 | Support & resistance | 4 | 5 | 3 | 4 | 6 | 4 | 7 | 4 | **45.0** |
| 22 | Crypto trend following | 5 | 5 | 3 | 3 | 7 | 4 | 4 | 4 | **44.0** |
| 23 | Macro factor models | 4 | 6 | 4 | 6 | 3 | 4 | 4 | 2 | **42.0** |
| 24 | Crypto momentum | 4 | 5 | 3 | 3 | 6 | 3 | 4 | 3 | **39.0** |
| 25 | Crypto relative value | 3 | 4 | 3 | 3 | 6 | 3 | 4 | 3 | **35.5** |

---

## Phase 5 — Top 20 research targets

**1. Futures trend following** — 69.5

* *Strategy:* Diversified time-series momentum: each instrument long if its 12-month (and, as pre-registered variants, 3- and 1-month) excess return is positive, short otherwise, volatility-scaled, rebalanced weekly, across FTMO's FX, index, metal and energy CFDs.
* *Edge source:* Under-reaction then herding; hedging demand; investors paying for crisis convexity.
* *Datasets:* Daily closes for all FTMO CFDs (Aurum: 2016+); **longer daily futures/FX history must be acquired** (public sources) for power; CFD swap rates.
* *Likely failure mode:* Long flat periods and whipsaw; CFD overnight financing consuming a weak premium; a 10-15 instrument universe too small to diversify.
* *Implementation complexity:* Low-medium
* *Why it survived:* Highest evidence of any family; low turnover; transfers across asset classes.

**2. Leveraged ETF systems** — 67.5

* *Strategy:* End-of-day intraday momentum: if the 09:30–15:30 ET return of ES (NQ) exceeds a pre-registered threshold in absolute value, enter in its direction at 15:30 and exit at 15:59; one trade a day, flat at the close.
* *Edge source:* Leveraged-ETF rebalancing and short-gamma dealer hedging, both forced to trade with the day's move into the close.
* *Datasets:* Owned: ES/NQ 5-minute 2008+ and 1-minute 2016+ tape; P831 measured spreads. Optional: LETF AUM history (public) for the mechanism test.
* *Likely failure mode:* Effect absorbed post-publication (2018–2021); flow sign flips when dealers are long gamma; per-trade edge too small for a 30-minute hold after friction.
* *Implementation complexity:* Low
* *Why it survived:* Intraday, daily, futures-firm compatible, owned data, mechanical payer.

**3. FX trend following** — 61.5

* *Strategy:* Time-series momentum on the 11 FX pairs Aurum holds, as a variant within the trend family.
* *Edge source:* Persistent policy and hedging flows.
* *Datasets:* FX daily (Aurum 2016+; long public history available).
* *Likely failure mode:* Low Sharpe; long dead periods.
* *Implementation complexity:* Low
* *Why it survived:* Simple, FTMO's core universe.

**4. Low volatility** — 61.5

* *Strategy:* Volatility-managed exposure: scale each position by the inverse of its trailing 20-day volatility, applied as an overlay on whichever directional family survives.
* *Edge source:* Volatility clusters and is forecastable while returns are not.
* *Datasets:* Same as the host strategy.
* *Likely failure mode:* It is an overlay; out-of-sample Sharpe gains disputed (Cederburg et al. 2020).
* *Implementation complexity:* Low
* *Why it survived:* Directly targets P901's largest lever (survival under drawdown limits).

**5. Moving average systems** — 60.0

* *Strategy:* Price above/below its N-day MA on each CFD, as a variant within the trend family.
* *Edge source:* Trend persistence.
* *Datasets:* Daily closes.
* *Likely failure mode:* Same as trend; parameter mining.
* *Implementation complexity:* Very low
* *Why it survived:* Simplest trend expression.

**6. FX carry** — 59.5

* *Strategy:* Long the two highest-rate, short the two lowest-rate currencies among FTMO pairs, rebalanced monthly; carry measured from the broker's own swap points, not from policy rates.
* *Edge source:* Crash-risk premium; uncovered interest parity fails.
* *Datasets:* FX daily, policy rates, **FTMO swap schedule history**.
* *Likely failure mode:* Swap markups on CFDs consume the differential; carry crashes.
* *Implementation complexity:* Low
* *Why it survived:* Strongest risk-premium story in FX.

**7. Channel breakouts** — 59.0

* *Strategy:* N-day Donchian breakout per CFD, variant within trend.
* *Edge source:* Trend persistence.
* *Datasets:* Daily OHLC.
* *Likely failure mode:* Breakout look-ahead on bar data (P834's lesson).
* *Implementation complexity:* Low
* *Why it survived:* Simple; long practitioner record.

**8. Dual momentum** — 58.5

* *Strategy:* Absolute + relative momentum across equity index CFD, gold and cash; monthly.
* *Edge source:* TS + XS momentum at asset-class level.
* *Datasets:* Daily index/gold CFDs.
* *Likely failure mode:* Very few rebalances; whipsaw.
* *Implementation complexity:* Very low
* *Why it survived:* Simple, few instruments.

**9. Commodity momentum** — 58.5

* *Strategy:* TS momentum on FTMO commodity CFDs, variant within trend.
* *Edge source:* Inventory shocks propagate slowly.
* *Datasets:* Commodity CFD daily.
* *Likely failure mode:* Few commodities; financing.
* *Implementation complexity:* Low
* *Why it survived:* Documented diversifier within trend.

**10. FX momentum + carry** — 58.5

* *Strategy:* Equal-risk combination of FX carry and FX momentum signals.
* *Edge source:* Two weakly correlated premia.
* *Datasets:* FX + swaps.
* *Likely failure mode:* Swap cost; joint crash.
* *Implementation complexity:* Medium
* *Why it survived:* Combination reduces carry crash risk.

**11. Multifactor models** — 55.5

* *Strategy:* Cross-asset value + momentum + carry on FTMO CFDs.
* *Edge source:* Diversified premia.
* *Datasets:* Daily CFDs, swaps, long history.
* *Likely failure mode:* Universe too small; complexity.
* *Implementation complexity:* High
* *Why it survived:* Strong evidence in large universes.

**12. Equity mean reversion** — 54.5

* *Strategy:* Index CFD/futures short-term reversal: after a daily close-to-close move beyond a pre-registered volatility-scaled threshold, take the opposite side for one day.
* *Edge source:* Paid liquidity provision after shocks.
* *Datasets:* Owned: index daily/intraday 2008+.
* *Likely failure mode:* Decay from competition; trend-day losses.
* *Implementation complexity:* Low
* *Why it survived:* Daily frequency; distinct mechanism from trend.

**13. FX momentum** — 54.0

* *Strategy:* Cross-sectional momentum across 11 pairs.
* *Edge source:* Under-reaction.
* *Datasets:* FX daily.
* *Likely failure mode:* Thin cross-section; crashes.
* *Implementation complexity:* Low
* *Why it survived:* Variant of trend at FX level.

**14. Dollar carry** — 53.0

* *Strategy:* Long/short USD vs basket by average forward discount.
* *Edge source:* US-specific premium.
* *Datasets:* FX + rates.
* *Likely failure mode:* Few observations.
* *Implementation complexity:* Low
* *Why it survived:* Single, clean signal.

**15. Macro momentum** — 52.0

* *Strategy:* Positions in index/FX by trends in growth, inflation and policy data.
* *Edge source:* Prices lag fundamentals.
* *Datasets:* Macro releases (vault) with real-time vintages.
* *Likely failure mode:* Revision leakage; slow.
* *Implementation complexity:* High
* *Why it survived:* Distinct payer; Aurum has macro release data.

**16. Relative strength rotation** — 51.5

* *Strategy:* Rotate among global index CFDs by 6-12 month momentum.
* *Edge source:* XS momentum.
* *Datasets:* Index CFDs.
* *Likely failure mode:* Few markets.
* *Implementation complexity:* Low
* *Why it survived:* Simple.

**17. Futures mean reversion** — 50.0

* *Strategy:* Intraday fade of overnight gaps / first-hour extremes in ES/NQ.
* *Edge source:* Thin-liquidity overshoot.
* *Datasets:* Owned tape.
* *Likely failure mode:* Competed away; trend days. Mirror of P834's ORB loss.
* *Implementation complexity:* Low
* *Why it survived:* Intraday and futures-firm compatible.

**18. Hedging pressure** — 48.5

* *Strategy:* Trade commodities against commercial hedger net positioning (COT).
* *Edge source:* Hedgers pay for insurance.
* *Datasets:* CFTC COT (public weekly) + commodity CFDs.
* *Likely failure mode:* 3-day reporting lag; sparse.
* *Implementation complexity:* Medium
* *Why it survived:* Clear payer.

**19. Pairs trading** — 46.0

* *Strategy:* ES/NQ and GC/SI intraday spread reversion.
* *Edge source:* Structural links.
* *Datasets:* Owned tape.
* *Likely failure mode:* Relationship breaks; double friction.
* *Implementation complexity:* Medium
* *Why it survived:* Owned data, intraday.

**20. Commodity value** — 45.5

* *Strategy:* 5-year reversal on commodity CFDs.
* *Edge source:* Long-horizon mean reversion.
* *Datasets:* Long history.
* *Likely failure mode:* Far too slow for prop windows.
* *Implementation complexity:* Low
* *Why it survived:* Diversifier only.

---

## Phase 6 — Validation roadmap (P834 protocol)

**No parameter is optimised and nothing is backtested here.** Each
direction inherits the P834 protocol, which was built from this
programme's own failures:

1. **Pre-registration before data.** Rule, parameter values, instruments,
   splits, cost model, null and family size are committed in a
   `design.py` before the first cell runs. Amendments are recorded, never
   applied silently (P834 `AMENDMENT_1`).
2. **Discovery / validation / holdout.** Rank on discovery only. Read
   validation once and holdout once, at the end. **A cell must clear the
   family-wise null AND be positive on both later splits.** P834's
   pipeline placebo showed transfer alone happens 23% of the time under
   the null.
3. **Leakage controls.** Every conditioning variable is a trailing
   quantity known before entry (P834's trailing-250 percentiles). No
   bar may both choose a trade and score it: P834's ninth sighting cost
   the whole ORB ladder. Intraday entries are checked against a finer
   tape (P834 `resolution.py`, `onesec.py`). Macro data uses real-time
   vintages.
4. **Multiplicity controls.** The family is counted before the run and
   includes every variant. A correlation-preserving sign flip by session
   date over the whole family, 400 replicates, takes the maximum
   day-clustered t (P834 Phase 6). Clusters are dates, with at least 100
   per cell (the guard P834 had to add). Variants of one mechanism
   (Phase 7's groups) share one family.
5. **Friction.** Measured spread on the one-second tape (P831), no
   double-counted entry slippage (P832), measured stop-exit cost (P833).
   For multi-day CFDs: **the firm's own swap schedule**, the cost no
   Aurum milestone has yet measured. Report net and at 2× costs.
6. **Transfer.** Pre-registered out-of-family instruments that must show
   the same sign. Mechanism tests where the mechanism predicts a gradient.
7. **Robustness.** By year, by volatility regime, with the top 10% of
   days removed (P834 Phase 4), and the day-of-week placebo as a
   calibration of what a partition yields for free.
8. **Capital-acquisition translation.** Survivors only go through
   P900/P901's simulator with the firm's geometry. They are judged on
   P(first payout) lift and funded-account survival, not on Sharpe.

**Per-direction specifics.**

| Family | Pre-registered rule (fixed, not swept) | Splits | Family size | Null | Friction specifics | Transfer test | Mechanism / robustness test |
|---|---|---|---|---|---|---|---|
| Futures trend following | 12m sign, vol-scaled, weekly; 1m/3m as variants | disc ≤2014, val 2015–2019, hold ≥2020 on **acquired** long daily history; CFD era as a second holdout | ≈15 instruments × 3 lookbacks | sign flip by week | CFD swaps both sides; 2× spread | train on futures history, test on FTMO CFDs | returns concentrated in large-move months; crisis convexity sign |
| Leveraged ETF systems | enter 15:30 in the direction of the 09:30–15:30 return if |r| > 1 daily σ; exit 15:59 | disc ≤2016, val 2017–2020, hold ≥2021 (ES/NQ 5-minute) | 2 instruments × 2 thresholds (0.5σ, 1σ) = 4 | sign flip by date | P831 spread + P833 exit, one round trip a day; 1-minute tape for the 15:30 fill | GC/SI (no LETF flow: should show NO effect) as a negative transfer; RTY CFD as positive | effect should rise with LETF AUM and with |r|, and be absent on half-days; the first-half-hour predictor of Gao et al. as a secondary pre-registered cell |
| FX trend following | variant of trend | as trend | inside the trend family | as trend | FX swaps | pairs not in discovery | as trend |
| Low volatility | inverse 20-day σ scaling of the host book | host's splits | 1 overlay × host family | sign flip on the host; overlay vs constant risk compared on the same paths | turnover cost of rescaling | every host instrument | drawdown-limit breach rate under P900 geometry, not Sharpe |
| Moving average systems | 200-day MA, variant of trend | as trend | inside trend | as trend | as trend | as trend | as trend |
| FX carry | top-2/bottom-2 by broker swap, monthly | on acquired long FX + rate history; CFD era as holdout | 1 rule × 1 universe | sign flip by month | **swap markups measured from the firm** | G10 subsets | crash-day concentration; returns vs. VIX shocks |
| Channel breakouts | 55-day Donchian, variant of trend | as trend | inside trend | as trend | as trend | as trend | bar look-ahead check on entry |
| Dual momentum | 12m absolute + relative | as trend | inside trend | as trend | as trend | as trend | as trend |
| Commodity momentum | 12m sign, variant of trend | as trend | inside trend | as trend | CFD financing | metals vs energy | inventory proxies |
| FX momentum + carry | equal-risk combination | as carry | inside carry family | as carry | swaps | as carry | correlation of components in crashes |
| Multifactor models | equal-risk V+M+C | acquired long history | inside trend + carry families | as components | as components | as components | component attribution |
| Equity mean reversion | fade |r| > 2σ for one day | disc ≤2016, val 2017–2020, hold ≥2021 | ≈6 index instruments × 1 threshold | sign flip by date | spread + overnight swap | index CFDs outside discovery | conditional on VIX level; trend-day losses |
| FX momentum | 12-1 month XS rank | as trend | inside trend | as trend | swaps | as trend | as trend |
| Dollar carry | sign of average forward discount | acquired history | inside carry | as carry | swaps | as carry | Fed-cycle conditioning |
| Macro momentum | 12m change in growth/inflation composite → index/FX sign | real-time vintages only | ≈4 signals × asset classes | sign flip by month | as trend | countries not in discovery | revision-leakage audit |
| Relative strength rotation | top-3 of N index CFDs by 12m | as trend | inside trend | as trend | as trend | as trend | as trend |
| Futures mean reversion | fade overnight gap > 1σ at 09:30, exit 11:00 | as P834 | 2 × 1 | sign flip by date | P831/P833 | GC/SI | finer-tape entry check (P834) |
| Hedging pressure | sign of commercial net position percentile, weekly | COT-era history | ≈6 commodities | sign flip by week | CFD financing | commodities outside discovery | report-lag alignment audit |
| Pairs trading | ES/NQ 60-minute spread z > 2 fade | as P834 | 2 pairs | sign flip by date | two legs | GC/SI | cointegration break detection |
| Commodity value | 5-year reversal | acquired history | ≈6 | sign flip by year | financing | — | too slow; logged only |

---

## Phase 7 — Final selection

**De-duplication rule (declared before tiering, in `universe.py`).**
Families that test one economic hypothesis are one research direction,
represented by their highest-scoring member; the rest become variants
inside its single pre-registered family. Trend following, FX trend,
moving averages, channel breakouts, commodity momentum, dual momentum,
RS rotation and FX momentum are **one** hypothesis: trend persistence.
Testing them as eight directions is the inflation P834 measured. A
combination of groups (multifactor) is not a direction of its own.

### Tier 1 — five distinct directions

| Direction | P(genuine edge) | P(survives realistic friction \| edge) | P(survives P834 validation \| edge, friction) | P(payout engine \| validated) | **Joint P(becomes a payout engine)** |
|---|---|---|---|---|---|
| Futures trend following | 0.55 | 0.60 | 0.25 | 0.50 | **0.041** |
| Leveraged ETF systems | 0.50 | 0.60 | 0.45 | 0.60 | **0.081** |
| Low volatility | 0.40 | 0.90 | 0.35 | n/a (overlay) | 0.126 *(of adding measurable survival to a host)* |
| FX carry | 0.60 | 0.30 | 0.20 | 0.30 | **0.011** |
| Equity mean reversion | 0.35 | 0.50 | 0.35 | 0.60 | **0.037** |

* **Futures trend following.** A century of replication makes the edge likely; CFD swaps and post-2009 decay cut it; Aurum's 10 years of CFD data cannot validate a Sharpe-0.5 effect without acquiring long history; FTMO-only and slow to a first payout.
* **Leveraged ETF systems.** Mechanical payer and two journal papers, one of them across many futures; one round trip a day on the cheapest-to-trade futures; 18 years of owned tape; fits the P900 futures-firm playbook directly.
* **Low volatility.** An overlay. Its 'edge' is lower breach probability under drawdown limits, which P901 found is the largest lever. Out-of-sample Sharpe gains are disputed. It becomes useful only on top of a surviving direction.
* **FX carry.** The premium is real but crash-prone, and retail CFD swap markups are the most likely thing to consume it; monthly, few pairs, short CFD data.
* **Equity mean reversion.** Daily frequency and intraday variants suit the futures firms, but it is heavily competed and is the mirror image of the whipsaw sessions that sank ORB.

These probabilities are judgements, decomposed so each factor can be
argued with separately. They are anchored on three things:

- **The programme's own base rate.** About 35 searches across P8xx, with
  no validated survivor.
- **Post-publication decay.** McLean & Pontiff (2016) find anomaly
  returns about 26% lower out of sample and about 58% lower after
  publication. P800 applied this as a cut to 42% of the published
  value.
- **The power table above.** It caps the validation factor for any
  family whose realistic Sharpe is below about 0.8 on Aurum's data.

**Even the best direction becomes a payout engine with probability
around 0.08.** That is the honest size of the prize, and it is still the
largest on the list.

### Tier 2 — the next ten (mostly variants inside Tier-1 families)

* FX trend following (61.5) — group: *trend*
* Moving average systems (60.0) — group: *trend*
* Channel breakouts (59.0) — group: *trend*
* Dual momentum (58.5) — group: *trend*
* Commodity momentum (58.5) — group: *trend*
* FX momentum + carry (58.5) — group: *carry*
* Multifactor models (55.5) — group: *combination*
* FX momentum (54.0) — group: *trend*
* Dollar carry (53.0) — group: *carry*
* Macro momentum (52.0) — group: *macro momentum*

### Tier 3 — discard for now

* Relative strength rotation (51.5)
* Futures mean reversion (50.0)
* Hedging pressure (48.5)
* Pairs trading (46.0)
* Commodity value (45.5)
* Support & resistance (45.0)
* Crypto trend following (44.0)
* Macro factor models (42.0)
* Crypto momentum (39.0)
* Crypto relative value (35.5)

* plus the 23 families removed by the prop-firm filter (Phase 2).

---

## Final question — if Aurum could investigate only ONE family next

**The leveraged-ETF / dealer-gamma rebalancing flow, traded as end-of-day
intraday momentum in ES and NQ futures.** Five reasons, each tied to
evidence in this repository:

1. **It is the only Tier-1 direction that fits where first payouts are
   actually bought.** P900/P901 showed first payouts come from cheap,
   restartable, intraday futures accounts. All six such firms forbid
   overnight holding, and this is a 30-minute trade that is flat at the
   close.
2. **It has a payer who is not choosing to pay.** LETF sponsors must
   rebalance to fixed daily leverage, and short-gamma dealers must hedge
   with the move. The flow is mechanical, sized by public AUM, and
   predicts its own gradient: stronger on large-move days and with more
   LETF AUM, absent where no LETF exists. That gives a **negative
   control** (GC/SI) and a **dose-response test**, which ORB never had.
3. **Aurum can validate it with the data it owns.** ES/NQ 5-minute tape
   from 2008 gives 18 years. If the net Sharpe is 0.8, a 4-cell
   pre-registered family needs about 10.6 years to reach t = 2.6.
   Diversified trend at a realistic 0.5 would need 27 years that Aurum
   does not hold.
4. **It reuses everything already built.** P831's measured spreads,
   P833's exit costs, P834's protocol and leakage checks, P900's
   playbook and P901's stress harness. The first test is days of work,
   not months.
5. **P800 already named it.** "Does intraday momentum hold on ES?" was
   P800's highest-value unanswered question: the only census survivor
   that is directional, in futures and frequent enough. Nine milestones
   later it is still unanswered.

**What would make it fail, stated in advance.**

- The effect is absent in ES/NQ after 2016.
- It survives gross but not after one round trip a day of measured
  friction.
- It does not show the predicted gradient: GC/SI show the same effect,
  which would make it generic drift; or it does not scale with |r|.

Any one of these ends the direction. Trend following, with acquired
long history, is next in line.

---

## Reproduction

```
apps/core/scripts/research/p902/universe.py   inventory, filter, mechanisms, scores, ranking, tiers
apps/core/scripts/research/p902/engine.py     what Sharpe buys on FTMO's geometry (20,000 paths per cell)
docs/evidence/p902/p902_engine.json
```
