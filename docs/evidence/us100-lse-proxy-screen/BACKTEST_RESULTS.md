# LSE proxy backtest results (2026-10-13)

**Real historical trades evaluated:**
- **E-LSE-2:** 5,918 (P0 base); 196,987 across all 6 configurations × 5 cost levels.
- **E-LSE-1b:** 193 (P0 base); 5,190 across all configurations × costs.
- **E-LSE-1:** 0 (stopped).

- **Strategy rules:** the frozen `PROXY_RESEARCH_PROTOCOL.md` v1.0 (sha256 `aeb216a9…6f09`), unchanged: P0–P5, the four cost levels and the §7 verdict.
- **Data-source rules:** `LSE_EXPERIMENT_DECLARATION.md`, written before any LSE strategy result. It has amendments A1 and A2, both logged before results.
- **Units:** all P&L is in index points for 1 unit.
- **Pooling:** the three experiments are different instruments and are never pooled.

| Experiment | Instrument | Execution | Costs | Status |
|---|---|---|---|---|
| **E-LSE-2** | `NQ.F`: CME Nasdaq-100 futures, continuous, vendor roll | 1-minute bars, conservative (stop-first, 1-tick trade-through for targets) | **ASSUMED** (1-tick spread, plus sensitivities) | **completed** |
| **E-LSE-1** | `NAS100/USD`: vendor CFD-style index quote | tick-sequenced bid/ask (the frozen simulator) | **observed** vendor bid/ask | **stopped by the frozen integrity rules** (no result) |
| **E-LSE-1b** | as E-LSE-1, with exact duplicate rows removed | as E-LSE-1 | observed | **completed, PROVISIONAL** |

---

## E-LSE-2: `NQ.F` 1-minute bars, 2016-05-31 → 2026-09-30 (completed)

**Data and audit** (`e_lse2_results.json`):
- **Bars:** 3,604,213 one-minute bars, file sha256 `25596095…7eed`.
- **Integrity:** 0 out of order, 0 duplicate timestamps, 0 OHLC inconsistencies.
- **Clock check:** volume in 09:30–09:34 ET is **9.7×** the preceding 30 minutes, against 1.49× at 08:30 and 0.88× at 10:30. The vendor timestamps behave as UTC.
- **Sessions:**
  - **1,982 traded.**
  - 535 not traded because they had no earlier eligible session in their week (week-local `V`).
  - 67 NYSE holidays and 21 early closes excluded.
  - 51 excluded for more than 5 missing RTH minutes, and 8 with no 09:30 bar.
  - **0** excluded by the roll-artifact rule.
- **Bar resolution:** only 14 of 5,918 P0 trades hit a bar that touched both stop and target, so it does not drive the result.

### Net points (trades) by configuration and cost level. **Costs are assumed, not observed.**

| config | base | W25 | W50 | W25+slip | MNQ-retail |
|---|---|---|---|---|---|
| P0 | -4,744 (5,918) | -5,480 (5,918) | -6,066 (5,918) | -8,229 (5,917) | -13,439 (5,865) |
| P1 | -6,196 (5,909) | -6,856 (5,909) | -7,464 (5,909) | -9,321 (5,909) | -14,574 (5,848) |
| P2 | -5,215 (5,899) | -6,012 (5,898) | -6,569 (5,898) | -8,155 (5,900) | -13,415 (5,831) |
| P3 | -2,207 (1,980) | -2,459 (1,980) | -2,650 (1,980) | -3,409 (1,980) | -5,139 (1,980) |
| P4 | -8,933 (14,155) | -10,255 (14,065) | -11,705 (13,980) | -15,853 (13,748) | -27,342 (13,201) |
| P5 | -4,535 (5,909) | -5,342 (5,909) | -5,972 (5,909) | -7,915 (5,909) | -13,104 (5,856) |

### Base cost, full metrics and periods

The periods are discovery (2016–2021), validation (2022–2023) and holdout (2024 → 2026-09).

