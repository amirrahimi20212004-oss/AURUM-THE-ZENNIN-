# Options Volatility Stage 0: Frozen Specification (v1.0, 2026-11-12)

**Authority.** Owner message "AURUM — OPTIONS VOLATILITY STAGE 0 PREPARATION". $0. Nothing purchased.

**MMF status (unchanged):** forecasting skill demonstrated, economic value unproven.

**What Stage 0 is.** An **outcome-blind economic-necessity screen**. It asks one question: *even if MMF's predictive
distribution were exactly right, could a 10:00 QQQ same-day-expiry options rule earn an edge that survives realistic
costs and that a later Stage 1 test on these dates could detect?*
* If not, the route is closed without looking at any option outcome.
* If so, only a Stage 1 *design* follows, which needs separate approval.

**What Stage 0 is not.** It does not test the variance risk premium, MMF's information beyond implied volatility, or
any P&L. No price after 10:03 ET is purchased or read.

## 1. Instrument and expiry conventions (owner item 1)

**Census source.** Free Databento symbology (`expiry_census.py` → `expiry_census.json`; `nq_weekly_roots.json`).

| | QQQ options (OPRA), **selected** | NQ options on futures (CME), *not selected* |
|---|---|---|
| Same-day expiries by year | 2013 (from April): 30 Fridays + 9 Saturday-dated monthlies + quarter-ends. 2014: 39 + 12 + others. 2015: 48 Fridays. 2016: 51. 2017–2020: 49–51 per year. 2021: 50 Fridays + 32 Mondays + 37 Wednesdays. **Only standard `QQQ` roots exist (no adjusted deliverables)** | Friday weeklies `QN1`–`QN4`, end-of-month `QNE`, from 2012; Monday/Wednesday `Q1A`/`Q1C` in the 2021 sample, not in 2019. **Exact dates need paid definitions** (weekly roots do not encode the date) |
| Last trading day | The expiry date. Saturday-dated monthlies (until 2015-01) trade last on the **Friday** before | Expiry Friday, per contract definitions (to be purchased if ever used) |
| Expiry time and settlement | Trading in expiring series ends **16:00 ET**. American style, **physical delivery of 100 shares**, OCC exercise-by-exception on the 16:00 close. Holders may submit exercise instructions after the close, so assignment risk on near-the-money shorts is real | Options on the quarterly E-mini future. An in-the-money weekly exercises into a **futures position**. Expiry time per CME rules (to verify from definitions) |
| Underlying | QQQ ETF (tracks the Nasdaq-100; ratio to NQ about 1 : 40.8) | The quarterly NQ future (the MMF front outside roll windows) |
| Why selected / not | Deep, penny-wide near-money markets; OSI symbols carry the expiry and strike, so no definitions are needed; exact quote $0.023 | Thin near-money markets in 2012–2016; exact dates need definitions; exercises into a futures position |

**Window.** **2013-04-01 → 2016-12-30**, the overlap of OPRA cbbo-1m coverage (from 2013-04-01) with frozen MMF T2
out-of-sample forecasts.

**Eligible dates.**
* An eligible date has an MMF forecast and a QQQ series whose last trading day is that date.
* There are **169 dates** in **160 calendar weeks**, all **independent** (one structure per date): 2013 34, 2014 44,
  2015 46, 2016 45. That is 155 Fridays plus 14 quarter-end or holiday-shifted days.
* None has two same-day expiries.
* 2014-12-31 (the vendor gap) is excluded because MMF has no forecast for it.
* Roll-window Fridays are excluded by MMF eligibility.

**Contracts.** Every listed strike within ±6% of an ex-ante centre (the NQ futures price at 10:00 ÷ 40.8), calls and
puts: **7,844 contracts** in total, a median of 24 strikes per date (minimum 10).

**DEV 2017–2021 (Stage 1 planning only):** 327 same-day-expiry dates.

## 2. Mapping MMF's target to option-implied variance (owner item 2)

**Quantities.**
* **MMF T2** = Σ of 72 five-minute squared log returns of the NQ front from 10:00 to 16:00: **total** (not
  annualised) P-measure realised variance.
* The **same-day option** at its 10:01 entry state prices the Q-distribution of log(S₁₆:₀₀ / F₁₀:₀₁) over **exactly
  the remaining interval**.
* Both are total variances over the same clock interval, so **no annualisation or day-count is used**. Black–Scholes
  is written in total-variance form v = σ²τ, with r = q = 0 over 6 hours.

