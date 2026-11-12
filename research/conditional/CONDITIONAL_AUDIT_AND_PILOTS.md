# Conditional Edge Discovery: Phase 1 Audit and Pilot Proposal (2026-11-12)

**Status: PROPOSAL FOR APPROVAL.**
* **No outcome-driven analysis was run for this document.** Only file structure, row counts, dates and hashes were
  read.
* The figures for detectable effect sizes are derived from confidence intervals already published in the registry.
* **Spend: $0.** No protected data was opened.

**Supporting files** (all in `research/conditional/`):

| File | Contents |
|---|---|
| `audit_inventory.py` → `audit_inventory.json` | Structural inventory of every registry row, with hashes |
| `seen_conditions.json` | Every conditional split whose outcome has already been viewed |

---

## 0. The main constraint, stated first

Almost every natural condition has **already been looked at** on the held 2017–2021 data:
* volatility tercile;
* calendar year;
* drawdown state;
* session;
* event type.

The record (`seen_conditions.json`) shows where:
* **A/B families:** `regime.json` has year and volatility-tercile breakdowns, pooled over DEV and VAL.
* **EX1:** a printed rv20 tercile × strategy table, plus four conditional hypotheses and two feature selectors.
* **ONZ:** breakdowns by session, direction, zone age and catalyst.
* **Academic pilot:** volatility and drawdown breakdowns for six hypotheses.

The held data also contains **few independent market episodes** (structural counts, 2017–2021):

| Measure | Count |
|---|---|
| Regular-hours sessions | 1,017 (956 with a usable previous close) |
| High-volatility spells (causal tercile) | 19, of which only 9 last at least 5 sessions |
| Spells of ≥ 10% below the 252-day high | 17 short runs forming **about 6 distinct episodes**: Feb 2018, Q4 2018, mid-2019, Mar–May 2020, Sep–Nov 2020, Mar 2021 |
| Trailing one-year return negative | 1 session |
| Scheduled FOMC days testable on the grid | 22 |

**Consequence.** A condition defined by volatility or drawdown rests on roughly **6–19 independent episodes**, not
on hundreds of trades. Earlier results show the same pattern repeatedly: apparent edges concentrated in **2020**.

| Result | 2020 share |
|---|---|
| EX1 H4 | +21.3 pts/trade on 29 trades in 2020, near zero in other years |
| EX1 H1 | +4.5 pts in 2020, −1.1 in 2019 |
| Pre-FOMC drift | 129 bp per event in 2020 |
| European-open hour | 2020 the strongest year |

A conditional engine on this data will mostly rediscover "2020 was different". The pilots below are built to detect
and reject that.

---

## 1. Audit: what is recoverable

### Recoverability classes (75 registry rows)

| Class | Rows | Meaning |
|---|---|---|
| Trade-level stored | 27 | Per-trade, per-signal or per-day outcome rows on disk |
| Regenerable | 27 | Frozen code plus held data reproduce the rows deterministically; only aggregates are stored |
| Forecast-level stored | 1 | M-R1 demo decisions (21 records; no predictive claim) |
| Aggregate only | 6 | Premise, prop-firm and execution checks: L1, P2, P1, X1, P8-F1, P8-F2 |
| Not run (designed or blocked) | 14 | A5, B-C, B-D, A-INT, B-INT, OF-F2, OF-F3, MD-F3, O1–O3, MR2-H1 to MR2-H3 |

### Families with trade-level or regenerable records

