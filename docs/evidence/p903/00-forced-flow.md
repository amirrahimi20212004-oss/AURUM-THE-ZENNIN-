# P903 — Dealer Flow & Leveraged-ETF Rebalancing Investigation

**Question.** Which forced-flow mechanism is the single highest-value
research direction for a validated edge that can eventually generate
funded-account payouts?

**Answer. Leveraged and inverse ETF daily rebalancing, measured where
it lands: the last 30 minutes of the US equity session in ES, NQ, SPY,
QQQ, IWM and DIA.**

- **Research value:** 0.0705, about three times the next mechanism.
- **Why it ranks first:**
  - It is the only mechanism whose forced trade is exact arithmetic:
    AUM × L(L−1) × the day's return.
  - It trades into the close, so it fits the intraday-only futures firms.
  - Every primary prediction can be tested on data Aurum already owns.
- **Required discipline:** dealer-gamma hedging and vol-control
  rebalancing predict the *same* price pattern, so the three are
  pre-registered as **one study with mechanism-discriminating
  predictions**. A positive result that cannot say *which* forced
  participant paid would not be a validated edge.

**What this milestone did and did not do.** Nothing was measured,
backtested or optimised, and no entry was designed. It produced:

1. an inventory of 16 mechanisms;
2. a tradeability filter;
3. falsifiable predictions;
4. a pre-registration (`p903/design.py`), **committed before any
   measurement** at `c6e6cc3`;
5. a research-value ranking computed by `p903/mechanisms.py`.

**What Aurum's data can test, checked in this milestone.**

| Data | Coverage | Volume |
|---|---|---|
| ES, NQ, GC, SI futures, 5-minute | 2008–2026 | — |
| ES, NQ, GC, SI futures, 1-minute | 2016–2026 | yes |
| SPY, QQQ, IWM, DIA, TQQQ, SOXL, TLT, GLD, SLV + 7 ETFs, 5-minute | 2008–2026 | **yes** |
| US2000/USD, US30/USD (RTY, YM exposure) CFDs | 2016–2026 | — |
| One-second tape | 2025–2026, 09:25–12:15 and 11:00–16:00 ET subsets | — |

**Not held:**

- options open interest;
- LETF shares outstanding / AUM;
- closing-auction imbalance feeds;
- fund-flow data;
- earnings calendars;
- VIX futures;
- RTY / YM futures (IWM and DIA stand in).

*Citations are from the literature as recalled and are flagged
"to verify" where uncertain. None is relied on for a number.*

---

## Deliverable 1 — Mechanism inventory

### A1. Leveraged & inverse ETF daily rebalancing

| | |
|---|---|
| Description | A fund with leverage L must trade AUM x L(L-1) x r_day of the underlying to restore its leverage. L(L-1) is positive for every L>1 AND every L<0 (an inverse -1x fund has (-1)(-2)=2), so long and inverse funds both trade WITH the day's move |
| Economic rationale | Daily-reset leverage is a contractual obligation, executed regardless of price |
| Forced participant | LETF sponsors and their swap counterparties |
| Assets affected | US equity indices (NQ largest relative to its index), sector indices; small in gold, silver, treasuries |
| Direction of flow | With the day's move: buy on up days, sell on down days |
| Timing | Concentrated into the close (MOC / last 15-30 min) |
| Evidence quality | MEDIUM: arithmetic is exact; price impact estimates vary |
| Known criticisms | Ivanov & Lenkey (2018): capital flows into/out of LETFs partly offset rebalancing, shrinking net demand; impact small relative to closing volume in large indices |
| Key references | Cheng & Madhavan 2009; Shum et al. 2016; Ivanov & Lenkey 2018 |

### B1. Dealer gamma hedging (intraday)

| | |
|---|---|
| Description | Dealers short gamma must buy rallies and sell declines to stay delta-neutral; long gamma does the opposite |
| Economic rationale | Hedging is mandated by risk limits, not by a view |
| Forced participant | Options market makers and dealers |
| Assets affected | SPX/NDX complex -> ES, NQ, SPY, QQQ |
| Direction of flow | Momentum when dealers short gamma; reversal when long |
| Timing | Continuous, cumulating into the close; intensified for 0DTE options since 2022 |
| Evidence quality | MEDIUM-HIGH where gamma is measured from open interest; LOW where it is inferred |
| Known criticisms | Sign depends on dealer positioning, which is not observed without options data; estimates of net gamma rely on assumptions about who is long |
| Key references | Baltussen, Da, Lammers & Martens 2021; Barbon & Buraschi 2021 |