**Alignment adjustments (frozen).**
1. Remaining-life scaling: MMF variance × 359/360 (10:01 → 16:00).
2. Underlying: QQQ and NQ intraday log returns have the same variance up to tracking noise. This is an **assumption,
   disclosed**; the ratio is about 1 : 40.8, and the NQ/QQQ basis does not change over 6 hours.
3. **Measure difference.** Implied = E_Q, MMF = E_P. Their gap *is* the volatility risk premium plus MMF's error;
   Stage 0 does not separate them (see §5).
4. **Two implied measures, never mixed.**
   * Straddle-implied v_BS: the total variance that prices the ATM straddle. It prices E|move| and so carries a
     Jensen effect.
   * Model-free v_MF: a CBOE-style strip over the quoted ±6% band. It is truncated, so it is a lower bound on
     E_Q[QV].
   * The trading rule never uses either directly. It values the actual structures under the MMF predictive
     distribution, so each forecast is compared with the payoff it prices.

## 3. Data: synchronisation and executability (owner item 3)

**Data.** OPRA `cbbo-1m`: the consolidated NBBO (bid, ask and displayed sizes across exchanges), sampled per minute,
for exactly the 7,844 requested OSI symbols, **09:58–10:03 ET only**.

**Synchronisation.** The entry state is the last record at or before **10:01:00 ET**: the first executable minute
after the 10:00 forecast. All legs and the forward come from the same state, so they are synchronised by construction.
* Forward: put–call parity at the three strikes nearest the money. **No QQQ share data is needed.**
* Contract identity: from the OSI symbol, multiplier 100; non-standard roots are excluded. **No definitions are
  needed.**
* NQ futures at 10:00 (held) is used only to locate strikes ex ante.

**Executability.** A quote is usable only if it is non-crossed, ask > bid, both sizes ≥ 1 and the price is plausible.
A date is usable only if ≥ 5 strikes have both a call and a put quote and the structure's legs exist. Fills are at the
bid (sell) and the ask (buy). The displayed size limits a unit to 1 contract per leg.

**Outcome isolation.** `load_quotes` refuses any record at or after 10:03 ET. The purchase window ends at 10:03.

**Not in Stage 0.** Exit quotes at 15:55 and the 16:00 close. They are outcomes, reserved for Stage 1.

## 4. Costs, settlement, margin, hedging (owner item 4)

| Item | Base | Stress |
|---|---|---|
| Spread | Pay the full quoted half-spread on every leg at entry | same |
| Exit spread (15:55, not observed in Stage 0) | = entry half-spread | 1.5 × entry half-spread |
| Commission, exchange, ORF and OCC fees | $0.70 per contract per leg per side | $1.00 |
| Settlement and exercise | **Every position is closed at 15:55.** No position is held into the 16:00 close, the exercise window or after-hours assignment | same |
| Margin and capital | Iron fly: defined risk = (wing − credit) × 100 per unit (Reg-T); long straddle: premium paid | same |
| Hedging | **None.** Static structures, delta-neutral at the money at entry. Delta-hedging adds rules and costs and is out of scope | same |

**Deployment constraints (disclosed).**
* An options-approved securities account is needed, with spread permission, and pattern-day-trader minimum equity of
  $25k for 0DTE round trips.
* **Futures prop-firm accounts generally do not permit options.** This route is therefore *not* deployable in the
  prop-firm framework (to be confirmed per firm). Naked short options are never considered deployable.

## 5. VRP versus incremental MMF information (owner item 5)

| Component | Definition | Where it is measured |
|---|---|---|
| **Normal VRP** | Edge of selling (or buying) the structure on **every** date, regardless of any forecast | Stage 0: the believer upper bound of the unconditional rules ("UB_unconditional_best"). Stage 1: the realised P&L of always-sell |
| **Incremental MMF information** | Edge of the MMF-conditioned rule **beyond** the best unconditional rule, and **beyond the same rule driven by EWMA** | Stage 0: `z_incremental` and UB(MMF) against UB(EWMA). Stage 1: an encompassing regression of log RV on log IV and log MMF, plus economics against unconditional, EWMA and matched-frequency random selection |

## 6. The feasibility rule (owner item 6; replaces "cost ≤ 6% of premium")

**Believer model** (per date, per forecast source f ∈ {MMF M4, EWMA M2}).

*Remaining variance draws:* V = f × 359/360 × ρ, with ρ drawn from that source's **empirical** out-of-sample ratios
y/f for 2012-11 → 2016-12, leaving out the date's own calendar week:
* MMF: sd of log ratio 0.547;
* EWMA: 0.711;
* tails kept empirical, with no lognormal assumption.

