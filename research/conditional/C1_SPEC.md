# Pilot C1 — EX1 Intraday Family: Frozen Analysis Specification (2026-11-12)

**Status: FROZEN, NOT RUN.**
* **Code:** `run_pilots.py` (`C1_CONDITIONS`, `analyse`, `c1`) and the `cee/` engine, both at the commit that adds
  this file.
* **Approval gate.** The code refuses to compute outcomes until the owner creates `APPROVAL_C1.json`.
* **Seen before freezing:** structural counts only (`out/structure.json`): sessions, trades per condition, episodes.
  No P&L.

## 1. Data and trades
* **Trades:** EX1's frozen trade functions (`regime/ex1.py`, frozen at 9961f71), regenerated per trade on the CME
  DEV grid (Databento GLBX.MDP3 NQ.c.0 ohlcv-1m, 2017-04-03 → 2021-12-31).
  * Count: 3,922 trades (S1 945, S2 967, S3 1,411, S4 599).
  * Integrity check: per-session aggregates must equal `ex1_daily_outcomes.csv` **exactly** (asserted; verified).
* **Costs:** EX1's frozen cost model, at 1 tick per fill + $4.50, is the base case.
  * Stress adds 0.575 points per trade (the programme's base-to-stress difference).
* **Eligibility:**
  * S1 and S3: every EX1 sample session. A session with no signal counts as 0, as in EX1.
  * S2: sessions where the 10:00 sign is non-zero.
  * S4: sessions where |gap| ≥ 0.25 × the median range.
  * All four rules are known at decision time.
* **No VAL (2022–2023), no holdout.** The guard refuses both.

## 2. Conditions (A: prespecified; at most 4 per strategy; 16 in total)

**How conditions are defined.**
* **Threshold:** a "high" or "low" tercile is relative to the feature's **trailing 252 sessions** (at least 126,
  strictly before the session). A trader could have computed it in real time, and no future feature distribution is
  used.
* **Availability:** every feature's availability time is asserted to be at or before each trade's entry minute
  (`environment.attach`).

| ID | Strategy | Condition | Known at | Mechanism | Seen before? |
|---|---|---|---|---|---|
| C1-S1-a | S1 ORB | relvol30 high | 10:00 | Volume confirms information arrival | Selector-searched (EX1 P-RIDGE) |
| C1-S1-b | S1 | NFP or CPI release that morning | In advance | News before the open | No |
| C1-S1-c | S1 | \|gap\| high | 09:31 | Overnight information still being priced | Selector-searched |
| C1-S1-d | S1 | prev_eff high | Prior close | Trend persistence | Selector-searched |
| C1-S2-a | S2 momentum | Options-expiry week | In advance | Gamma hedging (Baltussen et al.) | No |
| C1-S2-b | S2 | \|or_drive\| high | 10:00 | A strong first half hour continues | Selector-searched |
| C1-S2-c | S2 | NFP or CPI day | In advance | Gao et al.: stronger on macro release days | No |
| C1-S2-d | S2 | relvol30 high | 10:00 | Informed or late-informed flow | Selector-searched |
| C1-S3-a | S3 VWAP reversion | on_range low | 09:30 | Quiet overnight: balanced auction | Selector-searched |
| C1-S3-b | S3 | eff30 low | 10:00 | Rotational open | Selector-searched |
| C1-S3-c | S3 | No FOMC, NFP or CPI that day | In advance | No information shock | No |
| C1-S3-d | S3 | va_width high | Prior close | Wide accepted value | Selector-searched |
| C1-S4-a | S4 gap fade | No NFP or CPI that morning | In advance | Gap not news-driven | No |
| C1-S4-b | S4 | on_range low | 09:30 | Gap without overnight discovery | Selector-searched |
| C1-S4-c | S4 | fb5 high | Prior close | Recent failed breaks | Selector-searched |
| C1-S4-d | S4 | vol_exp low | Prior close | No volatility expansion | Seen (volatility group, 2019–2021) |

"Selector-searched" means EX1's ridge and cell selectors used the feature on training folds; per-cell outcomes were
never printed. Under the owner's rule such conditions are usable for development research, but they can never
count as independent confirmation on 2017–2021. The ledger records this (`seen_before`).

## 3. Statistics for each condition

**Primary statistic:** net points per trade when the condition holds, minus net points per trade when it does not.
* Over all eligible, classifiable DEV sessions.
* Session-level stationary block bootstrap (mean block 5 sessions, B = 5,000); one-sided p.

**Reported alongside, all prespecified:**
* **Against no trade:** the conditional mean versus 0.
* **Against the unconditional strategy.**
* **Matched-frequency control:** circular shifts of the condition's own label sequence (same frequency, same
  persistence); p_shift.
