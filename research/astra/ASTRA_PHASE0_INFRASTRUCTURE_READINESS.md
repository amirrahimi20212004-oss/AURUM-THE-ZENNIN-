# ASTRA Phase 0: Infrastructure Readiness Report

| Field | Value |
|---|---|
| Directive | ASTRA-001, "Astronomical Market Intelligence & Hidden Cyclical Edge Discovery" |
| Date | 2026-12-01 |
| Phase | 0: infrastructure audit only |
| Status | **Report only.** Nothing is computed, downloaded, purchased, installed, run or committed. No market data was opened; only the metadata sidecars (`*.json`) were read |
| Verdict | **Phase 1 onwards is BLOCKED by owner decisions (§6).** No ASTRA experiment may start until they are taken |

**Evidence labels:** [V] verified in this audit · [R] reported by a committed document · [I] inference by this report · [U] unknown.

---

## 1. Executive summary

1. **Aurum contains no astronomical research or data** [V]. A repository-wide search for astro/lunar/moon/planet/ephemeris/sunspot/geomagnetic finds only incidental matches. None of them is an astronomical feature.
2. **ASTRA conflicts with ratified governance** [V]. GMI Ratification Record R5 lists as *not authorised*:
   * historical 2010–2021 evaluation;
   * any 2022+ access;
   * downloads and paid services;
   * new forecasting models;
   * additional research experiments;
   * live trading.

   ASTRA Phases 1–12 need several of these. The directive's top outcome tiers ("APPROVED FOR PAPER TRADING / CONTROLLED LIVE EVALUATION") also conflict with the standing ban on live and paper trading. **These are owner decisions. This report does not resolve them.**
3. **Most of the instrument universe is not held** [V]. Market data on disk covers **only CME NQ (Nasdaq-100) and ES (S&P 500) futures** (§3). Nothing is held for US30, GER40, XAUUSD, XAGUSD, FX, oil or Bitcoin. Treating ES/NQ as "US500/US100" would be a substitution of vendor and instrument, which the directive itself forbids.
4. **No clean confirmatory data exists for intraday NQ** [R]. The gap analysis (X-1) records that:
   * DEV 2017–21 is exhausted;
   * 2010–16 is partly used;
   * 2022+ is protected.

   GR-33 (the confirmatory alpha framework) is not ratified, and the GR-14 exposure ledger does not exist. **ASTRA can at present produce exploratory findings only.** A "VALIDATED" status would need forward data or a newly authorised, never-viewed dataset.
5. **No ephemeris library is installed** [V]: skyfield, astropy, ephem, pyswisseph and jplephem are all absent. statsmodels and scikit-learn are absent too. A £0 route needing no downloads exists: analytical ephemerides in numpy, implementing published algorithms (§4.2). Its accuracy is adequate for lunar phases and planetary aspects, but it must be verified against an authoritative ephemeris before use.
6. **The statistical power is low** [I], before any multiple-testing correction (§5). Mercury retrograde gives about 3 episodes a year. Only one solar cycle (Cycle 24) overlaps the held data, so **H-C3 cannot be tested at all**.

---

## 2. Existing infrastructure that ASTRA would reuse

| Need | Existing component | Status | Notes |
|---|---|---|---|
| Hypothesis registration | `aurum_core.discovery.research_unit` (wraps `research.hypotheses.register_hypothesis`); `hypothesis_engine` | IMPL-F [R] | Reuse; do not duplicate |
| Feature computation and registry | `aurum_core.feature_mining` (registry, categories, metadata, cache) | IMPL-F [V] | Astronomical features would be a new category. They are instrument-independent and deterministic |
| Permutation testing | `discovery.validation.run_permutation_test` | IMPL-F [V] | **Block permutation and circular-shift tests were not found** in `discovery` or `validation_evidence_engine` (searched by name) [V]. They would need building |
| FWER/FDR correction | Holm is used throughout the lab registry [V] | Lab scripts | Benjamini–Hochberg not located in the platform [U] |
| Protected-data guard (refuses 2022+ and protected files) | GMI-1 shared guard library [R] | Synthetic gates passed [R] | Mandatory for any ASTRA data loader |
| Point-in-time joins and availability stamps | GMI-1 availability-time controls; ACI three-timestamp fix [R] | Implemented [R] | Astronomical values are deterministic, but **provenance and the ephemeris version** must still be stamped |
| Experiment registry | `research/dossier/APPENDIX_A_EXPERIMENT_REGISTRY.md`; `research_registry` module | Exists [V] | ASTRA IDs would be added there |
| Exposure ledger (GR-14) | — | **MISSING** [R] | Needed before any confirmatory use |
| Confirmatory alpha (GR-33 Option T) | Draft only | **Not ratified** [V] | No confirmatory claim is possible until it is |
| Funded-account simulation | `research/two_model/src/prop.py`, `prop2.py` (Rulebook, lifecycle) | Lab code [V] | Its rulebooks are **generic templates, marked UNVERIFIED** in the code. Real firm rules would need to be sourced and verified |
| Monte Carlo | `monte_carlo_scenario_engine` | IMPL-F [R] | Reuse for Phase 10 |
| Baseline features (Model A) | `intelligence.RegimeEngine`, `analytics`, `edge`, `mr1.conditions`; session rules in docs/07 | Exists [R] | Must be frozen and versioned before any Model A vs Model C comparison |
| SMC structures (FVG, BOS/MSS, sweeps) | Fields exist in `edge`, **never computed** [R gap analysis] | Not built | The gap analysis advises against outcome tests of these on DEV (the mechanism class was refuted by L1) |