| Family | Records | Data source | Outcomes already seen | Conditional work already done | Limitations |
|---|---|---|---|---|---|
| **FA: Model A, sweep-and-reclaim** (A1–A4) | DEV 344 / 491 / 400 / 1,126 trades; VAL 165–562. Columns: session, bar, direction, R, exit, reason | LSE vendor 1-minute tape | DEV and VAL | Year and volatility tercile, pooled DEV+VAL | The LSE tape differs from CME: 69% of CME prints; > 1 tick on 9.5% of minutes. No timestamps in the rows (session and bar indices into the LSE grid) |
| **FB: Model B, value area and levels** (B-A, B-B, B-Bt, B-E, B-F) | DEV 2,723 / 713 / 760 / 292 / 137 trades. Also 3,311 **CME** BV2-VA signals (588 sessions), with no CME outcomes computed | LSE; signals rebuilt on CME | DEV and VAL (LSE) | Year, volatility tercile, level-filter value | As FA. Signals cluster (about 5.6 per session) |
| N1 and V2 re-runs | Aggregates; rows regenerable | LSE | DEV and VAL | Inherits FA/FB | As FA |
| **EX1: intraday S1–S4** | 968 sessions with net points, R, trade count and cost per strategy. 13 ex-ante features with decision times; 3 hindsight descriptors labelled outcome-side | CME ohlcv-1m DEV | DEV, walk-forward out-of-sample 2019–2021 | rv20 tercile table; H1–H4; tercile-cell and ridge selectors | Rows are per day, not per trade (S3 has up to 2 trades per day). **VAL never used for this family** |
| SDZ | 9 primary trades; 91 post-hoc | CME RTH | DEV | Year, ATR regime, rebound size | Too small |
| ONZ | 1,512 signals; 466 trades (P1) and the other policies; matched controls | CME full session | DEV | Session, direction, age, catalyst, year | **Closed by owner**: no variants without a new economic hypothesis. Excluded from pilots |
| E1-S1 | 681 signals with absorption features | mbp-1 pieces + CME | DEV stage 1 | A1, A2 frozen tests | Order-book pieces cover 119 sessions only |
| E-ECON-0 | 159 trades in 4 sessions (2021) | mbp-1 | DEV | — | Closed: not economic |
| Academic pilot (12 hypotheses) | Per-day rows regenerable from frozen `repro.py` | CME full session | DEV | Volatility, drawdown, year, release kind, after-sell-off | — |

### Protected data present on local disk (never opened)
* `aurum_data/raw/NQ_1m_2022_2026.parquet` (LSE 2022–2026, which includes the holdout);
* 10 mbp-1 pieces dated 2022 or 2023;
* `e1/e1_val_exact_windows.csv`;
* the VAL tables inside `trades_dev_val.pkl`.

**Requirement for the engine:** a hard guard that refuses any row dated 2022-01-01 or later and any of these files.
This is acceptance criterion **E3** in §6.

### Earlier conclusions are preserved
Nothing in this programme edits a registry row, a verdict or a knowledge-base entry. Conditional findings become new
rows and new entries that link to their parents.

---

## 2. Market features already available (point-in-time)

| Group | Feature (source) | Known at |
|---|---|---|
| Volatility | rv20, vol_exp = prior-session RV / rv20 (`regime/features.py`); rv20 percentile, vol_state, rv60, rv252, vol ratio (M-R1 `conditions.py`); 30-minute realized variance and the H23 long-memory forecast (`academic/pilot/repro.py`) | Previous close |
| Trend and drawdown | ret_20 / 60 / 252, long_trend, drawdown from the 252-session high, governed regime (M-R1); prev_eff, the prior-day efficiency (EX1) | Previous close |
| Overnight | gap, on_range, open_vs_va (EX1); full Globex 1-minute grid: Asia, Europe, night return (`onz_data.py`) | 09:30–09:31 |
| Opening range | or_width, or_drive, relvol30, eff30 (EX1) | 10:00 |
| Market structure | va_width, prior VAH/VAL, fb5 = share of recent failed breaks (EX1); zone definitions (ONZ, SDZ) | Previous close or intraday |
| Volume and liquidity | Per-minute volume and trade flags (grid); relvol30. **No bid/ask or signed flow** outside 119 + 20 order-book sessions | Intraday |
| Events | FOMC (37 scheduled, 6 unscheduled), NFP 57, CPI 57 for 2017–2021 (`onz/catalysts.json`); the 2010–2016 calendar (`mr2/calendar_2010_2016.json`) | Known in advance |
| Contract and roll | Roll windows, segment ids, degraded days (`onz_data.py`, `e1/dev_degraded_days.json`). Options-expiry dates are derivable from the calendar (third Friday), not yet built | Known in advance |
| Calendar | Day of week, month, holiday adjacency (`mr2.us_market_holidays`) | Known in advance |
| Costs | Base 0.725 / stress 1.30 points per round trip; the EX1 per-strategy cost model | — |
| **Not available** | VIX, options open interest or gamma, earnings, unscheduled news, ES and other markets, true order imbalance | — |

