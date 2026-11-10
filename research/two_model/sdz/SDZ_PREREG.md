# SDZ — 15-min Supply/Demand Rejection → Revisit → Breakout: Exploratory Preregistration

**Frozen 2026-11-10, before any outcome is computed.** The code (`sdz.py`) and its synthetic tests are committed
with this file.

**Status: EXPLORATORY.**
* Data: CME NQ DEV 2017-04 → 2021-12, already explored by earlier Aurum studies, so **nothing here can validate an
  edge**.
* $0 spend. No 2022–2026 data.
* **The TradingView screenshots referenced in the brief were not present in the conversation.** The pattern is
  reproduced from the written description only.

## 1. Data and bars

* `market_cme_dev.pkl`: CME NQ 1-min RTH grid, 09:30–16:00 ET, DST-aware.
* Tradeable DEV sessions only: roll window, degraded days and cross-contract prior days excluded.
* Derived bars: 5-min bars are 5 × 1-min; 15-min bars are 15 × 1-min (26 per session), aligned to 09:30.
* A 1-min bar is usable at its close; a 15-min bar at minute 15j + 15.
* **ATR15** = mean true range of the 20 most recently *completed* 15-min bars (sessions concatenated). It is causal:
  the value used at any minute comes from bars already closed.
* Globex overnight bars are not used. The overnight high/low (known at 09:30) is used only for zone carry-over.

## 2. Primary zone definition (displacement-origin zone)

* **Displacement:** a completed 15-min bar j with |close − open| ≥ **1.5 × ATR15(j − 1)**.
  * Bullish (up) displacement creates a **demand** zone; bearish creates a **supply** zone.
* **Origin candle:** the most recent *opposing* 15-min candle among bars j−1, j−2, j−3 of the same session:
  * a down candle for demand, an up candle for supply;
  * if none exists, bar j−1;
  * if j = 0, no zone.
* **Zone:** [low, high] of the origin candle (wick to wick).
* **Width filter:** 0.1 × ATR15 ≤ width ≤ 1.0 × ATR15, otherwise discarded.
* **Created** at the close of the displacement bar (minute 15j + 15). It is never visible earlier.
* **Invalidated** when any completed 15-min bar closes beyond the far boundary (below the low for demand, above the
  high for supply). An interaction then becomes a **direct break** (control 4).
* **Carry-over:** a zone survives into the next session only if:
  * that session is contiguous (prev_ok); and
  * the overnight range did not trade beyond the far boundary.

  Maximum age is the end of the session after creation.
* **Recorded per zone:** creation time, boundaries, width, age at interaction, number of prior interactions.

## 3. Event sequence (1-min bars), written for DEMAND (bearish failure); SUPPLY is the mirror image

| Event | Definition |
|---|---|
| **A — interaction** | The first 1-min bar k after creation with low ≤ zone high **and** the previous 1-min close > zone high (approach from above). One sequence per zone: the first interaction. Recorded: approach distance (max high of the prior 60 min − zone high, in ATR), zone width/ATR, ATR15, ATR tercile within year, prior-60-min return sign (trend), time of day, zone age (minutes, same/next session), prior touches |
| **B — meaningful rebound** | The first 1-min **close ≥ zone high + R × ATR15** that occurs ≥ 5 minutes after A, within 120 minutes of A, and before any 5-min close below the zone low. **Primary R = 1.0**; sensitivity R ∈ {0.5, 1.5} |
| Rebound classes (controls 1–2) | Max excursion above the zone high within 120 min of A, before any 5-min close below the zone low: **< 0.25 ATR** = no substantial rebound; **0.25 to < R** = smaller rebound; **≥ R** (as above) = meaningful |
| Rebound metrics | Max rebound distance (ATR) up to C or the session end; duration (A → rebound high, min); speed (ATR/min); new swing high = rebound high > the max high of the 60 min before A |
| **C — return (revisit)** | After B: the first 1-min bar with low ≤ zone high + 0.25 × ATR15 |
| **Lower high at C** (causal) | Before C there is a confirmed 1-min swing high H2 (high above the 3 bars before and the 3 bars after, confirmed 3 bars later, at or before C) set after the rebound high H1, with H2 < H1 − 1 tick, after a pullback of ≥ 0.25 ATR from H1 |
| Return speed | (H1 − zone high) / minutes from H1 to C, in ATR/min |
| **D — zone failure**, after C | Four definitions recorded separately: wick (low < zone low − 1 tick); 1-min close < zone low; **5-min close < zone low (PRIMARY)**; 15-min close < zone low |
| **E — continuation** | From the primary break confirmation (close of the 5-min break bar; entry reference = next 1-min open): forward return in the break direction at +15, +30, +60, +120 min, at the session close (15:59 close) and at the next session close (contiguous sessions only), in points and ATR. MFE/MAE within 60 min and to the close |