### B2. 0DTE gamma (post-2022)

| | |
|---|---|
| Description | Daily-expiring SPX options concentrate gamma intraday |
| Economic rationale | As B1, compressed into one session |
| Forced participant | Dealers in 0DTE SPX options |
| Assets affected | ES, SPY |
| Direction of flow | As B1; sign contested |
| Timing | Intraday, strongest in the final hours |
| Evidence quality | LOW: young market, contested practitioner claims |
| Known criticisms | Several studies find 0DTE dealer positioning roughly balanced |
| Key references | practitioner and working papers; to verify |

### C1. Dealer delta hedging: vanna and charm flows

| | |
|---|---|
| Description | As implied vol falls or expiry approaches, dealer deltas change and must be re-hedged |
| Economic rationale | Mechanical re-hedging |
| Forced participant | Dealers |
| Assets affected | Index futures/ETFs |
| Direction of flow | Usually supportive after vol crushes and into expiry |
| Timing | Days into monthly expiry |
| Evidence quality | LOW: mostly sell-side commentary |
| Known criticisms | Requires dealer position estimates; little peer review |
| Key references | practitioner |

### D1. Volatility-control / target-vol funds

| | |
|---|---|
| Description | Exposure is set to target_vol / realised_vol, so a rise in realised vol forces selling and a fall forces buying |
| Economic rationale | Mandated by fund rules |
| Forced participant | Target-vol funds, variable-annuity hedging programmes |
| Assets affected | Equity indices (S&P mainly) |
| Direction of flow | Sell after realised vol rises, buy after it falls |
| Timing | Daily, usually at the close, spread over days by smoothing windows |
| Evidence quality | LOW-MEDIUM: mechanism exact, AUM estimates are sell-side |
| Known criticisms | AUM unobserved; flows overlap with LETF and CTA flows |
| Key references | practitioner; volatility-managed portfolio literature |

### E1. Risk-parity rebalancing

| | |
|---|---|
| Description | Allocation set by inverse volatility across equities and bonds; correlation shocks force cross-asset rebalancing |
| Economic rationale | Mandate-driven |
| Forced participant | Risk-parity funds |
| Assets affected | Equity index futures, bond futures |
| Direction of flow | Sell the asset whose risk rose |
| Timing | Weekly to monthly |
| Evidence quality | LOW: AUM and rebalancing rules opaque |
| Known criticisms | Overlaps with vol-control; low frequency |
| Key references | practitioner |

### F1. CTA trend-following flows

| | |
|---|---|
| Description | Trend models add or cut exposure when standard trend signals cross thresholds |
| Economic rationale | Systematic rules followed regardless of price |
| Forced participant | CTAs / managed futures |
| Assets affected | All liquid futures |
| Direction of flow | With the trend at signal crossings |
| Timing | Days around signal flips |
| Evidence quality | LOW for flow; HIGH for the trend premium itself |
| Known criticisms | Signal crossings are model-dependent; crowding claims rarely tested |
| Key references | Moskowitz, Ooi & Pedersen 2012 (premium, not flow) |

### G1. Index reconstitution and rebalancing

| | |
|---|---|
| Description | Index funds must trade constituents on the effective date, usually at the close |
| Economic rationale | Passive mandates track the index |
| Forced participant | Index funds and ETFs |
| Assets affected | Constituents most; index level marginally |
| Direction of flow | Buy additions and weight increases, sell deletions |
| Timing | Into the effective-date close |
| Evidence quality | HIGH for volume; DECAYING for price |
| Known criticisms | Price effect largely arbitraged away (Greenwood & Sammon 2022); index-level effect small |
| Key references | Harris & Gurel 1986; Greenwood & Sammon 2022 |

### H1. Quarter-end (and month-end) balanced-fund rebalancing

