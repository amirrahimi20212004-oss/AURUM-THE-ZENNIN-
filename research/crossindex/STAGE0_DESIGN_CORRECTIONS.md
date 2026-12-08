# PSP/SMT Stage 0: Design Corrections (committed BEFORE any ES download, 2026-11-16)

**Authority.** Owner message "AURUM — PSP/SMT STAGE 0 AUTHORIZATION".

**Scope.** Corrects `PSP_SMT_DESIGN_AUDIT.md` before any data is touched.

**Stage 0 rules.**
* It computes **no forward return**, no signal-conditioned outcome, no profitability and no backtest.
* Everything it measures is either structural (timestamps, bars, events) or **contemporaneous** (same-hour returns for
  correlation, beta and volatility scale).

## C1. The single primary hypothesis (frozen wording)

**H-XI-1.** For every **combined, aligned** signal, the beta-hedged relative return of the strong index over the
next hour is positive on average.
* *Combined, aligned* means a PSP at hour t and an SMT at hour t + 1 on **immediately consecutive valid hourly
  candles in the same session**, with the **same strong index**.
* *Next hour* means t + 2: from the close of hour t + 1 to the close of hour t + 2.

**Primary scope.** RTH clock-hour candles. All other signals, horizons, directions, sessions and anchorings are
**secondary**: one Holm family of at most 6 tests, fixed in the Stage 1 freeze, or descriptive.

## C2. Strictly point-in-time beta hedge

**Outcome.** For a signal whose decision time is τ = close of hour t + 1:
* R_rel = r_S(t + 2) − β_τ · r_W(t + 2);
* S = strong index, W = weak index;
* r = log return of the hour (close-to-close of consecutive valid hours, each instrument's own bars).

**β_τ estimation.**
* OLS slope of r_S on r_W.
* Uses **only valid RTH hours whose close is ≤ the close of hour t** (the hour *before* the decision hour), over the
  trailing **20 complete sessions**, with at least 60 valid hourly pairs. Otherwise the event is unusable (logged).
* β is re-estimated per event. Excluded from the window:
  * hours t + 1 and later;
  * roll-flagged hours;
  * hours spanning a session break.

**Stage 0 use.** β is computed only to measure its distribution and stability. It is **not** applied to any forward
return in Stage 0.

## C3. Power reassessment method (no outcome is examined)

**Event structure (measured in Stage 0 from events only):**
* N events;
* event-days D;
* events per event-day (mean m̄ and distribution);
* events within 1–2 hours of each other;
* the share of overlapping outcome windows.

**Dependence (cannot be measured without outcomes, so bounded by scenarios):**
* Day-level intraclass correlation of outcomes: ICC ∈ {0, 0.05, 0.10, 0.20}.
* Design effect = 1 + (m̄ − 1) · ICC.
* Serial correlation of consecutive outcomes for adjacent events: ρ₁ ∈ {0, 0.1, 0.2}, applied to the measured share of
  adjacent pairs.
* n_eff = N / design effect (with the adjacency adjustment).

**Outcome scale.**
* σ_rel = the s.d. of **contemporaneous** beta-hedged hourly residuals over **all** valid RTH hours. It is
  unconditional, not post-signal.
* The heavy-tail inflation of the variance is measured the same way (kurtosis of the unconditional residuals).

**Reported quantities.** MDE (80%, one-sided α = 0.05, day-clustered) and power at economically relevant edges (the
cost-implied break-even).

**Pre-declared rule.** If n_eff under ICC = 0.10 gives MDE > break-even, the primary is **underpowered**, and Stage 0
reports BLOCKED for power rather than shrinking the hurdle.

## C4. Continuous-contract and comparability audit (Stage 0 checks)

1. **Vendor method (NQ).**
   * Difference the LSE NASDAQ100 1m closes against the held CME `NQ.c.0` 1m closes (unadjusted, calendar roll) at
     identical minutes.
   * Steps in the difference identify the **LSE roll timestamps**. Constancy of the difference (additive) or of the
     ratio (multiplicative) within segments identifies the **adjustment type**.
2. **ES.**
   * There is no unadjusted reference held. Check ES for anomalous 1-minute returns and volume discontinuities at the
     NQ roll timestamps and in every third-Friday week.
   * The rolls must coincide with NQ's to within the same session. Otherwise every hour between the two roll times is
     excluded.
3. **Comparability.**
   * Within a contract segment, additive back-adjustment shifts levels only. Candle colour, highs/lows and
     previous-candle breaks are **unaffected**.
   * Log returns are distorted by the factor P/(P + c); the magnitude is reported.
   * Hours spanning either instrument's roll are excluded from **all** event logic.
4. **Alignment.**
   * Timestamps are UTC → exchange clock (America/New_York for ET hours, so CT/ET boundaries coincide).
   * Minute-grid synchronisation rate.
   * Missing-bar rates.
   * Invalid-hour rate (fewer than 50/60 bars).
   * Halt 17:00–18:00 ET.
   * Holidays and early closes.
5. **DST.** The 10 DST-change weekends in 2017–2021: confirm that the hour structure shifts consistently in both
   instruments, and that no hour is duplicated or split.

## C5. Download eligibility (verified before downloading)

* **Already held:** LSE `futures/NASDAQ100` 1m 2017-04-02 → 2021-12-31 (`/home/user/aurum_data/raw/NQ_1m_2017_2021.parquet`,
  1,650,631 rows, SHA-256 `08e76d51…`). It will be **re-used, not re-downloaded**.
* **To download:** LSE `futures/SP500` 1m 2017-04-02 → 2021-12-31, with the **same export parameters** as the held
  NQ file (`prepare=1, adjusted=1, format=parquet`).
  * `/estimate`: 1,653,474 rows, about 58 MB.
  * `/usage`: plan `free`, `futures` included; per export 2.5 M rows; per day 12.5 M rows (0 used); weekly about
    12.5 GiB.
  * **Eligible and free.**
* **Protected:** nothing from 2022 onward is requested.

## C6. Pre-data definitional fix (synthetic testing, before any market data is examined)

**Hours where both the low side and the high side diverge** (e.g. NQ breaks its low and ES makes a higher high).

**Draft rule.** It excluded every such hour as "ambiguous".

**Corrected rule:**
* the hour is an **SMT** when both sides name the **same** strong index: the low-side strong index is the one that
  protected its low, and the high-side strong index is the one that broke its high;
* it is **ambiguous (excluded)** only when the two sides name different indices.

The transcript's own example (NQ breaks its low while ES holds) is often accompanied by an ES higher high. Found by the
synthetic test of the transcript example; no data had been loaded.