**Horizon:**
* Q1 counts are by the **same-session close** (primary) and by the **next-session close**.
* Q2 trades are same-session only.

**Overlap:**
* One sequence per zone.
* Break events of the same direction within 5 minutes in the same session are de-duplicated (earliest zone kept).
* All inference is session-clustered (bootstrap B = 2,000, seed 7).

## 4. Q1 — does the zone eventually fail?

* **Denominator:** every meaningful rebound (B).
* **Outcomes by horizon:**
  * P(revisit C);
  * P(primary break D);
  * P(holds) = revisit without break;
  * P(unresolved) = no revisit;
  * minutes from B to C and from B to D.

## 5. Q2 — is the confirmed break profitable? (rules fixed now)

Entry is at the next 1-min open after the confirmation, in the break direction, with 1 tick adverse slippage. Costs:
* **Base:** $4.50 RT + 1 tick on the stop/time exit.
* **Stress:** + 1 tick per fill and $5.50 RT.

Fills use pessimistic intrabar ordering. One open trade per session; overlapping signals are skipped.

| Rule | Entry trigger | Stop | Target | Exit |
|---|---|---|---|---|
| **T1 (primary)** | 5-min close break | Zone's opposite boundary ± 1 tick | 1.5 × initial risk | Time exit 15:55 |
| T2 | 5-min close break | None | None | +60 min or 15:55 |
| T3 | 15-min close break | Zone's opposite boundary | None | 15:55 |

Reported: net points/trade, R/trade, win rate, average winner and loser, profit factor, max drawdown (cumulative,
points), MFE/MAE, trades per year, session-clustered CI, slippage sensitivity.

## 6. Controls (same engine, same costs)

1. Zone interactions **without** a substantial rebound (< 0.25 ATR): their break rate and post-break continuation.
2. **Smaller** rebounds (0.25 to < R).
3. **Ordinary swing levels**: confirmed 15-min fractal swing lows/highs (low below the 2 bars on each side, confirmed
   2 bars later), zone = [swing low, swing low + 0.3 ATR] (mirror for highs). The identical A–E sequence.
4. **Direct breaks**: zones broken on the first interaction with no rebound (5-min close beyond the far boundary
   before any rebound ≥ 0.25 ATR).
5. **Matched random entries**: 20 per primary break. Matched on year, ATR15 tercile within year, sign of the prior
   60-min return and entry hour bucket; same direction; same forward-return horizons and T2 exit. This tests
   ordinary trend continuation and momentum.

## 7. Conditions (Phase 4; candidate explanatory variables, no search)

* Variables:
  * rebound strength (ATR);
  * rebound duration;
  * lower high / higher low at C;
  * ATR tercile;
  * trend sign;
  * hour bucket;
  * zone age;
  * prior touches;
  * approach distance;
  * zone width;
  * return speed.
* Each is analysed alone (terciles plus a clustered slope) for:
  * (a) Q1 break by the close (rebound events);
  * (b) the 60-min continuation in ATR (primary breaks).
* Holm within each outcome family (11 variables). Exploratory only.

## 8. Classification

| Class | Rule |
|---|---|
| **PROMISING** | T1 base net expectancy > 0 with session-clustered 95% CI excluding 0, **and** continuation beats matched control 5 with CI excluding 0, **and** positive in ≥ 3 of 5 years. Even then, it is only *worth independent validation* |
| **NO INCREMENTAL EDGE** | Continuation not distinguishable from control 5, or a point estimate ≤ control |
| **INCONCLUSIVE** | Otherwise |