---

## 3. Market data inventory (metadata only)

| Dataset | Instrument | Span | Source | Status for ASTRA |
|---|---|---|---|---|
| `databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101` | NQ futures, 1m | 2010-06 to 2016-12 | Databento [V] | **Partly used** [R]. Use is blocked by R5 |
| `databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101` and `raw/NQ_1m_2017_2021.parquet` | NQ, 1m | 2017-04 to 2021-12 | Databento / CME DEV [V] | **Exhausted for confirmatory use** [R]. Exploratory use is blocked by R5 |
| `raw/ES_SP500_1m_2017_2021.parquet` | ES, 1m | 2017-04 to 2021-12 | [V] | Same DEV period. Use is blocked by R5 |
| `raw/NQ_1m_2022_2026.parquet` | NQ, 1m | 2022-01 to 2026-11 | [V] | **PROTECTED: may not be accessed** |
| `tick/`, `databento/mbp-1`, `trades_cache`, `f1f2_stageA` | NQ tick / MBP-1 samples | Sparse event days | [V] | Too sparse for ASTRA |
| `ohlcv-1h` samples | NQ | Two short windows | [V] | Not usable |

**Not held:** US30, GER40, XAUUSD, XAGUSD, EURUSD, GBPUSD, USDJPY, GBPJPY, AUDUSD, oil and Bitcoin, together with bid/ask history for any of them. XAUUSD was previously reached through the London Strategic Edge adapter, and **LSE data is barred** by standing constraint.

---

## 4. Astronomical data feasibility

### 4.1 Sources named in the directive

| Source | Content | Access | Status |
|---|---|---|---|
| NASA JPL Horizons / DE440 kernels | Planetary and lunar ephemerides | Free; download or API | **Download needs approval** |
| Swiss Ephemeris | Ephemerides | Free under AGPL, or a commercial licence | **Licence review needed** before any use |
| USNO | Moon phases, eclipses | Free API | Download needs approval |
| SILSO | Sunspot numbers | Free (CC BY-NC) | Download needs approval. Check the licence for commercial use |
| GFZ Potsdam | Kp and Ap indices | Free (CC BY 4.0) | Download needs approval |
| NOAA SWPC | Flares, solar wind, storms, F10.7 | Free | Download needs approval. Historical archives are spread over several products |

### 4.2 £0 route with no downloads (for owner consideration)

Published analytical algorithms (Meeus-style lunar theory and Keplerian or truncated series for the planets) can be written in numpy, which is already installed. Expected accuracy, to be verified and not assumed:
* lunar phase instants: about minutes;
* lunar distance and perigee timing: adequate for the daily level;
* planetary geocentric longitude: arcminutes for the inner planets, and coarser for Uranus, Neptune and Pluto without perturbation terms;
* retrograde stations: within about a day.

That is adequate for phase, aspect and retrograde categories, but **not** for intraday timing at the minute level. **Any implementation must be checked against an authoritative ephemeris at sample dates**, which itself needs one approved download or a manually supplied reference table. Solar and geomagnetic series have no £0 route: they are observations, not computations.

### 4.3 Collinearity with the calendar (structural, known in advance)

* **The Sun's ecliptic longitude is a deterministic function of the date of the year.** Every Sun-based feature is a seasonality feature, and Mercury and Venus elongations are tied to it.
* The lunar month (29.53 days) beats against the calendar month and weekday. Over 12 years the phase is not fully balanced across turn-of-month or weekday cells.
* Every astronomical variable must therefore be tested *conditional on* a frozen calendar baseline (month of year, weekday, turn of month, holidays, FOMC and macro calendar). Otherwise class 4 confounding (directive §14) cannot be excluded.

---

## 5. Power and multiple-testing outlook [I]