**Leakage-prone fields already present in stored files**, which must never be used as conditions:
* EX1 `day_range_rel`, `day_eff`, `close_loc`;
* ONZ `ret*_u`, `mfe*`, `mae*`;
* SDZ post-break fields;
* any `exit_*` column.

---

## 3. Proposed pilots (three families)

**Common design.** It applies to all three pilots. Each pilot is preregistered and frozen before any outcome is
computed.

**a. Conditions come from mechanisms, not from a grid.**
* Each condition states its feature, its availability time, its expected sign and the mechanism it tests.
* At most **4 conditions per strategy**.
* Conditions listed in `seen_conditions.json` for that slice are **excluded from discovery**. They may appear only
  as frozen confirmation tests on unseen data.

**b. Thresholds come from discovery data only.** Terciles are computed on 2017–2019, then frozen.

**c. Chronological split.**

| Role | Years | Status |
|---|---|---|
| Discovery | 2017–2019 | — |
| Confirmation | 2020–2021 | **DEVELOPMENT ONLY**: aggregate outcomes for these years are already seen |
| Independent replication | Data never used for the family (§5) | Needs owner approval |

**d. Comparisons for every condition** (Phase 3, items 4 and 5):
* the unfiltered strategy;
* no trade;
* a random filter with the same frequency and the same persistence (block-shifted labels);
* two simple alternative filters fixed in advance:
  * day of week;
  * the previous day's direction.

**e. Robustness required before a condition counts as "promising"** (Phase 3, items 6 to 8):
* **Leave one out:** the effect survives leaving out any single year, and leaving out 2020-02 to 2020-06.
* **Episodes:** the sign is positive in a majority of distinct episodes. The binomial test runs over episodes, not
  trades.
* **Extreme trades:** it survives removing the top 5% of trades.
* **Costs:** net at stress costs is above zero.
* **Frequency:** the condition holds on at least 15% of sessions, and the gain is at least $1,000 per year per
  contract versus no trade.

**f. Multiplicity.**
* Holm across all conditions in the pilot **plus** the family's prior tests, for any familywise claim.
* Benjamini–Hochberg at q = 0.10 only to rank candidates for confirmation.
* A deflated Sharpe ratio for anything selected.

### Pilot C1: EX1 intraday family (S1 opening-range breakout, S2 intraday momentum, S3 VWAP reversion, S4 gap fade)

**Why this family.**
* Its trade-level rows and 13 ex-ante features are already stored, so the pilot needs no regeneration.
* The data is CME.
* The family is negative or inconclusive.
* **VAL has never been used for it**, so a genuinely chronological replication exists for $2.56 (an earlier quote,
  to be re-quoted) with owner approval.

**Excluded as already seen:**
* rv20 for every strategy;
* or_width for S1;
* open_vs_va for S3.

**Proposed conditions** (16 cells; each is the top or bottom tercile of a discovery-period feature unless stated):

| Strategy | Condition | Mechanism tested | Expected sign | Known at |
|---|---|---|---|---|
| S1 | relvol30 high | Volume confirms information arrival at the open | + | 10:00 |
| S1 | 08:30 scheduled release that morning | News arrives before the open | + | Known in advance |
| S1 | \|gap\| high | Overnight information still being priced | + | 09:31 |
| S1 | prev_eff high | Trend persistence | + | Previous close |
| S2 | Options-expiry Friday or expiry week | Gamma-hedging concentration (Baltussen et al.) | + | Calendar |
| S2 | \|or_drive\| high | A strong first-half-hour move continues | + | 10:00 |
| S2 | 08:30 release day | Gao et al.: stronger "on major macroeconomic news release days" (verified quote, `hypotheses.json` H01) | + | Known in advance |
| S2 | relvol30 high | Informed trading or late-informed flow | + | 10:00 |
| S3 | on_range low | Quiet overnight, so a balanced auction | + | 09:30 |
| S3 | eff30 low | Rotational open | + | 10:00 |
| S3 | No scheduled release that day | No information shock | + | Known in advance |
| S3 | va_width high | Prior day accepted a wide value area | + | Previous close |
| S4 | No 08:30 release | The gap is not news-driven | + | Known in advance |
| S4 | on_range low with \|gap\| ≥ threshold | A gap without overnight price discovery | + | 09:31 |
| S4 | fb5 high | Recent failed breaks, so mean-reverting conditions | + | Previous close |
| S4 | vol_exp low | No volatility expansion | + | Previous close |