| | |
|---|---|
| Description | Funds with fixed equity/bond weights sell the asset that outperformed over the period |
| Economic rationale | Policy-weight rebalancing |
| Forced participant | Pensions, balanced funds, target-date funds |
| Assets affected | Equity vs bond indices |
| Direction of flow | Against the period's relative winner |
| Timing | Final days of month/quarter |
| Evidence quality | MEDIUM: recent academic documentation |
| Known criticisms | Few events a year; timing varies by fund; front-running may have moved it earlier |
| Key references | Harvey, Mazzoleni & Melone 2025 (to verify) |

### H2. Month-end liquidity demand ('dash for cash')

| | |
|---|---|
| Description | Institutions sell to meet month-end cash needs, then markets recover at the turn of the month |
| Economic rationale | Payment obligations |
| Forced participant | Mutual funds, pensions |
| Assets affected | Equities, and via correlation, index futures |
| Direction of flow | Down before month-end, up after |
| Timing | Last days of month / first days of next |
| Evidence quality | MEDIUM: peer-reviewed |
| Known criticisms | Turn-of-month effect has been data-mined for decades |
| Key references | Etula, Rinne, Suominen & Vaittinen 2020; Lakonishok & Smidt 1988 |

### I1. Option expiration effects

| | |
|---|---|
| Description | Pinning of prices near heavy strikes into expiry; returns and volatility differ in expiration week |
| Economic rationale | Hedging of expiring positions |
| Forced participant | Dealers, structured-product hedgers |
| Assets affected | SPX/NDX complex |
| Direction of flow | Pinning (mean reversion) into expiry; drift in expiry week |
| Timing | Monthly expiry (3rd Friday), quarterly 'witching' |
| Evidence quality | MEDIUM for single stocks; LOW at index level |
| Known criticisms | Index pinning weak; calendar effects prone to mining |
| Key references | Ni, Pearson & Poteshman 2005; Stivers & Sun 2013 (to verify) |

### J1. Index futures quarterly roll

| | |
|---|---|
| Description | Positions roll from front to next contract in roll week |
| Economic rationale | Contract expiry |
| Forced participant | Futures holders |
| Assets affected | ES, NQ calendar spread |
| Direction of flow | Spread, not outright direction |
| Timing | Roll week |
| Evidence quality | HIGH for spread flows |
| Known criticisms | No outright directional prediction |
| Key references | market structure |

### J2. Closing-auction imbalance (MOC)

| | |
|---|---|
| Description | Published imbalances before the close signal net passive flow |
| Economic rationale | Passive funds trade at the close |
| Forced participant | Index and passive funds |
| Assets affected | Cash equities |
| Direction of flow | Toward the imbalance |
| Timing | 15:50-16:00 ET |
| Evidence quality | MEDIUM |
| Known criticisms | Requires the exchange imbalance feed |
| Key references | market structure |

### J3. VIX ETP rebalancing

| | |
|---|---|
| Description | Daily rebalancing of VIX futures ETPs |
| Economic rationale | Contractual |
| Forced participant | VIX ETP sponsors |
| Assets affected | VIX futures |
| Direction of flow | With the VIX move |
| Timing | Close |
| Evidence quality | MEDIUM |
| Known criticisms | VIX futures not tradeable at any registered firm |
| Key references | practitioner |

### J4. Buyback blackout windows

| | |
|---|---|
| Description | Corporate buybacks pause before earnings |
| Economic rationale | Regulatory practice |
| Forced participant | Issuers |
| Assets affected | Equities |
| Direction of flow | Less support in blackout |
| Timing | Earnings season |
| Evidence quality | LOW |
| Known criticisms | Needs an earnings calendar; diffuse at index level |
| Key references | practitioner |

### J5. Margin-call / forced liquidation cascades

| | |
|---|---|
| Description | Leveraged holders forced to sell on losses |
| Economic rationale | Margin rules |
| Forced participant | Leveraged investors |
| Assets affected | All |
| Direction of flow | With the decline |
| Timing | Unpredictable onset |
| Evidence quality | HIGH ex post |
| Known criticisms | No ex-ante trigger |
| Key references | Brunnermeier & Pedersen 2009 |

**Coverage of the brief's categories:**

