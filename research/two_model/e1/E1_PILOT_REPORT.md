# E1 Stage-0 Pilot Report (outcome-blind) — 2026-11-08

**Spend:** one approved request (owner: "Approve pilot", cap $2.70). Free re-quote before download: **$2.6857**
(an upper bound; billed on bytes actually sent). 119 exact windows, `GLBX.MDP3` `mbp-1` `NQ.c.0`, 278 MB
compressed, 1,133,845 trades. The approval file was consumed and the gate re-locked
(`APPROVAL_USED_pilot.json`; `fetch.py` refuses again). **No returns, exits or post-decision data were computed.**
Holdout untouched.

## 1. Results against the frozen v1.2 stop rules

| Check | Result | Rule | Verdict |
|---|---|---|---|
| Trades with no aggressor side (N) | **0.0%** | stop if > 20% | pass |
| Pre-trade BBO semantics | 92.8% of sell-aggressor prints at the pre-trade best bid; 93.5% of buy-aggressor prints at the pre-trade best ask (the rest are multi-level sweeps) | — | confirmed |
| LSE vs CME 1m close | **9.5%** of 1,666 minutes differ by > 1 tick (median 0.25) | stop if > 5% | **STOP TRIGGERED** |
| Absorption prevalence | 28.3% as first computed → **19.5%** after the bug fix | stop if < 5% or > 95% | pass |

**Stage 1 (DEV) is not authorised under v1.2.** The stop rule is not relaxed after the fact.

## 2. Diagnosis

* **Alignment.** Every window maps to a single CME instrument, and the differences are ±1–2 ticks with a mean near 0,
  so this is **not** a contract or roll mismatch. Instead, the LSE tape carries only **~73% of CME volume** in every
  window (LSE/CME volume ratio median 0.728), so its 1m "last price" is sometimes not CME's last trade. Signals and
  value-area levels built from LSE bars are therefore built from a partial tape.
* **Bug (fixed before any outcome).** Databento sizes are `uint32`; `LASTMIN` = buy − sell wrapped around when
  negative (values ~1.8e19). Fixed by casting, with a regression test (`test_absorption.py`, 6/6 pass).
* **Measurement weakness in the frozen AR.** AR = window-total aggressive volume ÷ median displayed best-level size.
  The displayed best-level size is tiny (median 3 lots) relative to window volume, so **AR ≥ 5 holds for 97% of
  signals**. The frozen "absorption" flag therefore reduced to "penetration ≤ 2 pts and buyers won the last minute".
  It did not measure absorption.
* **F0 (free-data signing).** The tick rule on CME prints matches the exchange aggressor side for **77%** of trades
  (84% by volume), below the 90% usability bar. Together with the 27% missing volume, the **free LSE tape is not usable
  for signed order flow**. Paid aggressor-side data is necessary.

## 3. Candidate v1.3 (measured on pilot data at zero cost; NOT yet preregistered or tested)

* **Per-level absorption ratio:** at the defended price P (≤ VAL for longs), the executed aggressor volume while P was
  the best bid ÷ the displayed size when P was first hit, taken at the level with the most executed volume. This
  measures "executed ≫ displayed at one price". Distribution on the pilot: median 9.2 (10th–90th percentile 2.3–126);
  ≥ 5 in 66% of signals; combined with PEN ≤ 2 and LASTMIN ≥ 0, prevalence **12%**. It discriminates; the v1.2 AR did not.
* **One tape:** rebuild BV2-VA signals and prior-day value areas from **CME `ohlcv-1m`** (`NQ.c.0`), removing the
  LSE/CME mismatch. Official free quote: **DEV $5.99, VAL $2.56 ($8.55)**. BV2-VA must then be re-baselined on CME bars,
  free once the bars are held.

## 4. Credit accounting

| Item | Status | Amount |
|---|---|---|
| Pilot (mbp-1, 119 windows) | **spent** | ≤ $2.69 |
| CME 1m bars, DEV+VAL | quoted | $8.55 |
| DEV order-flow windows (re-derived from CME signals) | to re-quote | upper bound ≈ $48 (expected ≈ $35) |
| VAL order-flow windows (only if DEV passes G1) | to re-quote | upper bound ≈ $46 |
| Worst case total | | ≈ $105 of $125 |