| config | trades | win rate | expectancy | avg win | avg loss | profit factor | gross | cost | net | max cum DD | max intraday DD | longest losing streak | discovery | validation | holdout |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 5,918 | 46.9% | -0.80 | 15.44 | -15.14 | 0.900 | -3,610 | 1,133 | -4,744 | -4,947 | -402 | 11 | -2,410 | -1,220 | -1,114 |
| P1 | 5,909 | 37.4% | -1.05 | 22.86 | -15.33 | 0.891 | -4,993 | 1,202 | -6,196 | -6,547 | -405 | 13 | -2,047 | -1,352 | -2,797 |
| P2 | 5,899 | 31.6% | -0.88 | 30.37 | -15.30 | 0.916 | -3,971 | 1,244 | -5,215 | -5,537 | -405 | 20 | -1,668 | -560 | -2,987 |
| P3 | 1,980 | 46.6% | -1.11 | 15.26 | -15.41 | 0.865 | -1,827 | 380 | -2,207 | -2,587 | -140 | 10 | -450 | -521 | -1,236 |
| P4 | 14,155 | 47.5% | -0.63 | 15.39 | -15.13 | 0.921 | -6,231 | 2,702 | -8,933 | -9,456 | -406 | 12 | -5,578 | -2,768 | -587 |
| P5 | 5,909 | 46.8% | -0.77 | 15.50 | -15.06 | 0.904 | -3,402 | 1,133 | -4,535 | -4,870 | -402 | 13 | -2,053 | -1,332 | -1,150 |

**P0 by year (base):**

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Sep) |
|---|---|---|---|---|---|---|---|---|---|---|
| -181 | -213 | -418 | -262 | -288 | -1,048 | -986 | -234 | -903 | +258 | -469 |

**§7 verdict (P0, applied mechanically): `REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET`**, labelled **PROVISIONAL** because the costs are assumed.
- **Gross is negative before any cost:** −3,610 points, −0.61 per trade. The assumed costs only add about 0.19 points per trade.
- **The cost assumption cannot rescue it:** even at **zero** cost, P0 is −3,772 points (break-even scan in `e_lse2_results.json`). The rejection does not depend on the cost assumption.
- **All six configurations** are negative at every cost level, in every period, and in 10 of 11 calendar years for P0.

**Files:**
- `e_lse2_trade_log_P0_base.csv`: every P0 base trade, with entry and exit UTC timestamps, fills, gross, cost and net;
- `e_lse2_trade_log.csv.gz`: all 6 configurations × 5 cost levels;
- `e_lse2_daily_pnl.csv.gz`;
- `e_lse2_results.json`.

---

## E-LSE-1 / E-LSE-1b: `NAS100/USD` ticks with observed bid/ask

### Data (all exports sha256-verified against the job metadata)

- **Volume:** 16 export files, 27,424,277 rows after removing 583 overlap rows. Tick history runs 2025-12-29 → 2026-09-30.
- **Where the observed quotes are:**
  - **Through 2026-04-27:** the tick table is the cash index at 1 row per second during RTH, with `volume` = 0. Its `ask` is either a constant +0.10 or price + 7 to 40 points, so it is **not a quote**. All 89 such sessions are excluded by amendment A1.
  - **From 2026-04-28:** `volume` > 0 on every row, and the median quoted spread is **1.2 points** (P0 entries: 0.9 to 34.2).
- **Clock check:** NAS100/USD vs NQ.F 1-minute returns peak at **lag 0 in every month** from April to September 2026, with correlation 0.97–0.998. The NQ.F volume check also passes.
- **Sessions in the quote regime:**
  - **65 traded.**
  - 23 not traded because they had no earlier eligible session in their week.
  - 3 NYSE holidays.
  - 8 failed eligibility (more than 5 RTH minutes without ticks, or no 09:30 minute).

### E-LSE-1 (as declared): **STOPPED, no result**

Protocol §2 hard stops fired on two counts:
- **1,418 exact duplicate rows** (§2.5): identical to the microsecond in every field, all inside the quote regime;
- **9 invalid quotes** (§2.3): a null `ask` on the 20:59:05 UTC daily close-out tick, outside RTH.

Under the frozen rules E-LSE-1 produces no performance figures (`e_lse1_results.json` holds the audit only).