This is the forecast's own uncertainty. The ratios are already-reported *forecasting* outcomes, not option outcomes;
being in-window, they are mildly optimistic, which is an upper-bound bias.

*Path and P&L:*
* S₁₅:₅₅ = F·exp(−V₁/2 + √V₁·Z), with V₁ = V·354/359.
* Legs valued at 15:55 by Black–Scholes on the remaining V·5/359.
* P&L per structure = entry cash at bid/ask + exit value − exit half-spread − fees.

**Structures (owner item 7).**

| Structure | Role | Legs |
|---|---|---|
| **IFLY** | Short volatility, **defined risk** (primary) | Sell the ATM call and put at K₀ (nearest the parity forward); buy wings at the strikes nearest K₀ ± 1.5 straddle-implied s.d. (fixed a priori) |
| **LSTR** | Long volatility, defined risk | Buy the ATM straddle |
| **SSTR** | Naked short straddle | **Descriptive only; never eligible for trading or deployment** |

**Frozen rule.** On each usable date, take the structure (IFLY or LSTR) with the higher believer-expected net P&L if
it is > 0; otherwise no trade. One unit. No threshold is fitted.

**Statistics.**

| Statistic | Definition |
|---|---|
| UB | Σ over traded dates of believer-expected net P&L |
| SE | √Σ believer P&L variance over traded dates |
| z_UB | UB / SE |
| z_incremental | (UB − max(UB of always-IFLY, UB of always-LSTR, 0)) / SE |

**GO to a Stage 1 design only if every gate passes.**

| Gate | Requirement | Rationale |
|---|---|---|
| G1 data | Usable dates ≥ max(100, 60% of 169) | Enough dates for any later estimate |
| G2 detectability | z_UB ≥ 2.487 at base costs | Even if MMF were exactly right, Stage 1 on these dates would have ≥ 80% power at one-sided 5%. If an *upper bound* is undetectable, the real (smaller) edge is too |
| G3 cost robustness | UB > 0 at stress costs | Survives 1.5× exit spread and $1.00 fees |
| G4 beyond VRP | z_incremental ≥ 2.487 | MMF timing must add a detectable edge beyond selling or buying every day |
| G5 beyond EWMA | UB(MMF) > UB(EWMA) | The edge must come from MMF's skill, not any forecast |

**Necessary, not sufficient.** A GO only means Stage 1 *could* be informative. Implied volatility may already contain
MMF's information, in which case the real edge is about 0. A NO-GO closes direct volatility trading for this
instrument and horizon.

**Reported, not gated:**
* the distribution of log(v_BS/f) and log(v_MF/f);
* corr(log v_BS, log f);
* round-trip cost as a share of the iron fly's maximum loss and credit;
* trade counts by side;
* the naked straddle's believer mean;
* the Friday-only subset.

## 7. Counts, power context and purchase (owner items 8–10)

**Samples.** 169 independent dates and 7,844 contracts (§1). Stage 1's later sample: these 169 dates, plus 327 DEV
dates (development only), plus VAL 2022–2023 (owner unlock).

**Exact quote** (`eligible_and_quote.json`; free metadata, 0 errors): **$0.0229** for 169 requests and 153,520
records (largest single request $0.00023).

**Proposed maximum purchase: $0.10** (about 4× the quote, to absorb re-quote drift). `fetch_stage0.py` refuses above
min(cap, owner-confirmed credit, owner-confirmed monthly allowance). One attempt per request, no retries, write-once.
Raw data stays in `/home/user/aurum_data`.

**Licensing (to confirm before purchase):**
* Databento historical terms: internal research use, no redistribution or display.
* OPRA subscriber terms for historical data (professional/non-professional status).
* No raw quotes are committed.

**Tests.** `tests/test_stage0.py`, 11 synthetic tests, all passing:
* inversion and parity;
* model-free strip;
* the outcome-isolation guard;
* zero believer edge when the market prices the believer's own distribution;
* the side follows implied against forecast;
* costs reduce the edge;
* defined against undefined risk;
* the gates;
* expiry conventions;
* end-to-end fair and rich markets.

**Freeze.** `FREEZE_RECORD_STAGE0.json` (SHA-256 of every Stage 0 file and of the frozen MMF forecast file).
`fetch_stage0.py` and `run_stage0.py` refuse if any hash differs.