| Brief category | Mechanism(s) |
|---|---|
| A — leveraged ETF rebalancing | A1 |
| B — dealer gamma hedging | B1, B2 |
| C — dealer delta hedging | C1 |
| D — volatility-control funds | D1 |
| E — risk-parity rebalancing | E1 |
| F — CTA trend-following flows | F1 |
| G — index reconstitution | G1 |
| H — quarter-end rebalancing | H1, H2 |
| I — option expiration | I1 |
| J — other forced flows | J1–J5 |

**Asset coverage:**

| Instrument | How it is tested |
|---|---|
| ES, NQ | owned futures |
| SPY, QQQ | owned ETFs |
| RTY | IWM (2008+) and US2000/USD CFD (2016+) |
| YM | DIA (2008+) and US30/USD CFD (2016+) |

---

## Deliverable 2 — Tradeability filter

| Removed | Reason |
|---|---|
| C1. Dealer delta hedging: vanna and charm flows | needs dealer position estimates from options data Aurum does not hold; evidence is sell-side commentary |
| J1. Index futures quarterly roll | a calendar-spread flow with no outright directional prediction; futures firms forbid the overnight spread holding |
| J2. Closing-auction imbalance (MOC) | requires the exchange closing-imbalance feed, not held |
| J3. VIX ETP rebalancing | VIX futures are not tradeable at any registered firm |
| J4. Buyback blackout windows | requires a constituent earnings calendar, not held (P804) |
| J5. Margin-call / forced liquidation cascades | no ex-ante trigger: a forced flow that cannot be predicted is not a testable mechanism |
| E1. Risk-parity rebalancing | testable in principle, but weekly-to-monthly flows on two asset classes give roughly 200 events in 18 years and require overnight holding the futures firms forbid; kept in the ranking, below the cut |

B2 (0DTE gamma) is **folded into B1** as a regime prediction: four years
of history cannot stand alone.

**Shortlist (8 mechanisms, plus E1 tracked below the cut):**

| # | Mechanism | Futures prop firms (intraday only) | FTMO | FundedNext | Retail |
|---|---|---|---|---|---|
| A1 | LETF rebalancing | **yes** — trades into the close | yes (index CFDs) | yes (MES/MNQ) | yes |
| B1 | Dealer gamma | **yes** | yes | yes | yes |
| D1 | Vol-control | **yes** at the close; multi-day part no | yes | partly | yes |
| H2 | Month-end liquidity | partly (close window) | yes | partly | yes |
| I1 | Option expiration | partly (volatility, not direction) | yes | partly | yes |
| F1 | CTA flows | next-session only | yes | partly | yes |
| H1 | Balanced-fund rebalancing | no (two-asset, multi-day) | partly | no | yes |
| G1 | Index reconstitution | close only, ~5 days a year | yes | partly | yes |

---

## Deliverable 3 — Testable predictions

Each prediction is falsifiable and pre-registered with its direction in
`design.py`. Predictions marked **discriminating** tell this mechanism
apart from the others that share its price signature.

### A1. Leveraged & inverse ETF rebalancing

*Primary:* slope of r(close window) on r(day window), per instrument, predicted > 0

* **P1_dose**: E[r(close) x sign(r(day))] rises monotonically across trailing quintiles of |r(day)| (one pre-registered linear-trend test)
* **P2_cross_index** **(discriminating)**: slope(NQ, QQQ) > slope(ES, SPY): the Nasdaq-100 LETF complex is largest relative to its index (to be confirmed with acquired AUM before reading)
* **P3_timing** **(discriminating)**: slope(close) > slope(pre_close) > 0 = slope(placebo_midday); and the close window's share of daily ETF volume rises with |r(day)|
* **P4_half_day**: on early-close days the effect moves to the final 30 minutes before 13:00 (informational: ~55 days, below the cluster guard)
* **P5_era**: slope larger in 2017+ than in 2008-2009, when 3x funds were new; with AUM data, slope rises with Sum L(L-1) x AUM
* **P6_pressure** **(discriminating)**: the close-window move partly reverses by 10:00 next day (price pressure, not information)
* **Negative controls:** GC, SI, GLD, SLV, TLT: slope not > 0

### B1. Dealer gamma hedging (0DTE folded in as a regime)

*Primary:* the A1 slope, split by option-cycle position and by move sign; predictions are CONTRASTS

