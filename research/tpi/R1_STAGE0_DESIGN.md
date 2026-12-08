# R1 Round-Number Asymmetry: Stage 0 Design (definitions frozen BEFORE any NQ data is read, 2026-11-17)

**Authority.** Owner message "AURUM — R1 ROUND-NUMBER ASYMMETRY STAGE 0". Design only.

**Scope.** No backtest, no forward return, no purchase, no protected data.

## 1. Literature: what is established vs what we propose

| | Established (verified at abstract / working-paper level) | NOT established |
|---|---|---|
| Osler (2003), *Journal of Finance* 58(5):1791–1819; NY Fed SR 125 | The first data on individual FX stop-loss and take-profit orders (one dealing bank). Requested execution rates **cluster at round numbers**. **Take-profits cluster at round numbers; stop-losses cluster just beyond them.** Offered as the explanation for technical analysis's "reversal at support/resistance" and "acceleration after a break" | Anything about equity index futures |
| Osler (2005), *JIMF*; NY Fed SR 150 | Using high-frequency FX rates near round numbers: trends move **unusually fast** when rates reach stop-loss clusters; the response to stops is **larger and longer-lasting** than to take-profits; significant for **hours, not days**; stop cascades are **not** claimed to be the main cause of large moves | Profitability after costs; persistence after 2000; transfer to NQ |
| Equity evidence | Limit-order clustering at round prices in stocks (Euronext; individual-stock psychological barriers) | NQ/ES futures: **no verified direct evidence** (a secondary claim about S&P futures could not be checked) |

**Our proposal, a hypothesis only.** NQ futures participants may place stops and take-profits around 100-point round
prices. If so:
* a **touch without a crossing** would be followed by **reversal** (take-profits absorb the move);
* a **crossing** would be followed by **continuation** (stops trigger);
* both relative to non-round placebo levels.

The FX mechanism is **not** assumed to exist in NQ.

## 2. Frozen definitions (`r1_events.py`, synthetic-tested)

**Grid.** **L = 100·k** NQ futures price points (the traded contract's price, not the index). No other spacing is
introduced.

**Bars.** 1-minute bars of one contract, **RTH 09:30–15:59 ET** only. State resets at each session open (no overnight
carry-over, so no cross-contract or roll comparisons).
* 2010-06-07 → 2016-12-30: CME calendar front, all outrights file (`jdata.front_minutes`).
* 2017-04-03 → 2021-12-31: CME `NQ.c.0`.
* Sessions with an intra-session contract change are excluded (c.0 `instrument_id` check).

**Volatility unit u.** The median of non-overlapping 30-minute RTH ranges (high − low) over the **20 prior** RTH
sessions (point in time). Sessions without 20 prior sessions are skipped.

**Event rules (upward approach; downward mirrors):**

| Term | Rule |
|---|---|
| **Armed** | Since the session open (or the last completion at L in this direction), some bar **closed ≤ L − A** with A = 1.0·u, and no bar since then traded ≥ L |
| **Touch** | The first bar with **high ≥ L** while armed. The event opens |
| **Penetration** | Traded **≥ L + 1 tick** before completion |
| **Crossing** (completion, CROSS) | The first bar from the touch bar on whose **close ≥ L + 1 tick** |
| **Rejection** (completion, touch without crossing) | The first bar, before any crossing, whose **low ≤ L − D**, D = 0.5·u. Subtypes: **failed crossing** = rejection after penetration; **pure touch** = rejection without penetration |
| Same bar meets both | **The close decides**: CROSS |
| Unresolved | Neither within **T = 60 min**, or not completed by the **15:29 bar** (so the 30-min outcome stays in RTH). Excluded and counted |
| **Event completion time** | The close of the completing bar; the reference price = that close |

**Repeated interactions.** After completion, the level is **disarmed** for that direction until price again closes
≥ A away. Touches in between belong to the same episode and create no new event. Each (level, direction, session) can
host several events only if re-armed each time. Dependence is handled by **day clustering**. A first-interaction-only
subset is a pre-declared sensitivity.

**Multipliers A = 1.0u, D = 0.5u, T = 60 min** are fixed a priori and will not be varied.

## 3. Placebo levels and matching

**Placebo grids.** Per session, **5 offsets** drawn without replacement (seed = session date) from
{10–20, 30–40, 60–70, 80–90} points, i.e. away from 0/25/50/75 by ≥ 5. Placebo grid = 100·k + offset. **Identical
event rules** are applied.

**Matching** controls, by construction or strata:
* **distance from price**: every event is defined by price reaching the level after being ≥ A away;
* **direction of approach** (stratum);
* **time of day**: RTH hour of completion (stratum);
* **volatility**: tercile of u / trailing-250-session median u (stratum; cut-points = sample terciles of this
  pre-event ratio);
* **market regime**: sign of the trailing 20-session close-to-close return (stratum);
* **event type** (stratum).

Placebo means are **re-weighted to the real events' stratum mix**.

## 4. Stage 1 analysis plan (to be frozen after Stage 0; NOT run)

**Outcome.** Signed log return from the completion close to the close 30 minutes later.
* Sign = +direction for CROSS (continuation).
* Sign = −direction for rejections (reversal).

**Primary (one test).** DiD = (C_real − C_placebo) + (R_real − R_placebo).
* C = mean signed continuation after crossings.
* R = mean signed reversal after rejections (both subtypes).
* One-sided H₁: DiD > 0.
* Joint **day-block bootstrap** (resample sessions; real and placebo recomputed together).
* The larger of the bootstrap p and a day-clustered t p is used.

**Secondary (Holm m = 4):**
* **S1** C_real − C_placebo;
* **S2** R_real − R_placebo;
* **S3** net economic continuation, C_real − cost > 0;
* **S4** net economic reversal, R_real − cost > 0.

**Descriptive:**
* failed-crossing vs pure-touch;
* penetration depth;
* coincidence with prior-day RTH high/low (within D);
* first-interaction-only;
* 2010–2016 vs 2017–2021;
* by year.

**Verdicts:**

| Verdict | Condition |
|---|---|
| SUPPORTED_LEVEL_SPECIFIC | p < 0.05, both components > 0, and the same sign in 2010–16 and 2017–21 |
| ECONOMIC | Additionally S3 or S4 net > 0 with a Holm-significant p |
| NEGATIVE | DiD ≤ 0 |
| GENERIC_NOT_ROUND | Real ≈ placebo while the real effect alone is significant |
| INCONCLUSIVE | Otherwise |

## 5. Costs (economic hurdle)

* One leg, NQ: base **0.725 pt + 1 tick cascade slippage = 0.975 pt**; stress **1.30 + 0.25 = 1.55 pt** per round
  trip.
* Converted to bp at each event's reference price (Stage 0 measures the distribution).