| Variable | Independent episodes, 2010–2021 | Comment |
|---|---|---|
| Lunar synodic cycles | ~148 | The best case. A daily-return contrast between new-moon and full-moon windows needs effect sizes of several bp/day to reach t ≈ 2 on about 3,000 NQ days with σ ≈ 1.2–1.4% |
| Perigee/apogee (anomalistic month) | ~160 | Similar |
| Mercury retrograde | ~37 | Weak |
| Other inner-planet retrogrades | ~7 (Venus), ~6 (Mars) | Very weak |
| Outer-planet conjunctions | 0–3 | Untestable |
| Solar cycle | 1 (Cycle 24) | **H-C3 untestable** |
| Geomagnetic storms (Kp ≥ 5) | Dozens to low hundreds of days [U] | Clustered in time; needs block methods |

**Size of the directive's design.** As written, it multiplies:
* about 40 astronomical variables;
* 7 event windows;
* 4–8 outcome types;
* 15 market-structure events;
* up to 14 instruments;
* 8 timeframes;
* 6 strategy families;
* 4 risk levels.

That is **well over 10⁵ implicit tests**. With no clean confirmatory sample, any "discovery" from that space would be expected to be a false positive. **A small, preregistered family is the only defensible design.** I suggest about 6–10 primary hypotheses chosen *before* outcomes are seen, with everything else labelled exploratory.

---

## 6. Owner decisions required before Phase 1

| ID | Decision | Why it blocks |
|---|---|---|
| **AD-1** | Whether ASTRA is authorised as an exception to Ratification R5 (historical evaluation, new forecasting models, additional experiments), and on which data | R5 forbids Phases 1–12 as written |
| **AD-2** | Instrument scope: (a) NQ/ES only, at £0, on held data; or (b) approve sourcing other instruments (cost [U]; LSE excluded) | Most of §9 of the directive is not held |
| **AD-3** | Ephemeris route: (a) £0 analytical implementation plus a one-off reference check; (b) approve a JPL kernel download with skyfield/jplephem; (c) Swiss Ephemeris, after a licence review | No library is installed; downloads need approval |
| **AD-4** | Solar and geomagnetic data (SILSO, GFZ, NOAA): approve the free downloads (subject to licence), or drop Domain C | No £0 route |
| **AD-5** | Statistical libraries (statsmodels, scikit-learn): approve installation, or limit methods to numpy/scipy | Installing them is a download |
| **AD-6** | Confirmatory route: exploratory only on held data now, with confirmation deferred to forward data or a newly authorised never-viewed dataset under ratified GR-33 and GR-14 | No clean sample exists |
| **AD-7** | Remove, or explicitly re-authorise, the outcome tiers "APPROVED FOR PAPER TRADING" and "CONTROLLED LIVE EVALUATION" | Standing ban on paper and live trading |
| **AD-8** | Fix the primary hypothesis family and its size before Phase 2 | Multiple-testing control (§5) |
| **AD-9** | Funded-account rules: name the firms and plans whose current rules should be verified, or accept the UNVERIFIED templates for illustration only | Phase 10 needs real rules |

---

## 7. Proposed implementation plan, conditional on the decisions in §6

| Phase | Work | Data / cost | Depends on |
|---|---|---|---|
| 0 | This report | £0 | — |
| 1a | Ephemeris module and its verification against reference dates; feature specification (DOC-04); provenance and versioning | £0 or approved download | AD-3 |
| 1b | Coverage report: overlap of astronomical features with the permitted market data; calendar-collinearity matrix (§4.3) | £0 | AD-1, AD-2 |
| 1c | Hypothesis register (DOC-01): a small primary family, frozen before any outcome is joined | £0 | AD-8 |
| 2–4 | Lunar, then planetary, then solar suites. Exploratory: block permutation, circular shift, phase-randomised event controls, conditioning on the calendar baseline | £0 | AD-1, AD-4, AD-5 |
| 5–7 | Mechanism classification; market structure; instruments and timeframes (limited by AD-2) | £0 | Earlier phases |
| 8 | Model A / B / C comparison with walk-forward, on frozen baselines | £0 | Phase 1–7 survivors |
| 9–10 | Strategy filters and funded-account simulation | £0 | AD-9; only findings that survived |
| 11 | Independent adversarial audit | £0 | — |
| 12 | Decision. The highest tier reachable without new data is "STATISTICALLY INTERESTING (exploratory)" | — | AD-6, AD-7 |

**Infrastructure gaps to build in Phase 1** (only where nothing existing serves):
* block-permutation and circular-shift tests;
* a Benjamini–Hochberg helper, if one is absent;
* an astronomical feature category in `feature_mining`;
* ASTRA entries in the experiment registry.

---

## 8. Integrity statement

* **Read:** repository files, and the metadata sidecars of the data files (`*.json`) and their listings.
* **Not opened:** any market data file. No protected (2022+) or LSE file was read.
* **Not done:** no download, installation, purchase, external API call, experiment or modelling.
* **Not modified:** no existing file was changed.
* **This file is new and uncommitted**, pending the owner's decision on whether ASTRA proceeds.
