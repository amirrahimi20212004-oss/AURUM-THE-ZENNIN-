# M-R2 Amendment 1 — pre-purchase execution audit (v1.1)

**Status: FROZEN v1.1, NOT RUN.** 2026-11-11. No 2010–2016 price has been bought or seen. `MR2_PREREG.md` (v1.0,
commit `9a98246`) is preserved unchanged; this amendment supersedes it where they differ. Every change was made
**before** any outcome existed, in response to the owner's audit request.

The schedule facts below come from free Databento record counts (`schedule_audit_counts.json`). These say how many
1-minute bars existed in a time window, never a price.

## 1. Bar timestamps and the CME NQ schedule (audit item 1) — PASS

| Fact | Evidence |
|---|---|
| Databento hourly bars are stamped with their **start** time | 2012-03-07 and 2014-07-16: one hourly record starts in [16:00:00, 16:00:01) ET; none in [16:59:59, 17:00:00) |
| UTC hourly bars align with New York hours in both winter and summer time | The 16:00 ET bar exists on 2014-03-07, 03-10, 10-31 and 11-03, either side of both clock changes |
| **Daily halt 16:15–16:30 ET in every year 2010–2016** | 0 one-minute bars with trades in 16:15–16:30 on mid-September Wednesdays of each year |
| **Thin trading after 16:30 ET** | Minutes with trades, 16:30–17:00: 5 / 11 / 25 / 29 / 11 / 12 / 18 of 30 (2010–2016) |
| 15:00–16:00 ET fully active | 59–60 of 60 minutes with trades in every year |
| Session end varies (17:00 or 17:15 ET; reopening at 18:00) | Trades in 17:00–17:15 in 2011–2015, none in 2016 |
| Early closes at 13:15 ET | Day after Thanksgiving 2013, Christmas Eve 2014, 3 July 2014: no trade after 13:15 |
| Monday holidays | MLK 2014 and Presidents' Day 2015: no regular-hours afternoon session; Globex reopens 18:00 |
| Full closures | Good Friday 2015, and Hurricane Sandy (29–30 October 2012, **unscheduled**): no session |

## 2. Corrected timing (audit item 2) — the v1.0 timing was not acceptable

**v1.0 problem.** The decision was at 16:00:01 and the entry at the *open* of the 16:00 bar. That open is the first
trade at or after 16:00:00, so it can print *before* the decision: **noncausal**. The bar is also mostly the thin
after-hours window around the 16:15 halt: **poorly executable**.

**v1.1 timing**

| Step | Definition |
|---|---|
| Information cutoff | Bars that ended by **15:00:00 ET**: the last one is the [14:00, 15:00) bar |
| Decision | **15:00:01 ET** |
| Entry | **Close of the [15:00, 16:00) bar**, the last trade before 16:00 ET. It always occurs after the decision, in the most liquid hour of the day |
| Exit | Close of the **same contract's** [15:00, 16:00) bar on the next decision day |
| Decision day | The front contract has both the 14:00 and 15:00 bars. Early closes, Monday holidays and closures are not decision days |
| Holding through closures | An open position is held until the next decision day, however far away (a position cannot be closed while the market is shut). v1.0 dropped holds longer than 4 days, which used the future; that rule is removed |
| Label known | 16:00:01 ET on the exit day |

Features now end at the 15:00 cutoff:
* daily returns run from the 14:00-bar close to the 14:00-bar close of the same contract on the previous decision day;
* realised variance uses the hourly bars from 18:00 through the 14:00 bar.

## 3. Contract selection, rolls, settlement and thin contracts (audit item 3) — PASS

* **front(d)** = the outright with the most volume over the previous trading day. Every bar of that day ended by
  18:00 ET the evening before, so its volume is complete about 21 hours before the 15:00 decision.
* **Eligibility:** the contract must expire more than **10 calendar days** after d. NQ settles at the 09:30 ET opening
  quotation on the third Friday, so a position is never held into the final week. The longest observed hold (5 days)
  cannot reach expiry.
* **Liquidity:** the front must trade at least **100 contracts in the 14:00 bar** on d, which is known at the decision.
  Otherwise there is no decision that day.
* **Rolls:** every return and every outcome is within one contract. The volume-led switch happens before the expiry
  buffer forces it. No back-adjustment is used anywhere.

## 4. Execution costs (audit item 4)

**Instrument.** CME E-mini Nasdaq-100 (NQ): $20 per point; tick 0.25 point = $5. One contract. Micro (MNQ) did not
exist before 2019.