### E-LSE-1b: PROVISIONAL, two hard stops relaxed (amendments A2 and A3, logged before any result)

**What was relaxed:**
- exact duplicates were removed (1,418);
- the 9 invalid quotes outside RTH were dropped;
- **0 invalid quotes** were inside RTH.

**How it ran:**
- **Sessions tested:** 2026-04-30 → 2026-09-30, so about 5 months of observed quotes.
- **Simulator:** the frozen tick simulator, unchanged.
- **Fill check:** all 5,190 trades (6 configurations × 4 cost levels) passed the fill-side invariants. A long buys the ask and sells the bid; a short does the reverse; targets fill only when the exit-side quote reaches the limit.

**Net points (trades); costs are the vendor's observed bid/ask:**

| config | base | W25 | W50 | W25+slip |
|---|---|---|---|---|
| P0 | -499 (193) | -880 (193) | -1,221 (193) | -1,084 (193) |
| P1 | -789 (192) | -1,392 (192) | -1,484 (192) | -1,513 (192) |
| P2 | -1,567 (192) | -1,693 (192) | -1,836 (192) | -1,731 (192) |
| P3 | -312 (65) | -451 (65) | -467 (65) | -464 (65) |
| P4 | -1,126 (466) | -1,514 (466) | -2,099 (454) | -1,905 (460) |
| P5 | -1,048 (194) | -1,178 (194) | -1,257 (194) | -1,317 (194) |

**Base cost, full metrics.** Early = 2026-04-30 → 05-31; late = 2026-06 → 09.

| config | trades | win rate | expectancy | avg win | avg loss | profit factor | gross | spread cost | net | max cum DD | max intraday DD | longest losing streak | early | late |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 193 | 48.2% | -2.58 | 32.51 | -35.22 | 0.858 | 62 | 560 | -499 | -768 | -245 | 8 | 117 | -616 |
| P1 | 192 | 37.0% | -4.11 | 48.63 | -35.05 | 0.814 | -271 | 517 | -789 | -914 | -245 | 9 | -142 | -646 |
| P2 | 192 | 27.6% | -8.16 | 62.21 | -34.99 | 0.678 | -1,049 | 518 | -1,567 | -1,669 | -245 | 11 | 6 | -1,573 |
| P3 | 65 | 44.6% | -4.81 | 33.05 | -35.30 | 0.754 | -118 | 194 | -312 | -477 | -81 | 4 | 42 | -354 |
| P4 | 466 | 47.6% | -2.42 | 30.70 | -32.55 | 0.858 | 167 | 1,293 | -1,126 | -1,162 | -245 | 10 | -106 | -1,020 |
| P5 | 194 | 44.3% | -5.40 | 32.30 | -35.42 | 0.726 | -484 | 564 | -1,048 | -1,199 | -245 | 9 | -119 | -929 |

**P0 breakdowns (base cost, net points, trades):**

| Breakdown | Results |
|---|---|
| By month | May +118 (24) · Jun −366 (21) · Jul +463 (50) · Aug −353 (48) · Sep −361 (50) |
| Long vs short | long −172 (87) · short −327 (106) |
| By NY entry hour | 09: −355 (34) · 10: +23 (130) · 11: −117 (24) · 12–15: −51 (5) |
| By entry-spread tercile | ≤1.2: −753 (97) · ≤2.0: +323 (34) · >2.0: −68 (62) |
| Gap-adjacent | none (0 trades) |

**§7 verdict (P0, mechanical): `REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET`**, labelled **PROVISIONAL**.
- **P0 is net negative at every cost level.** Gross price movement was +62 points over 193 trades (+0.32 per trade). The observed spread then cost 560 points, about 2.9 per trade, which is 1.2 points of quoted spread plus fills taken at the limit when the quote moved through the target.
- **All six configurations are net negative at base cost.**

**Files:**
- `e_lse1b_trade_log_P0_base.csv`;
- `e_lse1b_trade_log.csv.gz` (all configurations × costs);
- `e_lse1b_daily_pnl.csv.gz`;
- `e_lse1b_results.json`;
- `e_lse1_results.json` (the stopped E-LSE-1 audit).