* **Simple alternative filters**, fixed in advance:
  * Monday or Tuesday;
  * the previous session up.
* **Costs:** stress-cost mean.
* **Distribution:** median, win rate, 5% and 1% expected shortfall, maximum drawdown, longest losing streak.
* **Exceptional trades:**
  * trimmed mean without the top 5% of trades;
  * the top 5%'s share of total P&L.
* **By period:**
  * by year;
  * leave each year out;
  * excluding 2020-02-01 to 2020-06-30;
  * the two halves, 2017–2019 and 2020–2021.
* **Episodes:** runs of on-sessions, cut into blocks of at most 20 sessions:
  * the count;
  * the share positive, with a binomial sign test;
  * an episode-cluster bootstrap;
  * the largest episode's share;
  * the largest year's share.
* **Value:** dollars per year per contract.
* **Drift attribution:** directional bias × market drift, against timing.
* **Recurrence:** frequency and number of episodes per year.

## 4. Multiplicity

| Scope | m | Contents |
|---|---|---|
| Within the pilot | 16 | The 16 conditions |
| Family (used for evidence grading) | 52 | The 16, plus the 26 prior Aurum p-values recorded in `ex1_results.json`, plus the 10 EX1 candidates |

## 5. Evidence grading (mechanical; `priority.grade`)

**A condition reaches `SUPPORTED_MECHANISM_DEV` only if every one of these holds:**
* Family-Holm p < 0.05.
* It beats no trade, the unconditional strategy and the matched-frequency control (each p < 0.05).
* Stress mean > 0.
* Positive with each year left out, and positive excluding the 2020 shock.
* Trimmed mean > 0.
* Episodes: a majority positive, a significant episode bootstrap, no episode above 50% of P&L, and no year above 50%.
* Frequency ≥ 15%, and value ≥ $1,000 per year.
* **Falsification:** both halves (2017–2019 and 2020–2021) positive, **and** drift explains no more than half of the
  conditional gross mean.

**Otherwise:**

| Result | Level |
|---|---|
| Significant on one comparison, mechanism prespecified | `PLAUSIBLE_MECHANISM` |
| Significant on one comparison, mechanism not prespecified | `OBSERVED_CORRELATION` |
| Not significant | `NOT_SUPPORTED` |

**Ceiling.** Nothing can exceed `SUPPORTED_MECHANISM_DEV`: no independent data is available (§7).

## 6. B: exploratory discovery, and the winner/loser investigation (development only)

**Exploratory discovery.**
* **Discovery 2017–2019:**
  * every catalogue feature known before the strategy's earliest entry;
  * each as a high and a low causal tercile, plus the calendar flags;
  * a minimum of 20 sessions on and 20 off.
* **Ranking:** Benjamini–Hochberg; candidates with q < 0.10, at most 3 per strategy.
* **Chronological check 2020–2021** (`DEV_CHRONO_CHECK`): same rule, development evidence only.
* **Ceiling:** an exploratory result can never exceed `OBSERVED_CORRELATION` (`priority.grade`).

**Winner/loser investigation, per strategy.**
* P&L concentration: the top and bottom 1%, 5% and 10% of trades.
* The 15 largest winners and 15 largest losers, with **only the features known before each entry** (later ones
  blanked).
* Scan for profitable and losing 20- and 60-session periods. Each period is judged against the best and worst window
  of re-timed sessions (a scan-statistic null).
* Drift attribution.
* Winners against losers **and** against all eligible opportunities, for every pre-entry numeric feature:
  * permutation p with labels shuffled within year;
  * Holm and Benjamini–Hochberg across features.
* By year.

**Labels:** all DESCRIPTIVE or EXPLORATORY. Every condition examined is a ledger row (`conditions_ledger.csv`).

## 7. C: independent confirmation

**None is possible under this authorisation.**
* VAL is not accessed, by owner instruction.
* 2010–2016 is not held.

**Options for a later, separately approved stage** (each with Holm across the frozen batch, t ≥ 3.0 and a deflated
Sharpe ratio above 0.95):
* CME VAL 2022–2023, never used for this family; about $2.56 at the earlier quote;
* CME 2010–2016 1-minute data, never used by Aurum; $9.05 at the earlier quote.

## 8. Power (from published spreads; `READINESS_REPORT.md` §5)

The spread per trade comes from EX1's published intervals: S1 65.4, S2 33.4, S3 39.8, S4 53.9 points.

**Smallest detectable difference** (80% power, family Holm first step):

| Strategy | Tercile conditions | Event conditions |
|---|---|---|
| S2, S3 | about 9–10 pts | about 15 pts |
| S1, S4 | about 19–23 pts | up to 29 pts |

**Interpretation.** Unconditional effects are about ±2 points, so only large conditional effects can be detected.
"Not supported" must be read as "not detectable here", **not** as "absent".