* **P1_cycle** **(discriminating)**: slope lower in the 5 sessions BEFORE monthly expiry (dealers long gamma, pinning) than in the 5 AFTER. LETF flow predicts no difference
* **P2_asymmetry** **(discriminating)**: slope larger when r(day) < 0 than when > 0 (dealers short downside gamma). LETF flow predicts symmetry
* **P3_0dte**: the S&P complex's slope changes after 2022-05-11 (daily SPX expiries) while GC's does not (informational: ~4 years)
* **P4_oi**: with purchased open-interest data, slope rises with estimated dealer short gamma (deferred)
* **Negative controls:** GC, SI (no index-option gamma)

### D1. Volatility-control fund rebalancing

*Primary:* slope of r(close window) and of r(full day) on the standardised change in 20-day realised volatility known at the PRIOR close, predicted < 0

* **P1_dose**: monotone in trailing quintiles of |dsigma|
* **P2_incremental** **(discriminating)**: dsigma predicts r(close) with r(day) held fixed (partial slope): separates D1 from A1
* **P3_era**: stronger 2015+ than 2008-2014 (reported growth of vol-control assets; informational)
* **P4_persistence**: the effect continues over the next 2-5 sessions (smoothing windows)
* **Negative controls:** GC, SI, TLT

### H2. Month-end liquidity demand

*Primary:* mean return over (a) the last 4 sessions before the final trading day of the month, predicted < 0, and (b) the final day through the 3rd session of the next month, predicted > 0; clusters are months

* **P1_quarter**: both effects larger at quarter- and year-ends
* **P2_close**: the pre-month-end weakness concentrates in the close window
* **P3_control**: absent in GC and SI
* **Negative controls:** GC, SI

### I1. Option-expiration effects

*Primary:* (a) intraday realised range on monthly-expiry Friday and the Thursday before, vs the same weekdays of non-expiry weeks, predicted LOWER (pinning); (b) expiry-week return, predicted > 0

* **P1_quarterly**: pinning stronger at quarterly witching
* **P2_control**: absent in GC and SI
* **Negative controls:** GC, SI

### F1. CTA trend-following flows

*Primary:* next-session return in the direction of the net number of the 20/50/100/200-day moving-average signals that flipped at the prior close, predicted > 0

* **P1_dose**: larger when more signals flip together
* **P2_transfer**: same sign in GC and SI (CTAs trade them: a TRANSFER test here, not a negative control)
* **Negative controls:** date-shifted signal flips (placebo)

### H1. Balanced-fund rebalancing

*Primary:* SPY minus TLT return over the final 5 sessions of the month against the month-to-date SPY minus TLT return at 5 sessions before month-end, predicted < 0

* **P1_quarter**: stronger at quarter-ends
* **Negative controls:** GLD-TLT (no policy weight)

### G1. Index reconstitution

*Primary:* INFORMATIONAL ONLY: close-window volume share on Russell reconstitution and S&P quarterly rebalance days. About 18 Russell events exist, far below the 100-cluster guard; no pass/fail claim can be made


**How the three close-window mechanisms are told apart:**

| Observation | A1 (LETF) predicts | B1 (gamma) predicts | D1 (vol-control) predicts |
|---|---|---|---|
| Up days vs down days | symmetric | stronger on down days | depends on Δσ, not on the day's sign |
| Days before vs after monthly expiry | no difference | weaker before expiry (pinning) | no difference |
| Yesterday's volatility change, holding today's move fixed | no effect | no effect | negative effect |
| Nasdaq vs S&P intensity | Nasdaq stronger (larger LETF complex relative to index) | depends on option open interest | S&P stronger (vol-control funds hold mostly S&P) |
| Next morning | partial reversal (price pressure) | partial reversal | continuation over days |
| Gold and silver | none | none | none |

---

## Deliverable 4 — Validation design (pre-registered)

**Common to every mechanism:**