**Fill model.** A marketable order at the cash close. The reference price is the bar's last trade, which already
sits on the bid or the ask.

| Component | Base | Stress |
|---|---|---|
| Spread crossing versus the last trade | ½ tick expected | — |
| Slippage | ½ tick | — |
| Total per fill | **1 tick** | **2 ticks** |
| Commission and fees, round trip | **$4.50** (assumed retail all-in) | **$6.00** |
| **Round trip** | **0.725 points** | **1.30 points** |
| In basis points, NQ at 2,600 → 4,900 | 2.8 → 1.5 bp | 5.0 → 2.7 bp |

A table with +1, +2 and +3 extra ticks per fill is also reported.

**Overnight exposure.** Each trade is held about 24 hours across the evening session, and over weekends and holidays
for up to 5 days. There is no stop. With daily moves around 1.1% (30–55 points), a 3–4% gap costs $2,000–4,000 per
contract. This is reported as risk (worst day, drawdown), not hidden in costs.

**Forecast accuracy and trading expectancy are separate endpoints.**
* *Forecast skill:* Brier score of P(up). This is the statistical test.
* *Economic value:* the decision policy's net points per decision day after costs, compared with M0's policy.
* Directional accuracy is reported, but it is **never** used as evidence of profitability.

## 5. Scheduled-release feature (audit item 5) — PASS, with one disclosed approximation

* **Window.** event_next = 1 if a scheduled FOMC statement, Employment Situation or CPI release falls on a date
  **after d and on or before the next *scheduled* session**. The next scheduled session comes from published holiday
  rules, not from what happened, so the unscheduled Sandy closure cannot leak into it. All releases are at 08:30,
  12:30, 14:00 or 14:15 ET, before the 15:00 decision and the 16:00 exit, so the exact time cannot change the flag.
* **FOMC:** scheduled meetings only, from the Federal Reserve's historical pages (all 56 meetings 2010–2016). Unscheduled
  calls and actions are excluded because they were not known in advance. A parser gap for cross-month headings
  ("July 31-August 1, 2012") was found and fixed before the freeze.
* **Employment Situation and CPI:** dates from ALFRED's first vintages. BLS publishes its schedule a year ahead.
* **Announcement changes:** the October–November 2013 government shutdown moved four releases (the jobs report to
  22 Oct and 8 Nov; CPI to 30 Oct and 20 Nov). The original schedule was no longer reliable from 1 October, so
  decisions from **1 October to 22 November 2013** get event_next = **0.5 (uncertain)**. Holiday-shifted releases
  (3 July 2014, 2 July 2015) were announced in advance and kept.
* **Missing calendars:** a real run refuses to start without the calendar file. Missing data never reads as "no event".
* **Approximation:** BLS's own schedule pages cannot be fetched (they block automated clients), so "known in advance"
  for BLS dates rests on BLS's documented practice, not on archived schedules.

## 6. Power on the actual endpoint (audit item 6)

`power_sim_v2.py` runs the **frozen pipeline end to end** on simulated histories:
* about 6.5 years of daily returns with volatility clustering (GARCH; 1.1% daily volatility; 53% up days, a drift
  like 2010–2016);
* the walk-forward fits M0–M3;
* block-bootstrap Brier contrasts with Holm across the three;
* the stress-cost decision policies;
* the frozen GO rule.

A signal of size s (the standard deviation of P(up) around its base rate) is planted in a feature that only M1, only M2
or only M3 can use. 100 repetitions per scenario.

| Planted signal | s | P(M1 beats M0) | P(M2 beats M1) | P(M3 beats M2) | **P(GO)** | P(INCONCLUSIVE) | Mean accuracy M0 → best | Mean econ. gain vs M0 (pts/day, best model) |
|---|---|---|---|---|---|---|---|---|
| No signal | 0.0 | 0% | 0% | 0% | **0%** | 0% | 52.7% → 51.7% | -0.78 |
| Signal in an M1 feature (20-day return) | 0.035 | 1% | 0% | 0% | **1%** | 0% | 53.5% → 53.6% | +0.52 |
| Signal in an M1 feature (20-day return) | 0.05 | 17% | 0% | 0% | **5%** | 12% | 55.1% → 55.7% | +1.06 |
| Signal in an M1 feature (20-day return) | 0.08 | 94% | 0% | 0% | **55%** | 39% | 56.6% → 61.2% | +9.87 |
| Signal in an M2 feature (volatility percentile) | 0.05 | 5% | 1% | 0% | **5%** | 1% | 52.9% → 53.5% | +0.44 |
| Signal in an M2 feature (volatility percentile) | 0.08 | 36% | 2% | 0% | **26%** | 12% | 52.0% → 55.6% | +2.56 |
| Signal only on high-volatility days (M3 context) | 0.05 | 23% | 0% | 3% | **16%** | 8% | 53.5% → 54.6% | +1.84 |
| Signal only on high-volatility days (M3 context) | 0.08 | 82% | 0% | 2% | **64%** | 18% | 53.7% → 57.9% | +8.33 |
| Signal only on high-volatility days (M3 context) | 0.12 | 99% | 0% | 29% | **72%** | 27% | 54.6% → 61.3% | +14.52 |