**Sample and power.**
* **Discovery 2017–2019:** S1 544 trades, S2 557, S3 491 days, S4 359. A tercile holds about 120–185.
* **Confirmation 2020–2021:** S1 401, S2 410, S3 346 days, S4 240.
* **Spread of S2 net points per trade:** about 33 points, derived from EX1's published interval ±2.6 on 614 trades.
* **Smallest detectable effect:** in a confirmation tercile (about 137 trades), with 3 frozen conditions (one-sided
  α = 0.017, 80% power), the smallest detectable conditional gain is about **8.5 points per trade**. The family's
  unconditional effects are about ±2 points.
* **Expected result:** the pilot will most likely confirm nothing. That is a useful answer: it bounds what
  conditioning can add to these strategies on held data.

**Multiplicity.** Holm across m = 36 prior hypotheses + 16 = **52**.

**Episodes.** Volatility-state and drawdown conditions are excluded here, so the condition episodes are mostly daily
and close to independent: events 90 + 22, and about 38 monthly expiry Fridays (the quarterly ones fall in the excluded roll weeks). Clustering is handled by session.

### Pilot C2: Model B value-area family, moved onto the CME tape

**Why this family.**
* It has the largest trade sets: B-A has 2,723 DEV trades, and 3,311 BV2-VA signals have already been rebuilt on
  CME.
* It is negative everywhere.
* Its mechanism (auction theory: value-area rejection on balanced days) makes **sharp conditional predictions**: it
  should work on balanced days and fail on trend days.

**Required first step (R0).** Compute outcomes for the frozen BV2-VA rules on CME bars, as an
implementation-reproduction check. Earlier results come from the LSE tape. This is a **new outcome computation**, so
it is frozen and run before any condition is examined. If the unconditional CME result differs materially from the
LSE result, the discrepancy is reported before conditioning starts.

**Proposed conditions** (6; vol tercile excluded as seen):

| Condition | Mechanism | Expected sign |
|---|---|---|
| Open inside the prior value area | Balanced auction; value accepted | + |
| on_range low | No overnight imbalance | + |
| prev_eff low | Rotational prior day | + |
| Signal between 10:30 and 14:30 vs the open hour | The opening-drive period is trend-prone | + |
| Non-event day | No information shock | + |
| relvol30 low | No directional flow | + |

**Sample and power.**
* Discovery 2017–2019: 1,848 signals. Confirmation 2020–2021: 1,463 signals across about 260 sessions.
* Inference is by session. The B-A published interval implies a spread of about 1.06 R per trade; clustered, the
  smallest detectable gain in a tercile is about **0.2 R**.

**Independence.** VAL outcomes for the B family were computed and viewed (LSE). VAL is therefore **not independent**
for this family, and C2 is **DEVELOPMENT ONLY** unless 2010–2016 data is bought.

### Pilot C3: academic session and event family (European-open hour H16a, pre-FOMC H08a)

**Why this family.**
* It is inconclusive, and its conditions are **stated by the papers in advance**, the best defence against
  inventing explanations:
  * W16: overnight returns are "higher following days with greater end-of-day levels of the VIX", and reversals
    "following market sell-offs are much stronger" (verified quotes);
  * the pilot already observed that the hour's mean sat in high volatility (+2.9 bp) and in drawdowns (+6.2 bp).
* **These conditions have been seen on 2017–2021**, so C3 runs **only on unseen data**. On held data it has no
  evidential value and will not be run.

**Frozen confirmation tests** (4):
1. H16a in the high-volatility tercile;
2. H16a after a down regular session;
3. H08a event-minus-other in high vs low volatility;
4. H16a in drawdown ≥ 10%.

Each test is compared with H16a unconditional, with a random filter of equal frequency, and with no trade.