| Element | Registration |
|---|---|
| Splits | discovery 2008-01-01–2016-12-31; validation 2017-01-01–2020-12-31; holdout 2021-01-01+. cells are judged on discovery; validation and holdout are each read once, at the end, and never used to choose |
| Instruments | primary ES.F, NQ.F, SPY, QQQ, IWM, DIA. IWM and DIA stand in for RTY and YM, which the vendor does not serve as futures (P817). ES.F and NQ.F 5-minute tape from 2008; ETFs 5-minute with volume from 2008 |
| Transfer | US2000/USD, US30/USD, SPX500/USD, NAS100/USD — CFDs from 2016; read on validation and holdout only; must show the primary sign |
| Negative controls | GC.F, SI.F, GLD, SLV, TLT — markets where the forced participant is absent or small; the mechanism predicts NO effect there |
| Resolution check | every primary ES/NQ cell is recomputed on the 1-minute tape (2016+); a sign change or a loss of more than half the effect fails the cell |
| Leakage | the predictor window ends at a bar boundary and the target window starts at that same boundary: the price at the boundary is the close of the last predictor bar, and no bar's high, low or close enters both; trailing percentiles only; early-close days detected from the tape and windows shifted to the actual close |
| Null | correlation-preserving date permutation: one random permutation of target dates, applied to every instrument at once, breaking the predictor-target link while keeping cross-instrument correlation; 1000 replicates, seed 903; statistic: maximum day-clustered t in the PREDICTED direction across the mechanism's primary family |
| Cluster guard | at least 100 session dates per cell |
| Pipeline placebo | before ANY real-data cell is read, the full pass/fail chain below is run on 200 permuted datasets. If more than 5% of them 'validate', the design is tightened and the change recorded as an amendment, BEFORE real data is read |
| Friction | P831 spread on the one-second tape; P833 stop-exit cost; the CLOSE-window spread is measured on P833's 11:00-16:00 one-second tape before any cell is read. Hurdle: the conditional mean return in the predicted direction, in basis points, over the cell's pre-registered 'strong signal' subset, must exceed one measured round trip, and remain positive at twice that cost |
| Global family | a claim that 'a forced-flow edge exists' must also clear the 95th percentile of the null maximum over ALL mechanisms' primary cells together (counted below), not only its own family's — **50 primary cells** |

**Pass criteria — all seven required for a mechanism to be called validated:**

1. a primary cell clears the 95th percentile of its mechanism family's null maximum on DISCOVERY
2. the same cell has the predicted sign with t >= 1 on VALIDATION and the predicted sign on HOLDOUT
3. at least two of the mechanism's discriminating predictions hold (one-sided p < 0.05 each, pre-registered direction)
4. every negative control and placebo window shows no effect (t < 2 in the predicted direction)
5. the friction hurdle is met
6. the transfer instruments show the predicted sign
7. the 1-minute resolution check holds for ES/NQ

**Per mechanism:**

| Mechanism | Primary cells (family) | Dose-response test | Placebo | Negative control | Transfer | Out-of-sample |
|---|---|---|---|---|---|---|
| A1. Leveraged & inverse ETF rebalancing | 6 | quintiles of trailing \|r(day)\|; AUM form once acquired | midday window; date permutation | GC, SI, GLD, SLV, TLT | CFDs 2016+ | validation + holdout, CFD transfer |
| B1. Dealer gamma hedging (0DTE folded in as a regime) | 6 contrasts | expiry-cycle position; open interest (deferred) | date permutation | GC, SI | Nasdaq ↔ S&P complex | validation + holdout |
| D1. Volatility-control fund rebalancing | 6 | quintiles of trailing \|Δσ\| | date permutation | GC, SI, TLT | CFDs 2016+ | validation + holdout |
| H2. Month-end liquidity demand | 12 | quarter- and year-end vs other months | date permutation (months) | GC, SI | CFDs | validation + holdout |
| I1. Option-expiration effects | 12 | quarterly vs monthly expiry | matched non-expiry weekdays | GC, SI | CFDs | validation + holdout |
| F1. CTA trend-following flows | 6 | number of signals flipping | date-shifted flips | — | GC, SI (CTAs trade them) | validation + holdout |
| H1. Balanced-fund rebalancing | 2 | quarter vs month | GLD−TLT | — | QQQ−TLT | validation + holdout |
| G1. Index reconstitution | 0 (informational) | — | — | — | — | unpowered: ~18 events |

---

## Deliverable 5 — Capital-acquisition score

Research value = P(edge) × P(validation) × P(tradeability) × P(capital-acquisition fit), where:

