# Academic Research Pilot — Preregistration (frozen 2026-11-11, before any outcome was computed)

**Scope:** the 27 approved papers; $0 new spend; held data only. Every result is **development evidence (stage R1)**.
The held CME NQ 2017–2021 data has been explored by more than 40 earlier Aurum tests. Nothing in this pilot can count
as independent validation (protocol §4).

**Frozen code:**
* `repro.py` — rules;
* `run_pilot.py` — evaluation and verdict rules;
* `test_repro.py` — 13 specification, leakage, no-edge and planted-edge tests, all passing on synthetic data;
* `build_registry.py` → `hypotheses.json` — the extraction record: 34 claims, 37 quotes verified, 0 failed.

The real-data run happens once, after this file is committed.

**Seen before the freeze:** structural counts only (number of sessions, events and months; below). No return, mean,
or statistic on real data.

## 1. Data
* **Grid:** `research/two_model/onz/onz_data.build()`.
  * Sessions are 1-minute, 18:00 → 17:00 ET; 1,227 sessions from 2017-04-03 to 2021-12-31.
  * Roll windows (the day before the roll Thursday to 8 days after) and degraded sessions are excluded.
  * A return never spans two contracts or a missing session.
* **Usable sessions:**
  * a "regular session" needs at least 380 traded minutes between 09:30 and 16:00 (1,017 sessions; 956 with a
    previous close);
  * a "full session" needs at least 1,200 traded minutes (953 days for H23).
* **Catalysts** (`research/two_model/onz/catalysts.json`): 37 scheduled FOMC statements (14:00 ET), 57 NFP and 57
  CPI releases (08:30 ET).
* **Structural counts (pre-freeze):**

  | Test | Events or units |
  |---|---|
  | H08a | FOMC 22 testable of 37 |
  | H08b | NFP + CPI 90 |
  | H09 | announcement days 112 |
  | H16b | sell-off days 421 |
  | H04 | 41 months |
  | H05 | 17 months |
  | H20 | 52 months |
  | H23 | 550 estimation days, 403 out-of-sample days |

* **Recorded deviation: roll weeks.** The FOMC meetings lost to roll-window exclusion are mostly the March, June,
  September and December meetings, which coincide with the quarterly roll. H08a therefore omits most
  Summary-of-Economic-Projections meetings. This is a limitation of the held grid, not a choice.

## 2. Costs
NQ, $20 per point, 1 tick = 0.25 points:
* **base:** 0.725 points per round trip (1 tick per fill plus $4.50);
* **stress:** 1.30 points (2 ticks per fill plus $6.00).

Also reported:
* +1, +2 and +3 ticks per fill;
* the break-even cost (the gross mean).

Monthly strategies (H04, H05, H20) pay half a round trip per unit change in position, plus one round trip per unit
held through a quarterly roll.

## 3. Hypotheses implemented (12) and the primary test of each
One-sided tests in the direction the paper claims:
* p-values for differences between event and other days, and for means, come from a stationary block bootstrap with
  B = 5,000: mean block 10 days, or 3 months for monthly series;
* H23 uses a Diebold–Mariano test with Newey–West variance (lag 10).

| ID | Paper | Rule (provenance in `hypotheses.json`) | Primary statistic |
|---|---|---|---|
| H02a | Baltussen et al. 2021 | Signal: log(15:30 / previous 16:00). Trade at the 15:31 close in the signal's sign; exit 16:00 | Gross points per trade > 0 |
| H04 | Moskowitz, Ooi & Pedersen 2012 | Month t position = sign(sum of the previous 12 monthly returns) | Net monthly return (bp) > 0 |
| H05 | Hurst, Ooi & Pedersen 2017 | Month t position = mean(sign 1m, sign 3m, sign 12m) × 10% / (36-month std × √12) | Net monthly return > 0 |
| H08a | Lucca & Moench 2015 | 13:45 previous session → 13:45 on FOMC day, vs the same window on other days | Event − other mean (bp) > 0 |
| H08b (control) | same | 08:15 → 08:15 before NFP and CPI | Two-sided; expected null; outside the pilot Holm |
| H09 | Savor & Wilson 2013 | 16:00 → 16:00 return on FOMC, NFP or CPI days vs other days | Event − other > 0 |
| H15a | Cliff, Cooper & Gulen 2008 | Night = previous 16:00 → 09:30; day = 09:30 → 16:00 | Mean(night − day) > 0 |
| H15b | same | First hour 09:30 → 10:30 | Mean < 0 |
| H16a | Boyarchenko, Larsen & Whelan 2023 | 02:00 → 03:00 ET return | Mean > 0 |
| H16b | same | 02:00 → 03:00 after a negative previous regular session vs after a positive one | Difference > 0 |
| H20 | Moreira & Muir 2017 | Weight ∝ 1 / previous-month realized variance, scaled to buy-and-hold volatility | Sharpe(managed) − Sharpe(buy-and-hold) > 0 |
| H23 | Andersen, Bollerslev, Diebold & Labys 2003 | AR(5) on (1 − L)^d log realized standard deviation from 30-minute returns; d by GPH on the estimation sample | QLIKE loss: GARCH(1,1) − VAR-RV > 0 |