**Data options.**
* **2010–2016 hourly** (quoted $0.739, the M-R2 dataset): supports the 02:00 → 03:00 hour and a 13:00 → 13:00
  FOMC window. This would share M-R2's discovery set; both families' accounting must record it.
* **2010–2016 1-minute** (quoted $9.05): supports everything.
* **CME VAL 2022–2023:** never used for academic-pilot families.

**Power** (1-minute 2010–2016):
* about 1,700 sessions; a volatility tercile holds about 570;
* the H16a spread is about 17 bp per day (from the pilot's interval);
* the smallest detectable effect is about **2.2 bp** at α = 0.0125.

The pilot observed +2.9 bp in high volatility. A real effect of that size is detectable; the published decay prior
suggests a smaller one.

---

## 4. Risks and how each is controlled

| Risk | Where it arises | Control |
|---|---|---|
| Hindsight features | Day range, close location, MFE/MAE, exit fields in stored files | Each feature carries an availability timestamp, asserted to be before entry. Hindsight columns are on a deny list. A prefix-invariance test reuses `features.py` |
| Thresholds learned on all data | Terciles, value areas | Thresholds fitted on discovery years only and frozen. Unit test: a threshold does not change when confirmation data changes |
| Seen conditions reused as discoveries | Volatility, year, drawdown, event kind | `seen_conditions.json` is checked mechanically. A seen condition on a slice cannot enter discovery there |
| Few episodes | Volatility and drawdown regimes (6–19 episodes) | Inference and sign consistency over episodes; leave-one-episode-out; mandatory exclusion of 2020-02 to 2020-06 as a robustness check |
| A few extreme trades | Heavy tails (EX1 S2 spread about 33 points) | Top-5% trimming check; median and win-rate reported; tail loss (5% and 1% expected shortfall) |
| Multiple comparisons | Many cells × strategies × families | A fixed small list (≤ 4 per strategy); Holm over pilot + family history; BH only for ranking; deflated Sharpe ratio |
| Garden of forking paths | Choices of window, threshold, exit | Everything frozen before outcomes. Sensitivities are limited to 3 prespecified neighbours and reported as a surface |
| Tape mismatch | A/B results on LSE | C2 recomputes on CME first (R0) |
| Protected-data leakage | Files of 2022 or later on disk | A hard date guard and a file deny list (E3) |
| Overlapping signals | C2 clusters; S3 two trades per day | Session-level aggregation; block bootstrap over sessions |
| Explaining noise | Phase 4 | Each pattern gets competing explanations, with "statistical coincidence" always one of them; at least one falsification test per explanation (§5) |

---

## 5. Telling a genuine conditional edge from coincidence

A condition advances only through these evidence levels, and only in order:

| Level | Meaning | Requirement |
|---|---|---|
| `OBSERVED_CORRELATION` | Seen in discovery | Discovery p < 0.05 with the expected sign. BH-ranked |
| `PLAUSIBLE_MECHANISM` | Has a stated economic reason | The mechanism was stated **before** discovery. Not "found" afterwards |
| `SUPPORTED_MECHANISM_DEV` | Passes its falsification tests on held data | Confirmation 2020–2021 positive at stress costs; all robustness checks in §3e; beats the random equal-frequency filter and the two simple filters; mechanism-specific predictions hold (below) |
| `INDEPENDENTLY_VALIDATED` | Replicates on data never used for the family | VAL or 2010–2016, once, with Holm across the batch, t ≥ 3.0, and deflated Sharpe ratio > 0.95 |

**Mechanism-specific falsification tests** (examples, frozen with the pilot):

| Pilot | Explanation | Prediction that would refute it |
|---|---|---|
| C1 S2 | Gamma hedging | No larger effect in expiry weeks, and no concentration in the last 30 minutes |
| C1 S2 | Volatility expansion | If the effect scales with range but not with the direction of the morning move, it is volatility exposure, not momentum |
| C1 S2 | Statistical coincidence | Predicts no episode-level consistency, and an effect confined to one year |
| C2 | Auction theory | The effect must be larger on balanced days and **negative** on trend days (open outside value, high gap). A uniform effect refutes it |
| C3 | Inventory risk | The effect is concentrated after sell-offs, in the first minutes of 02:00–03:00, and partly reverses the previous close |
| C3 | Risk premium | Positive in every volatility state, scaled by volatility. A sign change across states refutes it |

Not every winning trade needs a cause. A pattern that fails these tests is recorded as `OBSERVED_CORRELATION` and
closed.

---

## 6. Implementation plan and acceptance criteria (engine before any outcome search)

| Step | Deliverable | Acceptance criterion |
|---|---|---|
| E1 | **Trade store**: one normalized table per family (experiment, variant, trade id, entry and exit timestamps, direction, entry and exit prices, gross, cost, net points and R, data source, split, code commit) | Every recovered table **reproduces its published aggregates exactly** (e.g. EX1 U1 +1.61 pts, 596 trades). Any mismatch is reported, not fixed silently |
| E2 | **Feature store**: EX1 features, M-R1 conditions, onz-grid overnight features and calendar or expiry flags, each with an availability timestamp | Prefix-invariance and future-perturbation tests pass. No feature's availability time is after the entry time of any trade it labels |
| E3 | **Protection guard** | Refuses rows ≥ 2022-01-01 and the listed files. A test attempts to load each protected file and must be refused |
| E4 | **Seen-conditions check** | A condition on the ledger cannot be registered for discovery on its slice (tested) |
| E5 | **Conditional evaluator**: net expectancy, intervals by session block bootstrap, tail loss, drawdown, streaks, frequency, value per year, random equal-frequency filter, leave-one-year and leave-one-episode out, trimming, cost sensitivity | Synthetic suite: (a) **200 null datasets**: familywise false positives ≤ 5% under the full procedure; (b) **planted condition at the smallest detectable effect**: found in ≥ 80% of runs; (c) planted effect confined to one episode: rejected by the episode rule in ≥ 90% of runs |
| E6 | **Conditional Mechanism Registry**: JSON entries compatible with the M-R1 knowledge base (`learned_at`, scope, `ADVISORY_ONLY`) | Fields as Phase 6 lists. Validation status is one of the four levels in §5. Only `INDEPENDENTLY_VALIDATED` entries may be described as a "favourable environment match". **No entry can trigger an order** (tested, as in M-R1) |
| E7 | **Pilot preregistrations C1, C2 (with R0), C3** | Owner approval of the frozen condition lists before any outcome is computed |

**Pilot verdicts.** Each condition ends in one of the four §5 levels or `NOT_SUPPORTED`. Every condition gets a ledger
row, including the negatives.

### Phase 7: the bounded research loop (design summary; built after the pilots)
* **Priority score** = expected information gain × economic relevance × independence of the available data ÷ cost.
  * Expected information gain comes from the power analysis: zero when the smallest detectable effect exceeds any
    plausible effect.
  * Independence is zero when the slice is listed for that condition.
* **Duplicate blocking.** The knowledge base's `check_proposal`, plus the seen-conditions ledger, blocks a test that
  repeats a family, mechanism and data slice already examined.
* **Futility stop.** When a family's cumulative tests on a slice push the Holm threshold beyond what that slice can
  reach for a plausible effect, the slice is closed for that family. Only new data reopens it.
* **Retention.** Negative and inconclusive conditions are kept as knowledge-base entries, with scope and review
  date.
* **Limits.** At most 3 frozen conditions per family per independent dataset, and one VAL use per batch, as in the
  standing programme rule.

---

## 7. Recommendation and what needs approval

| Order | Pilot | Cost | What it can deliver |
|---|---|---|---|
| 1 | **C1** EX1 intraday family | $0 (stored data). VAL confirmation $2.56, a later and separate approval | Development evidence; a clean route to independent confirmation |
| 2 | **C2** Model B on CME | $0 | A CME R0 check of the B family, plus development evidence |
| 3 | **C3** academic session and event family | Needs data: $0.739 hourly or $9.05 1-minute 2010–2016, or VAL | The only pilot whose conditions are fixed by the literature. **Not run on held data** |

**Decisions requested:**
1. Approve building the engine (E1–E6) at $0.
2. Approve, amend or reject the condition lists for C1 and C2.
3. Say whether C3 should wait for a data decision, or be dropped.