- P(tradeability) = P(survives friction) × P(fits futures prop firms);
- P(capital-acquisition fit) = P(repeat payouts | validated).

"Now" multiplies by P(testable immediately with owned data). Every input is a judgement; the products and ranking are computed.

| Rank | Mechanism | P(edge) | P(friction) | P(validation) | P(prop fit) | P(repeat payouts) | P(test now) | **Research value** | Value now |
|---|---|---|---|---|---|---|---|---|---|
| 1 | A1. Leveraged & inverse ETF daily rebalancing | 0.50 | 0.60 | 0.45 | 0.95 | 0.55 | 0.95 | **0.0705** | 0.0670 |
| 2 | B1. Dealer gamma hedging (intraday) | 0.40 | 0.55 | 0.30 | 0.95 | 0.40 | 0.80 | **0.0251** | 0.0201 |
| 3 | D1. Volatility-control / target-vol funds | 0.40 | 0.60 | 0.30 | 0.80 | 0.40 | 0.90 | **0.0230** | 0.0207 |
| 4 | H2. Month-end liquidity demand ('dash for cash') | 0.45 | 0.70 | 0.20 | 0.70 | 0.25 | 0.95 | **0.0110** | 0.0105 |
| 5 | I1. Option expiration effects | 0.30 | 0.70 | 0.20 | 0.60 | 0.25 | 1.00 | **0.0063** | 0.0063 |
| 6 | F1. CTA trend-following flows | 0.30 | 0.60 | 0.20 | 0.50 | 0.30 | 0.90 | **0.0054** | 0.0049 |
| 7 | H1. Quarter-end (and month-end) balanced-fund rebalancing | 0.45 | 0.75 | 0.12 | 0.60 | 0.15 | 0.90 | **0.0036** | 0.0033 |
| 8 | G1. Index reconstitution and rebalancing | 0.35 | 0.50 | 0.10 | 0.80 | 0.10 | 0.85 | **0.0014** | 0.0012 |
| 9 | E1. Risk-parity rebalancing | 0.25 | 0.70 | 0.08 | 0.40 | 0.15 | 0.70 | **0.0008** | 0.0006 |

**Why the scores fall where they do.**

* **Validation probability is governed by event count.**
  - A1, B1 and D1 produce a signal every session: about 2,250 discovery
    days.
  - H2 and I1 produce one a month: about 108 discovery clusters, barely
    above the guard.
  - H1's quarterly form and G1 fall below the guard entirely.
  - Frequency is not a preference here; it is the arithmetic of power
    (P902: years needed = (t ÷ Sharpe)²).
* **Repeat-payout probability is governed by frequency and venue.** A
  daily, intraday mechanism fits the P900 futures-firm playbook. A
  monthly one cannot keep a funded account alive between events.
* **A1's edge probability is the highest because its forced trade is
  the most certain.** The trade's size is arithmetic, not an estimate.
  The open question is only whether it moves price after offsetting
  flows (the Ivanov & Lenkey criticism).

---

## Deliverable 6 — Final decision

**TOP 1:** A1. Leveraged & inverse ETF daily rebalancing

**TOP 3:** A1. Leveraged & inverse ETF daily rebalancing, B1. Dealer gamma hedging (intraday), D1. Volatility-control / target-vol funds

**TOP 5:** A1. Leveraged & inverse ETF daily rebalancing, B1. Dealer gamma hedging (intraday), D1. Volatility-control / target-vol funds, H2. Month-end liquidity demand ('dash for cash'), I1. Option expiration effects

### 1. A1 — Leveraged & inverse ETF daily rebalancing

* **Why it ranks here:** The forced trade is exact arithmetic, every session, into the close. All primary predictions are testable on owned data. It discriminates itself from gamma and vol-control by symmetry, the expiry cycle and the cross-index ordering. It fits the futures-firm playbook (MES/MNQ, flat at the close).
* **What could invalidate it:** No positive slope in ES/NQ on discovery. Or the slope is asymmetric (stronger on down days: gamma, not LETF). Or it is absorbed by Δσ (vol-control). Or GC/SI show the same slope (generic close momentum, no forced participant). Or the close-window effect does not exceed one measured round trip.
* **Required datasets:** Owned: ES/NQ 5m + 1m, SPY/QQQ/IWM/DIA 5m with volume, GC/SI/GLD/SLV/TLT controls. To acquire: daily LETF shares outstanding × NAV (public issuer data) for P2 confirmation and P5's AUM form.
* **Estimated research duration:** 1–2 weeks: pipeline placebo first (2–3 days), primary and discriminating cells (3–4 days), AUM acquisition and P5 (2–4 days).
* **P(becomes a genuine payout engine):** 0.071 = 0.50 × 0.60 × 0.45 × 0.95 × 0.55 (edge × friction × validation × prop fit × repeat payouts)

