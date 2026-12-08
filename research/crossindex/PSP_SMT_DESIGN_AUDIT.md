# NQ/ES Relative-Strength Divergence (PSP / SMT): Design and Data-Availability Audit (2026-11-16)

**Authority.** Owner message "AURUM — NQ/ES RELATIVE-STRENGTH DIVERGENCE AUDIT". Design only, $0.

**What was not done.**
* No backtest, no outcome analysis, no purchase, no download, no protected data.
* No frozen experiment touched.
* The only external calls were free LSE Data 3.0 **catalogue/estimate metadata** endpoints (`/usage`, `/markets`,
  `/pairs`, `/estimate`); no candles were fetched.

**Source of the concepts.** The trading transcript supplied by the owner (quoted in the request).
* The concepts are treated as **measurable relative-strength hypotheses**, not as evidence of "smart money" or
  manipulation.
* The names PSP and SMT are the material's labels; nothing here endorses its interpretation.

## 1. Data availability

| Item | Status |
|---|---|
| **ES held by Aurum?** | **No.** Every market-data file in `/home/user/aurum_data` is NQ (NQ.FUT 1m 2010-06 → 2016-12; NQ.c.0 1m 2017-04 → 2021-12; LSE NASDAQ100 1m 2017-04 → 2026-11, 2022+ protected; NQ mbp-1 windows; QQQ option snapshots) |
| **Free ES source (verified by metadata only)** | **LSE Data 3.0 free plan**, `futures/SP500` ("S&P 500 Futures", pair 9000000001). 1-minute candles **2017-04-02 → 2021-12-31: 1,653,474 rows, about 58 MB**, against 1,650,641 rows for `NASDAQ100` over the same window (near-identical coverage). Hourly: 27,783 vs 27,739 rows. **No data before 2017-04** ("no stored candles"). Within the free plan (2.5 M rows per export; 12.5 GiB/week; usage today 0). Also listed: `MICROSP500`, `MICRONASDAQ100`, `DOW`, `RUSSELL2000`, `US10Y`, … |
| Paid alternatives (not requested) | Databento CME `ES.c.0` 1m: about $6.02 (2017–2021) and about $8.52 (2010–2017), from earlier quotes in `news_history_quotes.json`. CME-grade and roll-transparent. Needed for any independent 2010–2016 confirmation, together with the held NQ.FUT file |
| Instruments / contracts | LSE series are **vendor continuous** futures (roll method to verify; the existing exports were requested with `adjusted=1`, i.e. back-adjusted). NQ and ES share the H/M/U/Z quarterly cycle and third-Friday expiries, so vendor rolls should coincide; this **must be verified** |
| Timestamps / sessions | LSE minute bars are loaded ET-sessioned by `two_model/src/data.py` (18:00 ET trading-day boundary; DST handled by the ET conversion). Earlier Aurum work found LSE tape ≠ CME tape for *trade signing* (OF-F0). LSE *bars* were adequate for price-structure tests but were never cross-checked against CME for ES |
| Known gaps | 2017-Q1 is absent from both LSE series (they start 2017-04-02). Exchange holidays and early closes appear as short or missing hours |
| Protected | LSE 2022+ (both instruments, by the existing policy extended to ES) |

**Conclusion.** A synchronised **NQ + ES 1-minute dataset for 2017-04 → 2021-12 can be obtained free**. Downloading it
requires separate owner approval. Nothing earlier exists free.

## 2. Precise definitions (proposed; to be frozen before any data)