100 repetitions per row; about 1,018 scored days each. `power_sim_v2.json`.

**Reading.**
* **No false GO.** With no signal, no contrast passed and nothing reached GO in 100 repetitions.
* **The economically marginal edge cannot be detected.** At s = 0.035, the edge whose average economic gain is
  around +0.5 points a day, P(GO) is 1%. At s = 0.05 it is 5%. Only s ≈ 0.08 (about 61% accuracy in this simulation)
  gives a better-than-even chance.
* **The incremental tests are nearly powerless here.** When the true signal sits in an M2-only feature or only in
  high-volatility conditions, M1 picks up most of it through correlated features (volatility level, recent returns).
  M2 vs M1 then passes in 1–2% of cases, and M3 vs M2 in 2–29%. Dynamic relevance can almost never be *established*
  on 2010–2016. A STOP on H2 or H3 will mean "not shown", not "absent".
* **Dependence** is handled by the stationary block bootstrap (mean block 10 days). The effective number of
  independent observations is reported for every contrast.
* **Accuracy is not the endpoint.** Several INCONCLUSIVE outcomes above had better accuracy but failed the economic or
  year tests, as designed.

## 7. GO rule: consistency and the economic definition (audit item 7)

**An economically meaningful improvement** is a decision policy whose net expectancy, after **stress** costs,
exceeds M0's policy by at least **0.5 NQ points per decision day**. That is about $10 a day, roughly $2,500 per
contract-year, or 1.0–1.9 bp of notional over 2012–2016 prices.

| Verdict | Rule (all conditions for one model) |
|---|---|
| **GO to confirmation** | (1) Its primary contrast passes at Holm p < 0.05 (M1 vs M0, M2 vs M1, M3 vs M2). (2) Its Brier gain over **M0** is at least 0.00125. (3) Its recalibration slope is between 0.5 and 1.5. (4) Stress-cost net minus M0's policy is at least +0.5 points per day. (5) Its own stress-cost net is above 0. (6) The difference from M0 is positive in at least 3 of the **full** calendar years (years with at least 120 scored days: 2013–2016). For M3, also: it beats M2 in at least 3 full years |
| **INCONCLUSIVE** | (1) holds but any of (2)–(6) fails. No confirmation spend |
| **STOP** | No primary contrast passes. Economic success without statistical forecast evidence is still STOP |

**Inconsistencies found and fixed:**
* v1.0 counted partial calendar years in the year test. A few weeks at the start of the sample could veto a real
  edge. Only full years now count.
* v1.0's year test used the policy's absolute P&L, while its economic test was relative to M0. Both are now relative
  to M0, and an absolute-positive condition was added.
* v1.0 had no economic size threshold, only "above 0". It now uses +0.5 points per day.

`test_mr2.py::test_go_rule_is_internally_consistent` checks each condition separately.

## 8. Tests and preserved history (audit item 8)

* `MR2_PREREG.md` v1.0 is unchanged. Its code is in commit `9a98246`. This file and the v1.1 code are a new frozen
  commit, made before any data purchase.
* `test_mr2.py`: **17 synthetic tests pass**. The new tests cover:
  * hourly stamps mapped to New York time across both clock changes;
  * holiday rules against the closures above;
  * the decision using only bars complete by 15:00, with the fill bar after it;
  * features unchanged when the fill bar and everything later are corrupted;
  * the same-contract exit at the next decision day;
  * closed days held through;
  * the front contract unchanged when that day's and later volumes are altered;
  * no position held within 10 days of expiry;
  * the event flag using the published schedule (Sandy, the shutdown, July 3 and Good Friday cases);
  * refusal to run without data or a calendar;
  * GO-rule consistency;
  * a planted edge is detected end to end.
* The no-edge synthetic market run (`out_synth/`) is repeated with v1.1.