### 2. B1 — Dealer gamma hedging (intraday)

* **Why it ranks here:** Strong peer-reviewed evidence that hedging demand drives intraday momentum. Shares A1's harness, so it costs little extra. The asymmetry and expiry-cycle contrasts are cheap and decisive.
* **What could invalidate it:** Without open-interest data the gamma sign is unobserved, so only contrasts are testable. If the contrasts are null, B1 cannot be told apart from noise. 0DTE history is too short to stand alone.
* **Required datasets:** Owned for P1–P3 (calendar from dates); CBOE open interest (paid) for P4.
* **Estimated research duration:** +1 week on top of A1; +2–3 weeks if open-interest data is bought.
* **P(becomes a genuine payout engine):** 0.025 = 0.40 × 0.55 × 0.30 × 0.95 × 0.40 (edge × friction × validation × prop fit × repeat payouts)

### 3. D1 — Volatility-control / target-vol funds

* **Why it ranks here:** Mechanical rule (exposure ∝ 1/σ), signal computable from owned prices, daily. P2 (incremental to A1) is the cleanest separation test in the programme.
* **What could invalidate it:** AUM unobserved and practitioner-sourced. If Δσ adds nothing once r(day) is held fixed, D1 is not separately real. The multi-day part does not fit intraday-only firms.
* **Required datasets:** Owned.
* **Estimated research duration:** ~1 week, sharing the A1 harness.
* **P(becomes a genuine payout engine):** 0.023 = 0.40 × 0.60 × 0.30 × 0.80 × 0.40 (edge × friction × validation × prop fit × repeat payouts)

### 4. H2 — Month-end liquidity demand ('dash for cash')

* **Why it ranks here:** Peer-reviewed mechanism (institutional cash needs) and owned data.
* **What could invalidate it:** ~108 discovery clusters, barely above the guard. Turn-of-month is among the most-mined calendar effects. A multi-day window fits futures firms only through the close window.
* **Required datasets:** Owned.
* **Estimated research duration:** ~1 week.
* **P(becomes a genuine payout engine):** 0.011 = 0.45 × 0.70 × 0.20 × 0.70 × 0.25 (edge × friction × validation × prop fit × repeat payouts)

### 5. I1 — Option expiration effects

* **Why it ranks here:** Calendar computable; pinning is documented for single stocks.
* **What could invalidate it:** Index-level pinning is weak. Its cleanest prediction is about volatility, not direction, which is hard to monetise at a futures firm.
* **Required datasets:** Owned.
* **Estimated research duration:** ~1 week.
* **P(becomes a genuine payout engine):** 0.006 = 0.30 × 0.70 × 0.20 × 0.60 × 0.25 (edge × friction × validation × prop fit × repeat payouts)

**Execution note.** A1, B1 and D1 share one predictor window, one
target window and one harness. They are run as **one study** of about
three weeks, so that a positive close-window result is attributed to a
forced participant rather than reported as "close momentum".

**Relation to P902.** P902 put this direction's payout-engine
probability at about 0.08. With the venue fit now set at 0.95 and repeat
payouts at 0.55 it is 0.071. It remains the largest on the list, and
it remains small: the honest expectation is that the study ends in a
clean, informative negative. A clean negative is still worth having:
it closes the forced-flow family with the same rigour P834 closed ORB.

---

## Reproduction

```
apps/core/scripts/research/p903/mechanisms.py   inventory, filter, scores, research value, ranking
apps/core/scripts/research/p903/design.py       the pre-registration (committed c6e6cc3, before any measurement)
apps/core/scripts/research/p903/writeup.py      generates this document
```