| Element | Definition |
|---|---|
| Candle timeframe | **Hourly**, as in the material. Clock-hour candles in exchange time, built identically for both instruments from each instrument's own 1-minute bars. Alternative RTH-anchored hours (09:30–10:29 …) are a pre-declared sensitivity, not a second primary |
| Candle validity | An hour is valid for an instrument only if ≥ 50 of its 60 minute bars exist (or ≥ 80% of a shortened hour). Both instruments must be valid for the same hour; otherwise the hour is excluded (logged) |
| Bullish / bearish | Bullish: close > open. Bearish: close < open |
| Doji | close = open (exact tick equality) is **neither**. A doji in either instrument means **no PSP** for that hour. Tick sizes differ (NQ 0.25 on about 10,000 ≈ 0.25 bp; ES 0.25 on about 3,500 ≈ 0.7 bp), so ES dojis are more frequent; the rate is reported |
| **PSP** at hour t | Both candles valid and non-doji, with opposite colours. The *PSP-strong* index is the bullish one |
| Corresponding extremes | Each instrument's own high and low of hours t − 1 and t, in its own prices (no cross-instrument price mapping needed) |
| Break | **Strict**: low_t < low_{t−1} (or high_t > high_{t−1}). **Equality = not broken ("protected").** |
| **SMT** at hour t | Exactly one index strictly breaks its previous-hour low while the other does not (bearish-side SMT), or exactly one strictly breaks its previous-hour high while the other does not (bullish-side SMT). Both or neither breaking means no SMT. If both a low-SMT and a high-SMT occur in the same hour (outside bars), the hour is ambiguous and excluded. The *SMT-strong* index is the one that **protected** its extreme on the low side, or that **made** the break on the high side (relative strength; to be fixed in the spec) |
| **PSP + SMT (combined)** | PSP at hour t **and** SMT at hour t + 1, on **immediately consecutive valid hours within the same trading session**. No gap, and not spanning the 17:00–18:00 ET halt, a weekend or a holiday. **Aligned** combined signal: PSP-strong = SMT-strong (the transcript's example). Non-aligned cases are reported separately |
| Decision time | The close of hour t + 1 (SMT) or of hour t (PSP alone), so every input is known at that moment |
| DST | All hours are defined on the exchange clock (ET/CT; both shift together). The DST-change weekends are excluded from consecutive-hour logic if a session boundary is affected |
| Rolls | Hours spanning a vendor roll (back-adjustment step) in either instrument are excluded. A "roll week" flag is used as a control. On CME data: same-contract rule for both instruments, as in H-FOMC-IND |
| Missing bars | Never forward-filled across a whole hour. Minute gaps within an hour are allowed only under the ≥ 50/60 rule |

## 3. Research design (separately for PSP, SMT, PSP + SMT)

**Predictions**

| Signal | Relative-strength prediction (primary) | Absolute-direction prediction (secondary) |
|---|---|---|
| PSP | Over the next H hours, the beta-hedged relative return R_rel = r_strong − β_t · r_weak > 0, where β_t is the trailing 20-session hourly regression slope (point in time) | Both indices move in the strong index's PSP colour direction |
| SMT | R_rel > 0 for the SMT-strong index | Low-side SMT predicts an up move (a failed low in one index = bullish divergence); high-side SMT predicts down |
| PSP + SMT (aligned) | R_rel > 0, and larger than for PSP or SMT alone (the material's "stronger indication") | As SMT |

* **Horizons:** H ∈ {1, 4} hours, plus to the session close. Fixed a priori, with no horizon search. **One primary:**
  combined aligned, relative, H = 1 hour.
* **Baselines:** unconditional R_rel and absolute returns at the same hour of day; **matched-frequency random hours**
  (same hour-of-day distribution).
* **Placebos:**
  * a time-shifted ES series (ES candle from hour t − 24h paired with NQ hour t), which breaks the synchronisation but
    keeps the marginal distributions;
  * role-reversed signals (predicting the weak index);
  * an **NQ-only sweep control**: NQ breaks its previous-hour low, *regardless of ES*. This tests whether the ES
    condition adds anything beyond NQ's own previous-candle sweep, which is the rejected sweep family.
  * **Magnitude-matched control**: hours with the same |relative return| but without the PSP colour pattern. This
    tests whether the *pattern* matters beyond the spread move it selects.

**Confounders.**
* **Beta and volatility asymmetry (mechanical).**
  * NQ has the higher beta and volatility, so in a falling hour NQ breaks its previous low more often, and the raw
    SMT rule labels ES "stronger" in down moves and NQ "stronger" in up moves by construction.
  * Controls: (i) the beta-hedged R_rel outcome; (ii) reporting SMT-strong identity by market-direction state;
    (iii) a volatility-scaled-extreme variant as a pre-declared sensitivity.
* **Sector composition.** Tech-specific news (earnings seasons, rate sensitivity of long-duration growth stocks)
  creates genuine NQ–ES divergence. Earnings-season and rate-move (US10Y) flags are descriptive controls.
* **Generic spread momentum or reversal.** PSP selects hours where the NQ–ES spread moved, so any effect may simply be
  hourly spread autocorrelation. The magnitude-matched control isolates this.
* **Microstructure.** Different tick sizes mean more ES equalities and dojis. Asynchronous last trades at minute and
  hour closes also matter.
* **Session.** Globex overnight hours are thin. Signals are reported by RTH / overnight; **the primary is RTH hours
  only**.

## 4. Economic interpretation

**What NQ–ES divergence can reflect:**
* sector-specific information (technology vs the broad market);
* relative order flow (e.g. sector-ETF or single-stock flows feeding index arbitrage);
* rate and duration sensitivity;
* beta and volatility differences;
* **noise**, most likely in most instances: with hourly return correlation about 0.9–0.95, opposite-colour hours
  arise by chance alone (see §5).

**What it cannot reveal.** It **does not reveal "smart money"**: price divergence alone cannot identify who traded or
why, and nothing here infers institutional intent.

**Plausible mechanisms:**
* *Relative-strength persistence* (cross-index momentum at hourly horizon) if sector information diffuses gradually.
* Alternatively *relative reversal* if divergences are liquidity-driven.

**Prior.** Literature on ES–NQ lead-lag shows dominance at seconds (index arbitrage / HFT). There is no specific
evidence of hourly predictability from these patterns. **Low to moderate.**

## 5. Statistical design

**Expected event rates** (analytic, *assumptions to be measured outcome-blind before freezing*).
* For bivariate-normal hourly returns with correlation ρ, P(opposite signs) = arccos(ρ)/π: **ρ = 0.93 → 12%;
  ρ = 0.90 → 14%**.
* RTH: about 1,180 sessions × about 6.5 hours, so roughly 7,700 hours → about 900–1,100 PSPs.
* Assuming an SMT disagreement rate of about 15–25% on the next hour, aligned **PSP + SMT ≈ 1.5–3% of hours → about
  110–230 RTH events** (Globex about 400–800).

**Independence.**
* Events cluster within days, so the effective n is closer to the number of distinct event-days. Inference must be
  day-clustered (session block bootstrap).
* Overlapping H = 4 windows need HAC.

**Power (assumptions).**
* Hourly beta-hedged residual s.d. ≈ σ_NQ · √(1 − ρ²) ≈ 35 bp × 0.37 ≈ **13 bp** per hour. Absolute hourly s.d.
  is about 25–35 bp.
* Combined RTH, n ≈ 150 (effective): relative SE ≈ 1.1 bp → MDE (80%) ≈ **2.7 bp**; absolute SE ≈ 2.5 bp → MDE ≈ 6 bp.
* PSP alone (n ≈ 1,000): relative MDE ≈ 1 bp.
* **The test is well powered relative to the cost hurdle** (§6). It can decisively exclude economically meaningful
  effects.

**Multiple testing.**
* The natural grid (3 signals × 2 directions × 3 horizons × 2 sessions × 2 candle anchorings = 72) is a severe
  garden of forking paths.
* **One primary** (combined aligned, relative, H = 1 h, RTH, clock hours).
* Holm across a fixed secondary family (≤ 6: PSP-alone and SMT-alone relative at H = 1; combined absolute at H = 1;
  combined relative at H = 4; …). Everything else is descriptive.

**Data roles.**
* DEV 2017-04 → 2021-12: free LSE NQ + ES. NQ was explored for other questions; ES and every cross-index rule were
  **never seen**. It can serve as the *first* test, but a positive result needs independent confirmation.
* **Independent confirmation:** 2010–2016 (held CME NQ.FUT + about $8.52 CME ES, separate approval) or 2022+
  (protected).

## 6. Execution feasibility

**Relative-strength expression.** Long the strong / short the weak, beta- and dollar-neutral.
* Notionals: NQ $20/pt (about $200k at 10,000), ES $50/pt (about $175k at 3,500).
* **Micros** (MNQ $2, MES $5) allow finer ratios.
* CME SPAN gives inter-commodity margin offsets for NQ/ES. The legs are executed separately (no tight listed
  ratio-spread market assumed).

**Costs (round trip, both legs).**
* NQ about 0.725 pts ≈ 0.7 bp; ES about 1 tick per side + fees ≈ 0.6 pt ≈ 1.7 bp. Total **≈ 2.5–3.5 bp base**,
  about 5 bp stress; higher with micros.
* **Break-even.** Mean edge = IC × σ_rel, so with σ_rel ≈ 13 bp/h, a **1-hour** hold needs an information coefficient
  of about **0.2–0.25**. That is implausibly high; typical intraday ICs are 0.02–0.05.
  * At H = 4 h (σ ≈ 26 bp) the hurdle is IC ≈ 0.1; held to the session close it is about 0.05–0.07.
* **Absolute-direction trading** (one leg): about 1.7–2 bp against 25–35 bp/h, so a break-even IC of about 0.06 at 1 h.
  That is still high, and the closest relative (the NQ-only previous-level sweep) was rejected.

**Prop-firm fit.** Multiple index futures are generally allowed. Hedged or offsetting positions are sometimes
restricted (to verify per rulebook).

## 7. Overlap audit

* **No previous Aurum experiment used ES or any cross-index condition.** A registry and code search for SMT, PSP,
  cross-index, intermarket, ES.c.0 and SP500 finds only the rebalancing design's mention of the S&P 500 (as a
  bond/equity benchmark).
* **Related but not equivalent prior work:**
  * NQ-only sweeps of previous levels (Model A, AV2: prior-day, overnight and 60-min levels, **not** previous-hour
    candles): NEG;
  * NQ-only failed auctions (Model B): NEG;
  * opening-drive direction: weak.
* These answer **"does NQ's own sweep/reclaim predict?"**, not **"does ES failing to confirm NQ's sweep add
  information?"** The NQ-only previous-hour sweep is built into the design as a **control**, so the incremental
  ES information is measured directly.
* **Category:** D (never genuinely investigated). Not a repackaging of a rejected hypothesis: the cross-index
  condition is the new element.

## 8. Recommendation

**GO for a $0, outcome-blind Stage 0 (requires owner approval). NO-GO for any trading interpretation.**

**Why GO for Stage 0:**
* The hypothesis is genuinely untested.
* The data for a first test is **free**.
* Power is high relative to the economic hurdle, so a negative result would be **decisive and informative**, closing a
  widely promoted concept.
* The design has explicit controls for the obvious artefacts (beta asymmetry, spread autocorrelation, the NQ-only
  sweep).

**Stage 0 scope (proposed; not started):**
1. Download the free LSE `SP500` and `NASDAQ100` 1m 2017-04-02 → 2021-12-31 (about 116 MB in total). This needs
   approval: it is free data, but it is a download.
2. Outcome-blind structural audit only:
   * synchronisation, gaps and roll dates (verify coincident rolls and the back-adjustment method);
   * hourly validity rates;
   * doji and equality rates by instrument;
   * the measured hourly NQ–ES correlation;
   * **event counts** for PSP, SMT and combined, by session and year;
   * day clustering.

   No forward return is computed.
3. Freeze the spec (definitions §2, one primary, a secondary family ≤ 6, controls, verdicts), with code, synthetic
   tests and hashes. Then stop for approval of the single run.

**Expected outcome (stated in advance).**
* Most likely: no economically meaningful relative-strength edge after costs. The 1-hour relative hurdle of IC
  ≈ 0.2 is far above any plausible effect.
* A *statistically* detectable small effect is possible but would not be tradeable at the hourly horizon.
* Any positive result would be development evidence only and would need independent confirmation
  (2010–2016 with paid CME ES, or protected 2022+), each requiring separate approval.