**Secondary reported measures** (none of these changes a verdict except as written in §6):
* sensitivities: H02a entry at 15:30; H08a window 13:30; H20 with 1/volatility weights; H23 with d fixed at the
  paper's 0.401, VAR-ABS and RiskMetrics;
* by year, and by condition: causal 20-day volatility tercile, and drawdown at least 10% below the 252-day high;
* win rate, maximum drawdown, worst trade, Sharpe, alpha and expected shortfall (H20), and Mincer–Zarnowitz R² (H23).

## 4. Assumptions fixed before outcomes (each is a deviation; see `hypotheses.json`)
* **Instrument:** NQ in place of SPY, SPX, ES or the 67-market universe.
* **Timing:**
  * the 16:00 ET reference close;
  * the pre-FOMC window ends at 13:45, 15 minutes before the 14:00 release (paper: 2:00 pm before a 2:15 pm release);
  * the H02a entry at 15:31.
* **H16b:** order-imbalance proxy = the previous regular-session return.
* **H20:** the functional form (1/RV, monthly).
* **H23:**
  * a univariate AR(5) (the paper's VAR has 5 lags on two FX rates);
  * the split at 2020-01-01;
  * normal-theory maps from log-scale forecasts to variance.
* **H05:** a 36-month equal-weight volatility estimate, applied to a single market.
* **Monthly returns** sum only the available days (roll weeks are missing); months with at least 10 days.
* **Condition label:** NQ's trailing one-year return was negative on only one day in 2017–2021, so the drawdown
  label replaces the one-year-trend label used in M-R1.

## 5. Multiplicity
* **Holm across the 11 primaries** (all except the H08b control). Holm within each mechanism family is also
  reported.
* **Ledger:** each hypothesis is one row in `EXPERIMENT_REGISTRY.csv` with its variants listed. The sensitivities are
  counted as trials in the row.
* **Programme rule:** no R3 claim is possible from this pilot. Promising results become candidates for a separately
  preregistered test on unused data, with Holm across that batch, t ≥ 3.0 and a deflated Sharpe ratio above 0.95
  (protocol §8).

## 6. Verdict rules (mechanical, `run_pilot.classify`)

| Claim type | Verdict | Rule |
|---|---|---|
| Trading claims (H02a, H08a, H09, H15a, H15b, H16a, H16b) | `NEGATIVE` | Effect estimate ≤ 0 in the paper's direction |
| | `SUPPORTED_DEV` | Holm p < 0.05, **and** the net mean of the trade is above 0 at both base and stress costs |
| | `EFFECT_PRESENT_NOT_ECONOMIC` | Holm p < 0.05, but not net-positive at both cost levels |
| | `INCONCLUSIVE` | Otherwise |
| H04, H05 | `SUPPORTED_DEV` | Holm p < 0.05 |
| | `NEGATIVE` | Net mean ≤ 0 |
| | `INCONCLUSIVE` | Otherwise. With 41 and 17 months this is expected, and the result is descriptive |
| H20 | `SUPPORTED_DEV` | Holm p < 0.05, Sharpe gain > 0, **and** maximum drawdown no worse than buy-and-hold |
| | `NEGATIVE` | Sharpe gain ≤ 0 |
| | `INCONCLUSIVE` | Otherwise |
| H23 | `SUPPORTED_DEV` | Holm p < 0.05, **and** VAR-RV has both lower QLIKE and higher Mincer–Zarnowitz R² than GARCH |
| | `NEGATIVE` | VAR-RV is worse on both |
| | `INCONCLUSIVE` | Otherwise |

`SUPPORTED_DEV` means "the effect appears in explored data". It is **never** validated and never a trading
recommendation.

## 7. After the run
* **Failures:** each failure gets the protocol §10 investigation: cost sensitivity, publication timing, market
  transfer, regime, implementation, fragility and assumptions. There is no parameter change on this data.
* **Knowledge base:** findings enter it as advisory, scoped, point-in-time entries.
* **Bugs:** if the run exposes a bug, the fix is a disclosed amendment. The first-run output is kept.
