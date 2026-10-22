# S02 — Data Provenance Report (MONTH_END_REBAL)

**Generated:** 2026-10-22.
- **Script:** `apps/core/scripts/research/aree/s02_provenance.py`.
- **Output:** `s02_provenance.json`.
- **Data layer:** `s02_data.py`, behind `lse.guard`. The reserved
  (pre-2008), consumed (2023-01 → 2026-09) and forward windows are
  refused before any request.
- **Cache:** AREE-only `aree-cache/s02`. Raw vendor rows are not
  committed (licence unverified); the cache is local to this session.

**No month-end signal and no month-end outcome were computed.**

**Disclosed exposure.** The adjustment test (§4) reads close-to-open gaps
on distribution ex-dates. TLT's ex-dates are the first session of the
month, inside S02's signal window. It measures a data property, not an
effect.

## 1. Availability

| symbol | role intended | vendor 1d candles | dividends table | splits table |
|---|---|---|---|---|
| SPY | equity leg | **yes**, 2008-01-02 → 2022-12-30 | 60 rows (4/yr every year) | 0 |
| TLT | bond leg (20+ yr Treasuries) | **yes**, same span | 180 rows (12/yr every year) | 0 |
| GLD | candidate control | **yes**, same span | 0 (no distributions; the expense ratio is in NAV) | 0 |
| **IEF** | intended intermediate-duration bond leg | **NO**: HTTP 404 "has no candle data" | — | — |

**Also probed and unavailable:** AGG, BND, IEI, SHY, BIL, TLH, GOVT, SHV,
LQD, EFA, and the Treasury futures ZN.F, ZF.F, ZB.F.

**Available but not proposed:** HYG and VTI.

**Consequence for mechanism identification.** TLT is the **only**
Treasury instrument this vendor serves for 2008–2022.
- Balanced-fund benchmarks hold aggregate bonds of roughly 6-year
  duration. TLT is about 17-year duration, so it is a high-duration
  proxy.
- The bond leg's response to rebalancing flow is therefore measured with
  extra rate noise.
- No intermediate-duration robustness check is possible on this vendor.
  This is recorded as a limitation, not worked around.

## 2. Coverage against the NYSE calendar

- **The calendar.** `s02_data.sessions()` builds NYSE full-day sessions
  from rules: fixed and observed holidays, Easter-based Good Friday,
  Juneteenth from 2022, and the closures of 2012-10-29/30 and
  2018-12-05. It gives **3,777 sessions** for 2008–2022.
- **The comparison.** For SPY, TLT and GLD the vendor's daily dates
  match that calendar **exactly**: 0 missing, 0 extra, 0 duplicates,
  0 OHLC inconsistencies, 0 zero-volume days.
- **What that validates.** The vendor's coverage, and the rule calendar
  S02 uses to place events ex ante.
- **Early closes** (13:00 days) are present as ordinary sessions. Their
  close is the 13:00 close.

## 3. Timestamp convention

| property | finding | evidence |
|---|---|---|
| Daily bar label | `YYYY-MM-DD 00:00:00`: a **date label**, not a UTC instant | every row |
| Daily open | equals the open of the 09:30 ET one-minute bar: **100%** (SPY 3,746 days; TLT and GLD 64 sample days) | `daily_vs_1m` |
| Daily close | equals the close of the 15:59 ET one-minute bar: **100%**, worst difference 0.0 bp | same |
| Hours | regular trading hours only; no pre- or post-market | same |
| Official closing-auction price | **UNVERIFIED.** The vendor close is the last RTH minute's close. Whether it is the NYSE Arca closing-auction print that a market-on-close order receives is not documented | — |

**Timestamps used by S02:**
- a daily "close" is **16:00 ET** of its session date;
- a daily "open" is **09:30 ET**;
- a value is usable for a decision only after its timestamp.

## 4. Adjustment, corporate actions, distributions

**The test.** On each ex-date, take −(open − prior close) ÷ dividend.
Compare it with the same quantity on every other day, scaled by the
median dividend. Unadjusted prices predict ≈ 1; dividend-adjusted prices
predict ≈ 0.

| | ex-dates | mean (ex − control), in dividends | SE | z vs adjusted (0) | z vs unadjusted (1) | reading |
|---|---|---|---|---|---|---|
| SPY | 60 | 0.65 | 0.23 | **+2.9** | −1.6 | **UNADJUSTED** |
| TLT | 180 | 1.48 | 0.28 | **+5.2** | +1.7 | **UNADJUSTED** |

**Conclusions:**
- **Vendor prices are raw** (not dividend-adjusted).
- There were **no splits** for these symbols in 2008–2022 (vendor table;
  none known).
- The vendor's `effective_date` behaves as the **ex-date**.
- `declaration_date` is mostly null in the vendor table. S02 therefore
  treats a distribution as knowable at its ex-date. That is the
  exchange-rule lower bound: an ex-date cannot precede the announced
  amount.

**Where distributions fall** (calendar arithmetic only):

| | first session of the month | inside the last 5 sessions | elsewhere |
|---|---|---|---|
| TLT (180) | **165** | **8** | 7 |
| SPY (60) | 0 | 0 | 60 (quarterly, mid/late March, June, September, December) |

## 5. What this means, including for inherited evidence

1. **S02 must use total returns.** A price-only return puts TLT's
   ~0.2–0.4% monthly drop into the month-to-date signal almost every
   month, and occasionally into the outcome window (8 cases). SPY's
   quarterly drop falls inside the signal window of quarter-end months
   specifically.
2. **P904 H1 used raw closes.** `engine._mtd` is a log ratio of raw
   closes, and its scripts contain no dividend handling. Its signal was
   therefore shifted every month by TLT's distribution, and in
   quarter-end months by SPY's.
   - The **regression slope** is robust to a constant shift in the
     signal.
   - **Sign-based trades and dose quintiles are not**, and the
     **quarter-end comparison is directly contaminated**.
   - This is a newly identified **data-treatment defect in P904's
     evidence**. Its size is unknown until S02's corrected construction
     runs. P904's files are left unchanged (they are not AREE's); the
     finding is recorded in the methodology ledger (RE-17) and the
     inventory.
3. **The vendor close is the last RTH minute**, not a verified auction
   print. Any market-on-close execution assumption is labelled ASSUMED.
4. **No intermediate-duration bond instrument exists on this vendor.**
   The bond leg is TLT only.
